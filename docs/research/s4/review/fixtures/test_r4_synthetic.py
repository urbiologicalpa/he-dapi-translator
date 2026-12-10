"""Synthetic R4 contract tests; intentional failures identify native harness gaps."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

from scripts.review import run_multiagent_review
from src.review import (
    ProtocolError,
    ReviewOrchestrator,
    build_pack,
    draft_protocol,
    load_protocol,
    verify_blinding,
)
from src.review.orchestrator import ConsensusAgent
from src.review.pack import PackError

REPO = Path(__file__).resolve().parents[5]
FIXTURES = Path(__file__).resolve().parent
DIRECTIONS = ("he2dapi", "dapi2he")
FORWARD_FIELDS = {
    "nuclear_visibility_1to7", "separability_1to7", "count_estimate",
    "false_nuclei_0to5", "artifact_severity_1to5", "display_issue_yes_no",
    "confidence_1to3", "action", "free_text",
}
REVERSE_FIELDS = {
    "nuclear_preservation_1to7", "morphology_plausibility_1to7",
    "hallucination_present_yes_no", "hallucination_type", "artifact_severity_1to5",
    "saturation_blank_yes_no", "confidence_1to3", "action", "free_text",
}
CONTROL_TYPES = {"in_domain", "blank", "invalid", "ood"}


def rows(path: Path) -> list[dict]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def make_manifest(tmp_path: Path, direction: str) -> Path:
    source = tmp_path / "source"
    source.mkdir()
    cases = []
    controls = ["in_domain", "in_domain", "blank", "invalid", "ood", "ood"]
    for index, control in enumerate(controls):
        paths = []
        for side in ("a", "b"):
            path = source / f"{side}{index}.png"
            path.write_bytes(b"synthetic fixture")
            paths.append(str(path))
        cases.append({
            "case_id": f"case_{index}", "group_id": f"group_{index % 2}",
            "real": paths[0], "synth": paths[1], "direction": direction,
            "stratum": "low" if index % 2 == 0 else "high",
            "control_type": control,
        })
    path = tmp_path / f"manifest_{direction}.json"
    path.write_text(json.dumps({"cases": cases}))
    return path


def make_pack(tmp_path: Path, direction: str, washout_days: int = 21) -> Path:
    pack = tmp_path / f"pack_{direction}_{washout_days}"
    build_pack(make_manifest(tmp_path, direction), pack, seed=43, direction=direction, copy_files=True, n_readers=3, washout_days=washout_days)
    return pack


def set_washout(pack: Path, first: str, second: str) -> None:
    reader_rows = rows(pack / "readers.csv")
    for row in reader_rows:
        row["session_1_utc"] = first
        row["session_2_utc"] = second
    with (pack / "readers.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(reader_rows[0]))
        writer.writeheader()
        writer.writerows(reader_rows)


def run_dry(tmp_path: Path, pack: Path, direction: str) -> dict:
    protocol_path = tmp_path / f"protocol_{direction}.json"
    protocol_path.write_text(json.dumps(draft_protocol(direction=direction)))
    return ReviewOrchestrator(load_protocol(protocol_path), pack, tmp_path / f"out_{direction}", dry_run=True).run()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def refresh_analysis_lock(fixture: dict) -> None:
    lock = json.loads(fixture["lock"].read_text())
    lock["scores_sha256"] = file_sha256(fixture["scores"])
    fixture["lock"].write_text(json.dumps(lock))
    attestation = json.loads(fixture["attestation"].read_text())
    attestation["scores_sha256"] = lock["scores_sha256"]
    attestation["score_lock_sha256"] = file_sha256(fixture["lock"])
    fixture["attestation"].write_text(json.dumps(attestation))


def make_locked_analysis(tmp_path: Path, direction: str = "he2dapi") -> dict:
    pack = make_pack(tmp_path, direction)
    scores = pack / "scoring_sheet.csv"
    score_rows = rows(scores)
    identifiers = {"rater_id", "session", "display_order", "case_uid", "slot"}
    for row in score_rows:
        for field in row:
            if field in identifiers:
                continue
            if field == "action":
                row[field] = "accept"
            elif field == "free_text":
                row[field] = "synthetic complete score"
            elif field == "hallucination_type":
                row[field] = "none"
            elif field.endswith("yes_no"):
                row[field] = "no"
            else:
                row[field] = "1"
    with scores.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(score_rows[0]))
        writer.writeheader()
        writer.writerows(score_rows)
    lock = tmp_path / "score_lock.json"
    lock.write_text(json.dumps({
        "status": "LOCKED",
        "score_completeness_verified": True,
        "scores_sha256": file_sha256(scores),
        "locked_by": {"attestor_type": "human", "id": "SYNTHETIC-H01", "authorized": True},
    }))
    attestation = tmp_path / "human_unblind_attestation.json"
    attestation.write_text(json.dumps({
        "attestor_type": "human",
        "attestor_id": "SYNTHETIC-H01",
        "authorized_to_unblind": True,
        "unblind_attested": True,
        "scores_sha256": file_sha256(scores),
        "score_lock_sha256": file_sha256(lock),
    }))
    return {
        "pack": pack,
        "scores": scores,
        "key": pack / "key.json",
        "lock": lock,
        "attestation": attestation,
        "out": tmp_path / "analysis.json",
        "direction": direction,
    }


def analysis_args(fixture: dict, include_lock: bool = True, include_attestation: bool = True) -> list[str]:
    args = [
        "analyze", "--scores", str(fixture["scores"]), "--key", str(fixture["key"]),
        "--out", str(fixture["out"]), "--unblind", "--bootstrap", "100",
        "--column", "nuclear_visibility_1to7" if fixture["direction"] == "he2dapi" else "nuclear_preservation_1to7",
    ]
    if include_lock:
        args.extend(["--score-lock", str(fixture["lock"])])
    if include_attestation:
        args.extend(["--human-unblind-attestation", str(fixture["attestation"])])
    return args


def invoke_analysis(capsys: pytest.CaptureFixture, args: list[str]) -> tuple[int, dict]:
    code = run_multiagent_review.main(args)
    return code, json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_pack_schema_balance_and_blinding(tmp_path: Path, direction: str):
    pack = make_pack(tmp_path, direction)
    score_rows = rows(pack / "scoring_sheet.csv")
    schedule_rows = rows(pack / "schedule.csv")
    expected = FORWARD_FIELDS if direction == "he2dapi" else REVERSE_FIELDS
    assert expected <= set(score_rows[0])
    assert len(score_rows) == len(schedule_rows) == 36
    assert verify_blinding(pack)["status"] == "PASS"
    key = json.loads((pack / "key.json").read_text())  # synthetic key only; never unblinded
    assert sum(case["A"] == "real" for case in key["cases"]) == 3


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_sealed_key_retains_blank_invalid_ood_control_types(tmp_path: Path, direction: str):
    pack = make_pack(tmp_path, direction)
    key = json.loads((pack / "key.json").read_text())  # synthetic key only
    assert {case.get("control_type") for case in key["cases"]} == CONTROL_TYPES


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_offline_blank_invalid_ood_and_all_other_prereads_abstain(tmp_path: Path, direction: str):
    summary = run_dry(tmp_path, make_pack(tmp_path, direction), direction)
    assert summary["status"] == "DRY_RUN_COMPLETE"
    assert summary["human_gate"] == "PENDING"
    assert summary["pre_reads"] == summary["pre_read_abstentions"] == 36
    assert summary["audit"]["flag_count"] == 0


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_independent_first_reads_and_no_paired_adjacency(tmp_path: Path, direction: str):
    pack = make_pack(tmp_path, direction)
    schedule = rows(pack / "schedule.csv")
    for rater in ("R01", "R02", "R03"):
        for session in ("1", "2"):
            selected = [row for row in schedule if row["rater_id"] == rater and row["session"] == session]
            assert len({row["case_uid"] for row in selected}) == 6
            assert len({row["slot"] for row in selected}) == 1
        first = {row["slot"] for row in schedule if row["rater_id"] == rater and row["session"] == "1"}
        second = {row["slot"] for row in schedule if row["rater_id"] == rater and row["session"] == "2"}
        assert first != second
    for row in rows(pack / "scoring_sheet.csv"):
        assert all(not value for key, value in row.items() if key not in {"rater_id", "session", "display_order", "case_uid", "slot"})


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_washout_timestamp_schema(tmp_path: Path, direction: str):
    reader_rows = rows(make_pack(tmp_path, direction) / "readers.csv")
    assert all(row["washout_days"] == "21" for row in reader_rows)
    assert {"session_1_utc", "session_2_utc"} <= set(reader_rows[0])


def test_pack_rejects_short_washout(tmp_path: Path):
    with pytest.raises(PackError, match="washout|21"):
        make_pack(tmp_path, "dapi2he", washout_days=20)


def test_populated_short_washout_timestamps_fail_closed(tmp_path: Path):
    pack = make_pack(tmp_path, "dapi2he")
    set_washout(pack, "2026-01-01T10:00:00Z", "2026-01-21T10:00:00Z")
    with pytest.raises((PackError, ProtocolError, ValueError), match="washout|21"):
        run_dry(tmp_path, pack, "dapi2he")


def test_valid_21_full_day_washout_timestamps_run(tmp_path: Path):
    pack = make_pack(tmp_path, "he2dapi")
    set_washout(pack, "2026-01-01T10:00:00Z", "2026-01-22T10:00:00Z")
    assert run_dry(tmp_path, pack, "he2dapi")["status"] == "DRY_RUN_COMPLETE"


def test_washout_rejects_one_second_short_of_21_full_days(tmp_path: Path):
    pack = make_pack(tmp_path, "he2dapi")
    set_washout(pack, "2026-01-01T10:00:00Z", "2026-01-22T09:59:59Z")
    with pytest.raises(ValueError, match="21 full days"):
        run_dry(tmp_path, pack, "he2dapi")


def test_washout_is_enforced_for_each_reader(tmp_path: Path):
    pack = make_pack(tmp_path, "dapi2he")
    set_washout(pack, "2026-01-01T10:00:00Z", "2026-01-22T10:00:00Z")
    reader_rows = rows(pack / "readers.csv")
    reader_rows[1]["session_2_utc"] = "2026-01-21T10:00:00Z"
    with (pack / "readers.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(reader_rows[0]))
        writer.writeheader()
        writer.writerows(reader_rows)
    with pytest.raises(ValueError, match="R02.*21 full days"):
        run_dry(tmp_path, pack, "dapi2he")


def test_reverse_wording_is_he_like_not_recovered_he():
    protocol = json.loads((REPO / "docs/review_protocol/protocol.json").read_text())
    instructions = (FIXTURES / "instructions_dapi2he.txt").read_text()
    assert protocol["gates"]["reverse"]["label"] == "H&E-like visualization only"
    assert "Never ask or report whether the image is recovered H&E" in protocol["gates"]["reverse"]["claim_language"]
    assert "H&E-like visualization" in instructions
    assert "Do not call it recovered H&E" in instructions


def test_numeric_minority_dissent_is_preserved_without_forced_consensus():
    result = ConsensusAgent().summarize({"fixture_item": [2.0, 6.0, 6.0]})
    assert result["status"] == "UNRESOLVED"
    assert result["forced"] is False
    assert result["items"]["fixture_item"]["distribution"]["2.0"] == 1
    assert result["unresolved_items"] == ["fixture_item"]


def test_analyze_refuses_without_explicit_unblind_flag(tmp_path: Path, capsys: pytest.CaptureFixture):
    code = run_multiagent_review.main([
        "analyze", "--scores", str(tmp_path / "absent_scores.csv"),
        "--key", str(tmp_path / "absent_key.json"), "--out", str(tmp_path / "out.json"),
    ])
    assert code == 2
    assert json.loads(capsys.readouterr().out)["status"] == "REFUSED"
    assert not (tmp_path / "out.json").exists()


def test_bare_unblind_flag_is_insufficient(tmp_path: Path, capsys: pytest.CaptureFixture):
    fixture = make_locked_analysis(tmp_path)
    code, payload = invoke_analysis(capsys, analysis_args(fixture, include_lock=False, include_attestation=False))
    assert code == 2
    assert payload["status"] == "REFUSED"
    assert "score-lock" in payload["reason"]
    assert not fixture["out"].exists()


def test_verified_lock_hash_and_human_attestation_permit_synthetic_analysis(tmp_path: Path, capsys: pytest.CaptureFixture):
    fixture = make_locked_analysis(tmp_path)
    code, payload = invoke_analysis(capsys, analysis_args(fixture))
    assert code == 0
    assert payload["score_lock_verified"] is True
    assert payload["human_unblind_attestation_verified"] is True
    assert payload["scores_rows"] == 36
    assert fixture["out"].exists()


def test_analyze_rejects_missing_human_attestation(tmp_path: Path, capsys: pytest.CaptureFixture):
    fixture = make_locked_analysis(tmp_path)
    code, payload = invoke_analysis(capsys, analysis_args(fixture, include_attestation=False))
    assert code == 2
    assert payload["status"] == "REFUSED"
    assert not fixture["out"].exists()


def test_analyze_rejects_unlocked_scores(tmp_path: Path, capsys: pytest.CaptureFixture):
    fixture = make_locked_analysis(tmp_path)
    lock = json.loads(fixture["lock"].read_text())
    lock["status"] = "UNLOCKED"
    fixture["lock"].write_text(json.dumps(lock))
    code, payload = invoke_analysis(capsys, analysis_args(fixture))
    assert code == 2
    assert payload["status"] == "REFUSED"
    assert "LOCKED" in payload["reason"]
    assert not fixture["out"].exists()


def test_analyze_rejects_wrong_score_hash(tmp_path: Path, capsys: pytest.CaptureFixture):
    fixture = make_locked_analysis(tmp_path)
    lock = json.loads(fixture["lock"].read_text())
    lock["scores_sha256"] = "0" * 64
    fixture["lock"].write_text(json.dumps(lock))
    code, payload = invoke_analysis(capsys, analysis_args(fixture))
    assert code == 2
    assert payload["status"] == "REFUSED"
    assert "hash" in payload["reason"]
    assert not fixture["out"].exists()


def test_analyze_rejects_incomplete_scores_even_with_refreshed_lock(tmp_path: Path, capsys: pytest.CaptureFixture):
    fixture = make_locked_analysis(tmp_path)
    score_rows = rows(fixture["scores"])
    score_rows[0]["action"] = ""
    with fixture["scores"].open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(score_rows[0]))
        writer.writeheader()
        writer.writerows(score_rows)
    refresh_analysis_lock(fixture)
    code, payload = invoke_analysis(capsys, analysis_args(fixture))
    assert code == 2
    assert payload["status"] == "REFUSED"
    assert "completeness" in payload["reason"]
    assert not fixture["out"].exists()


def test_analyze_rejects_nonhuman_unblind_attestation(tmp_path: Path, capsys: pytest.CaptureFixture):
    fixture = make_locked_analysis(tmp_path)
    attestation = json.loads(fixture["attestation"].read_text())
    attestation["attestor_type"] = "agent"
    fixture["attestation"].write_text(json.dumps(attestation))
    code, payload = invoke_analysis(capsys, analysis_args(fixture))
    assert code == 2
    assert payload["status"] == "REFUSED"
    assert "human" in payload["reason"]
    assert not fixture["out"].exists()


def test_non_dry_run_blocks_draft_before_output(tmp_path: Path):
    pack = make_pack(tmp_path, "dapi2he")
    protocol_path = tmp_path / "draft.json"
    protocol_path.write_text(json.dumps(draft_protocol(direction="dapi2he")))
    with pytest.raises(ProtocolError, match="APPROVED"):
        ReviewOrchestrator(load_protocol(protocol_path), pack, tmp_path / "forbidden", dry_run=False).run()
    assert not (tmp_path / "forbidden").exists()


def test_source_protocol_remains_draft_and_unsigned():
    protocol = json.loads((REPO / "docs/review_protocol/protocol.json").read_text())
    assert protocol["status"] == "DRAFT"
    assert all(not protocol["signoffs"][field] for field in ("protocol_owner", "human_pathologist_lead", "date_utc"))
    assert protocol["case_selection"]["test945"] is False


def test_fixture_manifest_has_no_real_case_reader_or_test945_access():
    manifest = json.loads((FIXTURES / "fixture_manifest.json").read_text())
    assert manifest["patient_cases"] is False
    assert manifest["reader_contact_or_enrollment"] is False
    assert manifest["model_or_checkpoint_load"] is False
    assert manifest["test945_access"] is False
    assert set(manifest["directions"]) == set(DIRECTIONS)
