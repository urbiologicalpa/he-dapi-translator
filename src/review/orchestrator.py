"""Auditable, fail-closed orchestration for the pathologist review harness."""
from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .pack import verify_blinding
from .protocol import Protocol, sha256_obj
from .stats import delphi_summary, hierarchical_cluster_consensus

ALLOWED_DECISIONS = {"ACCEPT", "AMEND", "REJECT", "ESCALATE", "ABSTAIN"}
ALLOWED_ACTIONS = {"accept", "amend", "reject", "escalate", "ABSTAIN"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class AuditLog:
    """Append-only JSONL audit log with payload hashes."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, actor: str, action: str, payload: Any = None, **fields: Any) -> dict:
        entry = {
            "ts_utc": utc_now(),
            "actor": actor,
            "action": action,
            "payload_sha256": sha256_obj(payload) if payload is not None else None,
            **fields,
        }
        with self.path.open("a") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry


class ReaderAgent:
    """Optional LLM pre-reader. Offline mode abstains instead of inventing labels."""

    name = "reader-llm"

    def __init__(self, backend: Any | None = None):
        self.backend = backend

    def score(self, case_uid: str, slot: str, context: dict | None = None) -> dict:
        context = context or {}
        if self.backend is None:
            return {
                "decision": "ABSTAIN",
                "evidence_refs": [],
                "confidence": 0.0,
                "text": "",
                "reason": "offline: no LLM backend configured",
                "case_uid": case_uid,
                "slot": slot,
                **context,
            }
        result = self.backend.score(case_uid=case_uid, slot=slot, context=context)
        if not isinstance(result, dict):
            raise ValueError("LLM backend must return a dict")
        decision = str(result.get("decision", "ABSTAIN")).upper()
        if decision not in ALLOWED_DECISIONS:
            raise ValueError(f"invalid decision: {decision!r}")
        evidence = result.get("evidence_refs") or []
        if not isinstance(evidence, list):
            raise ValueError("evidence_refs must be a list")
        if decision != "ABSTAIN" and not evidence:
            raise ValueError("non-abstaining reader must cite evidence_refs")
        confidence = float(result.get("confidence", 0.0))
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence must be in [0, 1]")
        return {
            "decision": decision,
            "evidence_refs": [str(item) for item in evidence],
            "confidence": confidence,
            "text": str(result.get("text", "")),
            "reason": str(result.get("reason", "")),
            "case_uid": case_uid,
            "slot": slot,
            **context,
        }


class ConsensusAgent:
    """Delphi/cluster bookkeeping. Never forces consensus."""

    name = "consensus"

    def summarize(self, scores_by_item: dict[str, list[float]]) -> dict:
        if not scores_by_item:
            return {"status": "NOT_RUN", "reason": "no human scores yet"}
        items = {item: delphi_summary(values) for item, values in scores_by_item.items()}
        unresolved = [
            item
            for item, summary in items.items()
            if summary["percent_within_window"] < 0.8
        ]
        return {
            "status": "UNRESOLVED" if unresolved else "CONSENSUS",
            "items": items,
            "unresolved_items": unresolved,
            "forced": False,
        }

    def cluster(self, score_matrix: list[list[float]]) -> dict:
        return hierarchical_cluster_consensus(score_matrix)


class AuditAgent:
    """Process-level audit for false-consensus and unsupported-claim risks."""

    name = "audit"

    def audit(self, traces: list[dict], consensus: dict | None = None) -> dict:
        flags: list[dict] = []
        previous: dict[str, dict] = {}
        for trace in traces:
            actor = str(trace.get("rater_id", trace.get("actor", "reader")))
            decision = str(trace.get("decision", "ABSTAIN")).upper()
            if decision == "ABSTAIN":
                continue
            evidence = trace.get("evidence_refs") or []
            confidence = float(trace.get("confidence", 0.0))
            if not evidence:
                flags.append({"flag": "UNSUPPORTED_CLAIM", "actor": actor, "case_uid": trace.get("case_uid")})
            if not 0.0 <= confidence <= 1.0:
                flags.append({"flag": "INVALID_CONFIDENCE", "actor": actor, "case_uid": trace.get("case_uid")})
            reason = str(trace.get("reason", "")).lower()
            if any(word in reason for word in ("senior", "authority", "majority")) and not evidence:
                flags.append({"flag": "AUTHORITY_BIAS", "actor": actor, "case_uid": trace.get("case_uid")})
            text = str(trace.get("text", ""))
            prior = previous.get(actor)
            if prior and text and text == prior.get("text") and evidence == prior.get("evidence_refs"):
                flags.append({"flag": "REPETITION_WITHOUT_NEW_EVIDENCE", "actor": actor, "case_uid": trace.get("case_uid")})
            previous[actor] = trace
        if consensus and consensus.get("forced"):
            flags.append({"flag": "MINORITY_SUPPRESSION", "actor": "consensus"})
        counts = Counter(flag["flag"] for flag in flags)
        return {
            "status": "PASS" if not flags else "REVIEW",
            "flag_count": len(flags),
            "counts": dict(counts),
            "flags": flags,
        }


class ReviewOrchestrator:
    """Run the review pipeline with explicit human checkpoints."""

    def __init__(
        self,
        protocol: Protocol,
        pack_dir: str | Path,
        out_dir: str | Path,
        dry_run: bool = True,
        llm_backend: Any | None = None,
        max_cases: int | None = None,
    ):
        self.protocol = protocol
        self.pack_dir = Path(pack_dir)
        self.out_dir = Path(out_dir)
        self.dry_run = dry_run
        self.reader = ReaderAgent(llm_backend)
        self.consensus_agent = ConsensusAgent()
        self.audit_agent = AuditAgent()
        self.max_cases = max_cases

    def _read_csv(self, name: str) -> list[dict]:
        path = self.pack_dir / name
        if not path.exists():
            raise FileNotFoundError(f"missing pack file: {path}")
        with path.open(newline="") as handle:
            return list(csv.DictReader(handle))

    def _readers(self) -> list[dict]:
        readers = self._read_csv("readers.csv")
        if not readers and not self.dry_run:
            raise ValueError("no registered readers; non-dry runs require readers.csv")
        if not readers:
            readers = [
                {
                    "rater_id": f"OFFLINE{i:02d}",
                    "role": "offline-placeholder",
                    "session_1_slot": "A" if i % 2 else "B",
                    "session_2_slot": "B" if i % 2 else "A",
                    "washout_days": 21,
                    "session_1_utc": "",
                    "session_2_utc": "",
                }
                for i in range(1, 4)
            ]
        return readers

    def _validate_washout(self, readers: list[dict]) -> None:
        for reader in readers:
            rater_id = reader.get("rater_id", "unknown")
            try:
                washout_days = int(reader.get("washout_days", 0))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"reader {rater_id}: washout_days must be >= 21") from exc
            if washout_days < 21:
                raise ValueError(f"reader {rater_id}: washout_days must be >= 21")
            first_text = str(reader.get("session_1_utc", "")).strip()
            second_text = str(reader.get("session_2_utc", "")).strip()
            if not first_text and not second_text and self.dry_run:
                continue
            if not first_text or not second_text:
                raise ValueError(f"reader {rater_id}: actual session timestamps are required for washout verification")
            try:
                first = datetime.fromisoformat(first_text.replace("Z", "+00:00"))
                second = datetime.fromisoformat(second_text.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError(f"reader {rater_id}: invalid session timestamps for washout verification") from exc
            if first.tzinfo is None or second.tzinfo is None:
                raise ValueError(f"reader {rater_id}: session timestamps must include a timezone")
            if second - first < timedelta(days=21):
                raise ValueError(f"reader {rater_id}: washout must be >= 21 full days between actual session timestamps")

    def run(self) -> dict:
        self.protocol.require_approved(dry_run=self.dry_run)
        readers = self._readers()
        self._validate_washout(readers)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        audit = AuditLog(self.out_dir / "audit_log.jsonl")
        audit.write(
            "orchestrator",
            "START",
            {"protocol_id": self.protocol.protocol_id, "status": self.protocol.status},
            dry_run=self.dry_run,
        )

        blinding = verify_blinding(self.pack_dir)
        audit.write("blinding", "VERIFY", blinding)
        cases = self._read_csv("cases.csv")
        if self.max_cases is not None:
            cases = cases[: self.max_cases]
        audit.write("orchestrator", "LOAD", {"cases": len(cases), "readers": len(readers)})

        traces: list[dict] = []
        for reader in readers:
            for session in (1, 2):
                slot = reader.get(f"session_{session}_slot", "A")
                for case in cases:
                    trace = self.reader.score(
                        case_uid=case["case_uid"],
                        slot=slot,
                        context={
                            "rater_id": reader["rater_id"],
                            "session": session,
                        },
                    )
                    traces.append(trace)
                    audit.write(
                        "reader-llm",
                        "PRE_READ",
                        trace,
                        rater_id=reader["rater_id"],
                        session=session,
                        case_uid=case["case_uid"],
                        slot=slot,
                    )

        consensus = self.consensus_agent.summarize({})
        audit.write("consensus", "SUMMARIZE", consensus)
        audit_result = self.audit_agent.audit(traces, consensus)
        audit.write("audit", "AUDIT", audit_result)

        trace_path = self.out_dir / "agent_trace.jsonl"
        with trace_path.open("w") as handle:
            for trace in traces:
                handle.write(json.dumps(trace, sort_keys=True) + "\n")

        summary = {
            "protocol_id": self.protocol.protocol_id,
            "protocol_status": self.protocol.status,
            "direction": self.protocol.direction,
            "status": "DRY_RUN_COMPLETE" if self.dry_run else "READY_FOR_HUMAN_SCORING",
            "human_gate": "PENDING",
            "dry_run": self.dry_run,
            "pack_dir": str(self.pack_dir),
            "cases": len(cases),
            "readers": len(readers),
            "pre_reads": len(traces),
            "pre_read_abstentions": sum(1 for trace in traces if trace["decision"] == "ABSTAIN"),
            "blinding": blinding,
            "consensus": consensus,
            "audit": audit_result,
            "next_actions": [
                "Recruit and register human pathologists with COI declarations.",
                "Calibrate any LLM pre-read on a human-graded subset and a held-out set.",
                "Open session 1 only after protocol approval and reader training.",
                "Enforce >=21-day washout before session 2.",
                "Lock scores before unblinding the sealed key.",
                "Run the pre-registered statistics and preserve dissent in the report.",
            ],
        }
        (self.out_dir / "review_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        audit.write("orchestrator", "COMPLETE", summary)
        return summary
