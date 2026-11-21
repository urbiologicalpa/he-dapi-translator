"""Protocol loading and fail-closed validation for pathologist review."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROTOCOL_VERSION = "0.3"
APPROVED = "APPROVED"
VALID_STATUS = {"DRAFT", "APPROVED", "RETIRED"}
VALID_DIRECTIONS = {"he2dapi", "dapi2he", "both", "bidirectional"}


class ProtocolError(RuntimeError):
    """Raised when a protocol is missing, invalid, or not approved."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_obj(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def draft_protocol(direction: str = "both", protocol_id: str | None = None) -> dict:
    """Return a DRAFT protocol with the minimum structure the harness expects."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return {
        "protocol_id": protocol_id or f"he-dapi-review-{today}",
        "version": PROTOCOL_VERSION,
        "status": "DRAFT",
        "direction": direction,
        "created_utc": utc_now(),
        "pre_registration": {"registry": "OSF", "id": "", "url": ""},
        "objectives": [
            "Blinded, randomized comparison of real vs synthetic images.",
            "Estimate reader agreement and paired reader-average effect.",
            "Keep the reverse direction labeled H&E-like visualization.",
        ],
        "endpoints": {
            "primary": [
                "nuclear_visibility_1to7",
                "separability_1to7",
                "action_accept_amend_reject_escalate",
            ],
            "secondary": [
                "count_estimate",
                "false_nuclei_0to5",
                "artifact_severity_1to5",
                "confidence_1to3",
            ],
        },
        "case_selection": {
            "cases_per_direction": 96,
            "strata": ["source_group", "density_tertile", "intensity_tertile"],
            "ood_controls": True,
            "test945": False,
        },
        "readers": {
            "min_readers": 3,
            "target_readers": 5,
            "independent_first_read": True,
            "no_model_development_involvement": True,
            "coi_declaration": True,
        },
        "blinding": {
            "randomized_ab": True,
            "sealed_key": True,
            "no_model_identity": True,
            "no_paired_side_by_side": True,
        },
        "washout_days": 21,
        "consensus": {
            "method": "delphi+hierarchical_cluster",
            "max_rounds": 3,
            "force_consensus": False,
            "senior_adjudication": "ties_only",
            "preserve_dissent": True,
        },
        "statistics": {
            "agreement": ["fleiss_kappa", "cohen_kappa", "icc_2_1"],
            "effect": "paired_reader_average_bootstrap",
            "alpha": 0.05,
            "bootstrap": 2000,
        },
        "gates": {
            "forward": {
                "micro_f1_min": 0.166,
                "count_error_max": 0.30,
                "density_r_min": 0.90,
                "split_max": 0.0737,
                "merge_max": 0.0759,
                "p99_max": 80,
            },
            "reverse": {
                "nuclear_preservation": "non-inferior to real reference",
                "hallucination_increase": "not allowed",
                "label": "H&E-like visualization only",
            },
            "release": "both directions pass; manual production approval",
        },
        "agent_policy": {
            "human_reference_standard": True,
            "llm_can_sign_off": False,
            "llm_role": "assistive_pre_read_and_audit",
            "calibration_required": True,
            "abstain_allowed": True,
            "independent_first_read": True,
        },
        "signoffs": {
            "protocol_owner": "",
            "human_pathologist_lead": "",
            "date_utc": "",
        },
    }


@dataclass(frozen=True)
class Protocol:
    """Validated protocol wrapper."""

    data: dict
    path: Path

    @property
    def status(self) -> str:
        return str(self.data.get("status", "DRAFT"))

    @property
    def protocol_id(self) -> str:
        return str(self.data.get("protocol_id", "unknown"))

    @property
    def direction(self) -> str:
        return str(self.data.get("direction", "both"))

    @property
    def washout_days(self) -> int:
        try:
            return int(self.data.get("washout_days", 0))
        except (TypeError, ValueError):
            return 0

    def validation_errors(self) -> list[str]:
        errors: list[str] = []
        data = self.data
        if data.get("version") != PROTOCOL_VERSION:
            errors.append(f"version must be {PROTOCOL_VERSION!r}")
        if data.get("status") not in VALID_STATUS:
            errors.append(f"status must be one of {sorted(VALID_STATUS)}")
        if data.get("direction") not in VALID_DIRECTIONS:
            errors.append(f"direction must be one of {sorted(VALID_DIRECTIONS)}")
        if not data.get("objectives"):
            errors.append("objectives must be non-empty")
        endpoints = data.get("endpoints") or {}
        if not endpoints.get("primary"):
            errors.append("endpoints.primary must be non-empty")
        case_selection = data.get("case_selection") or {}
        if case_selection.get("test945") is not False:
            errors.append("case_selection.test945 must be false")
        try:
            cases = int(case_selection.get("cases_per_direction", 0))
        except (TypeError, ValueError):
            cases = 0
        if cases < 1:
            errors.append("case_selection.cases_per_direction must be positive")
        readers = data.get("readers") or {}
        try:
            min_readers = int(readers.get("min_readers", 0))
        except (TypeError, ValueError):
            min_readers = 0
        if min_readers < 3:
            errors.append("readers.min_readers must be >= 3")
        agent_policy = data.get("agent_policy") or {}
        if agent_policy.get("human_reference_standard") is not True:
            errors.append("agent_policy.human_reference_standard must be true")
        if agent_policy.get("llm_can_sign_off") is not False:
            errors.append("agent_policy.llm_can_sign_off must be false")
        consensus = data.get("consensus") or {}
        if consensus.get("force_consensus") is not False:
            errors.append("consensus.force_consensus must be false")
        if consensus.get("preserve_dissent") is not True:
            errors.append("consensus.preserve_dissent must be true")
        stats = data.get("statistics") or {}
        try:
            bootstrap = int(stats.get("bootstrap", 0))
        except (TypeError, ValueError):
            bootstrap = 0
        if bootstrap < 1000:
            errors.append("statistics.bootstrap must be >= 1000")
        if self.status == APPROVED:
            pre_reg = data.get("pre_registration") or {}
            if not pre_reg.get("id") or not pre_reg.get("url"):
                errors.append("approved protocol requires pre_registration.id and url")
            if self.washout_days < 21:
                errors.append("approved protocol requires washout_days >= 21")
            signoffs = data.get("signoffs") or {}
            for key in ("protocol_owner", "human_pathologist_lead", "date_utc"):
                if not signoffs.get(key):
                    errors.append(f"approved protocol requires signoffs.{key}")
        return errors

    def require_valid(self) -> None:
        errors = self.validation_errors()
        if errors:
            raise ProtocolError("; ".join(errors))

    def require_approved(self, dry_run: bool = False) -> None:
        """Fail closed. Draft/retired protocols are only allowed in dry-run."""
        self.require_valid()
        if dry_run:
            return
        if self.status != APPROVED:
            raise ProtocolError(
                f"protocol status is {self.status!r}; non-dry runs require "
                f"{APPROVED!r} with human sign-offs"
            )


def load_protocol(path: str | Path) -> Protocol:
    path = Path(path)
    if not path.exists():
        raise ProtocolError(f"protocol not found: {path}")
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise ProtocolError(f"protocol is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ProtocolError("protocol must be a JSON object")
    protocol = Protocol(data=data, path=path)
    protocol.require_valid()
    return protocol
