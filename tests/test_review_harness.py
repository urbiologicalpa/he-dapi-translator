"""Tests for the fail-closed pathologist review harness (no GPU, no humans)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from src.review import (
    ProtocolError,
    ReviewOrchestrator,
    build_pack,
    cohen_kappa,
    draft_protocol,
    fleiss_kappa,
    hierarchical_cluster_consensus,
    icc_2_1,
    paired_reader_effect,
    verify_blinding,
)
from src.review.pack import PackError, load_manifest
from src.review.protocol import Protocol, load_protocol
from src.review.stats import bootstrap_ci, delphi_summary


def _manifest(tmp_path: Path, n: int = 6) -> Path:
    cases = []
    for i in range(n):
        cases.append(
            {
                "case_id": f"case_{i}",
                "group_id": f"group_{i % 2}",
                "real": f"/tmp/review_source/a_{i}.png",
                "synth": f"/tmp/review_source/b_{i}.png",
                "stratum": "low" if i % 2 else "high",
                "direction": "he2dapi",
            }
        )
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(cases))
    return path


def _draft() -> dict:
    return draft_protocol(direction="he2dapi")


def test_protocol_draft_is_fail_closed(tmp_path: Path):
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(_draft()))
    protocol = load_protocol(protocol_path)
    assert protocol.status == "DRAFT"
    protocol.require_approved(dry_run=True)
    with pytest.raises(ProtocolError, match="APPROVED"):
        protocol.require_approved(dry_run=False)


def test_approved_protocol_requires_signoffs(tmp_path: Path):
    data = _draft()
    data["status"] = "APPROVED"
    data["washout_days"] = 21
    data["pre_registration"] = {"registry": "OSF", "id": "abc123", "url": "https://osf.io/abc123"}
    data["signoffs"] = {
        "protocol_owner": "owner",
        "human_pathologist_lead": "pathologist",
        "date_utc": "2026-11-14T00:00:00Z",
    }
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(data))
    protocol = load_protocol(protocol_path)
    protocol.require_approved(dry_run=False)
    assert protocol.status == "APPROVED"


def test_approved_protocol_rejects_short_washout(tmp_path: Path):
    data = _draft()
    data.update(
        {
            "status": "APPROVED",
            "washout_days": 7,
            "pre_registration": {"registry": "OSF", "id": "abc123", "url": "https://osf.io/abc123"},
            "signoffs": {
                "protocol_owner": "owner",
                "human_pathologist_lead": "pathologist",
                "date_utc": "2026-11-14T00:00:00Z",
            },
        }
    )
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(data))
    with pytest.raises(ProtocolError, match="washout_days"):
        load_protocol(protocol_path)


def test_fleiss_kappa_perfect_agreement():
    assert fleiss_kappa([[0, 0, 0], [1, 1, 1], [2, 2, 2]]) == pytest.approx(1.0)


def test_fleiss_kappa_disagreement_is_negative():
    assert fleiss_kappa([[0, 0, 1], [1, 1, 0]]) == pytest.approx(-1 / 3)


def test_cohen_kappa_perfect_and_chance():
    assert cohen_kappa([0, 1, 1, 0], [0, 1, 1, 0]) == pytest.approx(1.0)
    assert cohen_kappa([0, 0, 1, 1], [0, 1, 0, 1]) == pytest.approx(0.0)


def test_icc_perfect_agreement():
    matrix = [[1, 1, 1], [2, 2, 2], [3, 3, 3], [4, 4, 4]]
    assert icc_2_1(matrix) == pytest.approx(1.0)


def test_bootstrap_and_delphi():
    ci = bootstrap_ci([1, 2, 3, 4, 5], n_boot=200, seed=1)
    assert ci["ci_low"] <= ci["estimate"] <= ci["ci_high"] or ci["ci_low"] <= ci["ci_high"]
    summary = delphi_summary([5, 5, 6, 4, 5])
    assert summary["median"] == 5.0
    assert summary["percent_within_window"] == 1.0


def test_paired_reader_effect_detects_known_shift():
    real = [[1.0, 2.0, 3.0], [2.0, 3.0, 4.0]]
    synth = [[2.0, 3.0, 4.0], [3.0, 4.0, 5.0]]
    result = paired_reader_effect(real, synth, n_boot=200, seed=2)
    assert result["estimate"] == pytest.approx(1.0)
    assert result["ci_low"] <= 1.0 <= result["ci_high"]


def test_hierarchical_cluster_consensus_splits_two_profiles():
    matrix = [
        [1, 2, 3, 4],
        [1, 2, 3, 4],
        [5, 6, 7, 8],
    ]
    result = hierarchical_cluster_consensus(matrix, distance_threshold=0.5)
    assert result["n_clusters"] == 2
    assert sorted(len(cluster) for cluster in result["clusters"]) == [1, 2]


def test_load_manifest_jsonl(tmp_path: Path):
    path = tmp_path / "cases.jsonl"
    path.write_text(
        json.dumps({"case_id": "a", "real": "/tmp/a.png", "synth": "/tmp/b.png"}) + "\n"
        + json.dumps({"case_id": "b", "real": "/tmp/c.png", "synth": "/tmp/d.png"}) + "\n"
    )
    cases = load_manifest(path)
    assert [case.case_id for case in cases] == ["a", "b"]


def test_build_pack_blinds_and_balances(tmp_path: Path):
    manifest = _manifest(tmp_path, n=6)
    pack_dir = tmp_path / "pack"
    summary = build_pack(manifest, pack_dir, seed=7, direction="he2dapi", copy_files=False, n_readers=3)
    assert summary["n_cases"] == 6
    cases_text = (pack_dir / "cases.csv").read_text().lower()
    assert "real" not in cases_text
    assert "synthetic" not in cases_text
    schedule_text = (pack_dir / "schedule.csv").read_text().lower()
    assert "real" not in schedule_text
    assert "synthetic" not in schedule_text
    key = json.loads((pack_dir / "key.json").read_text())
    assert len(key["cases"]) == 6
    assert sum(1 for case in key["cases"] if case["A"] == "real") == 3
    with (pack_dir / "scoring_sheet.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 3 * 2 * 6
    with (pack_dir / "schedule.csv").open(newline="") as handle:
        schedule = list(csv.DictReader(handle))
    assert len(schedule) == 3 * 2 * 6
    assert all(row["image"] for row in schedule)
    assert verify_blinding(pack_dir)["status"] == "PASS"


def test_build_pack_copy_files_hides_original_names(tmp_path: Path):
    manifest = _manifest(tmp_path, n=2)
    source = tmp_path / "source"
    source.mkdir()
    for name in ("a_0.png", "b_0.png", "a_1.png", "b_1.png"):
        (source / name).write_bytes(b"fake")
    data = json.loads(manifest.read_text())
    for i, case in enumerate(data):
        case["real"] = str(source / f"a_{i}.png")
        case["synth"] = str(source / f"b_{i}.png")
    manifest.write_text(json.dumps(data))
    pack_dir = tmp_path / "pack"
    build_pack(manifest, pack_dir, seed=8, direction="he2dapi", copy_files=True)
    copied = list((pack_dir / "cases").rglob("*.*"))
    assert len(copied) == 4
    assert all("a_" not in path.name and "b_" not in path.name for path in copied)


def test_verify_blinding_detects_leak(tmp_path: Path):
    manifest = _manifest(tmp_path, n=2)
    pack_dir = tmp_path / "pack"
    build_pack(manifest, pack_dir, seed=9, direction="he2dapi")
    with (pack_dir / "cases.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows[0]["A"] = "data/real/leak.png"
    with (pack_dir / "cases.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["case_uid", "A", "B", "stratum_code"])
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(PackError, match="blinding check failed"):
        verify_blinding(pack_dir)


def test_orchestrator_dry_run_is_safe(tmp_path: Path):
    manifest = _manifest(tmp_path, n=4)
    pack_dir = tmp_path / "pack"
    build_pack(manifest, pack_dir, seed=10, direction="he2dapi", n_readers=2)
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(_draft()))
    protocol = load_protocol(protocol_path)
    out_dir = tmp_path / "out"
    summary = ReviewOrchestrator(protocol, pack_dir, out_dir, dry_run=True, max_cases=2).run()
    assert summary["status"] == "DRY_RUN_COMPLETE"
    assert summary["human_gate"] == "PENDING"
    assert summary["pre_reads"] == 2 * 2 * 2
    assert summary["pre_read_abstentions"] == summary["pre_reads"]
    assert summary["audit"]["flag_count"] == 0
    assert (out_dir / "audit_log.jsonl").exists()
    assert (out_dir / "agent_trace.jsonl").exists()


def test_orchestrator_non_dry_run_blocks_draft(tmp_path: Path):
    manifest = _manifest(tmp_path, n=2)
    pack_dir = tmp_path / "pack"
    build_pack(manifest, pack_dir, seed=11, direction="he2dapi")
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(_draft()))
    protocol = load_protocol(protocol_path)
    with pytest.raises(ProtocolError):
        ReviewOrchestrator(protocol, pack_dir, tmp_path / "out", dry_run=False).run()
