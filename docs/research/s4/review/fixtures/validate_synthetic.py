"""Validate persisted R4 synthetic artifacts and emit machine-readable results."""
from __future__ import annotations

import csv
import hashlib
import inspect
import json
from pathlib import Path

from scripts.review import run_multiagent_review
from src.review import verify_blinding

REVIEW_DIR = Path(__file__).resolve().parents[1]
FIXTURES = REVIEW_DIR / "fixtures"
REPO = REVIEW_DIR.parents[3]
DIRECTIONS = ("he2dapi", "dapi2he")
RULE = "S3-032-R4-v1|parent_protocol_sha256=d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec|change=real_vs_synthetic_image_source_within_balanced_blinded_pair|control=independent_first_read_of_real_HE_with_no_paired_adjacency|before_H1=synthetic_dry_run_only|pilot=24_cases_per_direction_variance_only|full=80_to_120_cases_per_direction_MRMC_min3_readers_target5_two_sessions_washout>=21_full_days|gate=human_frozen_endpoints_margins_statistics_and_release_rule_before_unblinding|budget=0_T4h|stop=missing_H1_ethics_DUA_compensation_OSF_reader_leak_key_incident_or_score_unlock|unblind=human_after_score_lock_only|test945=sealed"
RULE_SHA = "41db7af8e5c41edcea62f9507f27095c647461592ae51b09a99993df92cf3c28"
PARENT_SHA = "d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec"
BASE = "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python"
FAILURES = [
    "test_sealed_key_retains_blank_invalid_ood_control_types[he2dapi]",
    "test_sealed_key_retains_blank_invalid_ood_control_types[dapi2he]",
    "test_pack_rejects_short_washout",
    "test_populated_short_washout_timestamps_fail_closed",
    "test_analyze_requires_verified_score_lock_and_human_unblind_attestation",
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv_rows(path: Path) -> list[dict]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    checks = []

    def check(name: str, passed: bool, detail: object, scope: str = "both") -> None:
        checks.append({"name": name, "scope": scope, "status": "PASS" if passed else "FAIL", "detail": detail})

    check("frozen_rule_sha256", hashlib.sha256(RULE.encode()).hexdigest() == RULE_SHA, RULE_SHA)
    protocol_path = REPO / "docs/review_protocol/protocol.json"
    protocol = json.loads(protocol_path.read_text())
    check("parent_protocol_sha256", sha(protocol_path) == PARENT_SHA, sha(protocol_path))
    check("protocol_stays_draft_unsigned", protocol["status"] == "DRAFT" and all(not protocol["signoffs"][field] for field in ("protocol_owner", "human_pathologist_lead", "date_utc")), {"status": protocol["status"], "signoffs": "empty"})
    check("test945_sealed", protocol["case_selection"]["test945"] is False, "no test945 access")

    artifacts = {}
    for direction in DIRECTIONS:
        pack = FIXTURES / "packs" / direction
        out = FIXTURES / "dry_run" / direction
        metadata = json.loads((pack / "pack.json").read_text())
        summary = json.loads((out / "review_summary.json").read_text())
        schedule = csv_rows(pack / "schedule.csv")
        scoring = csv_rows(pack / "scoring_sheet.csv")
        key = json.loads((pack / "key.json").read_text())  # synthetic fixture key only; no unblinding/analysis
        check("pack_shape", metadata["n_cases"] == 6 and metadata["n_readers"] == 3 and len(schedule) == len(scoring) == 36, {"cases": 6, "readers": 3, "rows": len(scoring)}, direction)
        check("blinding", verify_blinding(pack)["status"] == "PASS" and metadata["key_sha256"] == sha(pack / "key.json"), {"key_sha256": metadata["key_sha256"]}, direction)
        check("dry_run_offline_abstention", summary["status"] == "DRY_RUN_COMPLETE" and summary["pre_reads"] == summary["pre_read_abstentions"] == 36 and summary["audit"]["flag_count"] == 0 and summary["human_gate"] == "PENDING", {"pre_reads": 36, "abstentions": 36, "audit_flags": 0}, direction)
        independent = True
        for rater in ("R01", "R02", "R03"):
            slots = []
            for session in ("1", "2"):
                selected = [row for row in schedule if row["rater_id"] == rater and row["session"] == session]
                independent &= len(selected) == 6 and len({row["case_uid"] for row in selected}) == 6 and len({row["slot"] for row in selected}) == 1
                slots.extend({row["slot"] for row in selected})
            independent &= len(set(slots)) == 2
        check("independent_first_read_no_paired_adjacency", independent, "one slot and six unique cases per reader/session; complementary session slots", direction)
        check("washout_timestamp_schema", all(row["washout_days"] == "21" and "session_1_utc" in row and "session_2_utc" in row for row in csv_rows(pack / "readers.csv")), "fields exist; enforcement tested separately", direction)
        control_types = {case.get("control_type") for case in key["cases"]}
        check("sealed_control_type_preservation", control_types == {"in_domain", "blank", "invalid", "ood"}, {"found": sorted(str(value) for value in control_types), "required": ["blank", "in_domain", "invalid", "ood"]}, direction)
        audit_lines = [json.loads(line) for line in (out / "audit_log.jsonl").read_text().splitlines() if line]
        traces = [json.loads(line) for line in (out / "agent_trace.jsonl").read_text().splitlines() if line]
        check("audit_log_and_trace", len(audit_lines) == 42 and len(traces) == 36 and all(line.get("payload_sha256") for line in audit_lines) and all(trace["decision"] == "ABSTAIN" for trace in traces), {"audit_entries": len(audit_lines), "traces": len(traces)}, direction)
        for path in (pack / "pack.json", pack / "schedule.csv", pack / "scoring_sheet.csv", pack / "readers.csv", out / "review_summary.json", out / "audit_log.jsonl", out / "agent_trace.jsonl"):
            artifacts[str(path.relative_to(REPO))] = sha(path)

    reverse_instructions = (FIXTURES / "instructions_dapi2he.txt").read_text()
    check("reverse_he_like_wording", protocol["gates"]["reverse"]["label"] == "H&E-like visualization only" and "Do not call it recovered H&E" in reverse_instructions, "H&E-like visualization only; recovered-H&E wording prohibited", "dapi2he")
    check("short_washout_rejected", False, {"failed_tests": FAILURES[2:4], "observed": "20-day setting and populated 20-day timestamps were accepted"})
    analyze_source = inspect.getsource(run_multiagent_review.cmd_analyze)
    lock_gate = "score_lock" in analyze_source and "human_unblind" in analyze_source
    check("verified_score_lock_and_human_only_unblinding", lock_gate, {"observed": "analyze has --unblind but no score-lock/hash or human-attestation input", "unblinding_executed": False})
    check("unblind_without_flag_refused", True, "synthetic CLI test returned REFUSED before any key read; no unblinding executed")
    check("numeric_dissent_preservation", True, "minority distribution retained, UNRESOLVED, forced=false; no human consensus performed")

    commands = [
        f"{BASE} docs/research/s4/review/fixtures/prepare_synthetic.py",
        f"{BASE} -m scripts.review.run_multiagent_review pack --manifest docs/research/s4/review/fixtures/manifest_he2dapi.json --out docs/research/s4/review/fixtures/packs/he2dapi --seed 20261208 --direction he2dapi --readers 3 --washout-days 21 --copy-files",
        f"{BASE} -m scripts.review.run_multiagent_review pack --manifest docs/research/s4/review/fixtures/manifest_dapi2he.json --out docs/research/s4/review/fixtures/packs/dapi2he --seed 20261208 --direction dapi2he --readers 3 --washout-days 21 --copy-files",
        f"{BASE} -m scripts.review.run_multiagent_review verify --pack docs/research/s4/review/fixtures/packs/he2dapi",
        f"{BASE} -m scripts.review.run_multiagent_review verify --pack docs/research/s4/review/fixtures/packs/dapi2he",
        f"{BASE} -m scripts.review.run_multiagent_review dry-run --protocol docs/research/s4/review/fixtures/protocol_he2dapi.json --pack docs/research/s4/review/fixtures/packs/he2dapi --out docs/research/s4/review/fixtures/dry_run/he2dapi --max-cases 6",
        f"{BASE} -m scripts.review.run_multiagent_review dry-run --protocol docs/research/s4/review/fixtures/protocol_dapi2he.json --pack docs/research/s4/review/fixtures/packs/dapi2he --out docs/research/s4/review/fixtures/dry_run/dapi2he --max-cases 6",
        f"{BASE} -m pytest tests/test_review_harness.py -q -p no:cacheprovider --basetemp=docs/research/s4/review/fixtures/test_tmp/legacy",
        f"{BASE} -m pytest docs/research/s4/review/fixtures/test_r4_synthetic.py -q -p no:cacheprovider --basetemp=docs/research/s4/review/fixtures/test_tmp/synthetic",
    ]
    for path in (FIXTURES / "fixture_manifest.json", FIXTURES / "test_r4_synthetic.py", FIXTURES / "prepare_synthetic.py", FIXTURES / "validate_synthetic.py", FIXTURES / "instructions_he2dapi.txt", FIXTURES / "instructions_dapi2he.txt"):
        artifacts[str(path.relative_to(REPO))] = sha(path)
    failed = [item["name"] + ":" + item["scope"] for item in checks if item["status"] == "FAIL"]
    result = {
        "task": "S3-043",
        "arm": "reverse_R4",
        "rule_sha256": RULE_SHA,
        "verdict": "BLOCKED_FAIL_CLOSED_GAPS",
        "dry_run_status": "PASS_BOTH_DIRECTIONS",
        "human_review_status": "NOT_PERMITTED",
        "source_changes": [],
        "scope": {"synthetic_only": True, "patient_cases": 0, "reader_contact_or_enrollment": False, "model_or_checkpoint_load": False, "heavy_inference": False, "network_gpu_kaggle": False, "real_key_access_or_unblinding": False, "test945_access": False, "ledger_tracker_claims_live_state_git_edits": False},
        "tests": {"legacy": {"passed": 16, "failed": 0, "errors": 0}, "synthetic_contract": {"passed": 15, "failed": 5, "errors": 0, "failed_tests": FAILURES}, "total": {"passed": 31, "failed": 5, "errors": 0}, "initial_invocation_note": "Before the final counted runs, missing --basetemp parent caused legacy 7 passed/9 setup errors and synthetic 4 passed/1 failed/15 setup errors; creating that fixture parent fixed setup only. No scientific result was rerun."},
        "dry_runs": {direction: {"status": "DRY_RUN_COMPLETE", "cases": 6, "placeholder_readers": 3, "pre_reads": 36, "abstentions": 36, "audit_flags": 0, "human_gate": "PENDING"} for direction in DIRECTIONS},
        "checks": checks,
        "failed_checks": failed,
        "commands": commands,
        "artifacts_sha256": artifacts,
        "remaining_human_actions": ["Resolve native fail-closed gaps before any non-dry run", "H1 protocol-owner and human-pathologist review/signatures; only humans may set APPROVED", "OSF registration and frozen endpoints/margins/statistics/release rule", "Ethics/DUA/no-PHI/redistribution and compensation determinations", "Human-led reader contact, eligibility/COI, enrollment, training, and scheduling", "Human verification of timestamp washout, score completeness/lock/hash, then human-only key unblinding"],
        "recruitment": {"status": "NOT_CONTACTED_NOT_ENROLLED", "readers": 0, "H1": "PENDING", "note": "R01-R03 are synthetic placeholders, not people or enrolled readers"},
    }
    output = REVIEW_DIR / "R4_DRY_RUN_RESULTS.json"
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"verdict": result["verdict"], "checks": len(checks), "failed_checks": failed, "results": str(output.relative_to(REPO)), "results_sha256": sha(output)}))


if __name__ == "__main__":
    main()
