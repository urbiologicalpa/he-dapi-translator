"""Fast wiring tests for the R3B end-to-end runner.

No torch, TensorFlow, StarDist, h5py, model load, or image inference is used.
"""
import json

import numpy as np
import pytest

from scripts.research import s4_r3b_run as runner


AUTH = runner.EXPECTED_FROZEN_SHA256


def test_refuses_without_authorize(tmp_path, capsys):
    rc = runner.main(["--smoke", "--out", str(tmp_path / "out.json")])
    assert rc != 0
    assert "authorize" in capsys.readouterr().err.lower()


def test_refuses_when_preflight_is_not_safe(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runner, "PRIMARY_OUT", tmp_path / "primary.json")
    monkeypatch.setattr(
        runner,
        "run_preflight",
        lambda: {
            "command": ["bash", "scripts/crash_guard.sh", "--preflight"],
            "returncode": 2,
            "safe": False,
            "result": "BLOCKED",
            "stdout": "RESULT: BLOCKED (1 hard gate(s))",
            "stderr": "",
        },
    )
    rc = runner.main(
        [
            "--smoke",
            "--authorize",
            AUTH,
            "--out",
            str(tmp_path / "smoke.json"),
        ]
    )
    assert rc != 0
    assert "preflight" in capsys.readouterr().err.lower()


def test_arm_order_and_reference_inputs():
    size = 128
    dapi = np.arange(size * size, dtype=np.uint32).reshape(size, size).astype(np.uint8)
    labels = np.zeros((size, size), dtype=np.int32)
    labels[20:30, 20:30] = 1
    labels[60:70, 60:70] = 2
    perturbed = {
        "blank": {"dapi": np.zeros_like(dapi), "dapi_sha256": "blank"},
        "shuffle": {"dapi": np.roll(dapi, (257, 131), axis=(0, 1)), "dapi_sha256": "shuffle"},
        "deletion": {
            "eligible": True,
            "dapi": dapi.copy(),
            "labels": labels.copy(),
            "edited_mask": np.zeros_like(labels, dtype=bool),
            "unchanged_mask": np.ones_like(labels, dtype=bool),
        },
        "insertion": {
            "eligible": True,
            "dapi": dapi.copy(),
            "labels": labels.copy(),
            "edited_mask": np.zeros_like(labels, dtype=bool),
            "unchanged_mask": np.ones_like(labels, dtype=bool),
        },
    }

    plans = runner.build_arm_inputs(dapi, labels, perturbed)

    assert [plan["arm"] for plan in plans] == list(runner.ARM_ORDER)
    assert not plans[0]["input_labels"].any()
    assert np.array_equal(
        plans[3]["input_labels"], np.roll(labels, (257, 131), axis=(0, 1))
    )
    assert np.array_equal(plans[1]["input_labels"], labels)
    assert np.array_equal(plans[2]["input_labels"], labels)


def test_smoke_rows_default_to_row_zero():
    indices = tuple(range(0, 621, 10))
    assert runner.resolve_rows(smoke=True, row=None, indices=indices) == [0]
    assert runner.resolve_rows(smoke=True, row=10, indices=indices) == [10]
    assert runner.resolve_rows(smoke=False, row=None, indices=indices) == list(indices)
    with pytest.raises(runner.GateError):
        runner.resolve_rows(smoke=False, row=10, indices=indices)


def test_dry_run_smoke_restricts_to_row_zero(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runner, "PRIMARY_OUT", tmp_path / "primary.json")
    rc = runner.main(
        [
            "--smoke",
            "--authorize",
            AUTH,
            "--dry-run",
            "--out",
            str(tmp_path / "smoke.json"),
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["rows"] == [0]
    assert payload["arms"] == list(runner.ARM_ORDER)


def test_json_schema_keys():
    metadata = {
        "schema_version": runner.SCHEMA_VERSION,
        "timestamp_utc": "2026-12-10T00:00:00+00:00",
        "mode": "smoke",
        "rows": [0],
        "arms": list(runner.ARM_ORDER),
        "frozen_rule_sha256": AUTH,
        "checkpoint": {"path": "ckpt", "sha256": "0"},
        "authorization": {"path": "auth", "sha256": "0"},
        "h5": {"path": "h5", "sha256": "0"},
        "p0_3": {"path": "p0", "sha256": "0"},
        "code_bundle": {},
        "git_revision": None,
        "env": {},
        "preflight": {"result": "SAFE"},
        "detector_settings": {},
        "assumptions": [],
    }
    payload = runner.make_output_document(
        metadata=metadata,
        records=[],
        summary_by_arm={"blank": {"n": 0}},
        total_wall_seconds=0.0,
    )
    assert set(runner.REQUIRED_TOP_LEVEL_KEYS) <= set(payload)
    assert payload["records"] == []
    assert "resources" in payload
    assert "grouped_bootstrap_by_arm" in payload


def test_record_schema_keys():
    labels = np.zeros((8, 8), dtype=np.int32)
    dapi = np.zeros((8, 8), dtype=np.uint8)
    he = np.zeros((8, 8, 3), dtype=np.uint8)
    record = runner._make_record(
        row=0,
        group_id="[1,2]",
        arm="blank",
        eligible=True,
        status="OK",
        reason=None,
        input_dapi=dapi,
        output_he=he,
        metrics=None,
        wall_seconds=0.1,
    )
    assert set(runner.REQUIRED_RECORD_KEYS) <= set(record)
    assert record["row"] == 0
    assert record["arm"] == "blank"
    assert labels.shape == (8, 8)


def test_primary_output_overwrite_refused(tmp_path, monkeypatch):
    primary = tmp_path / "r3b_20261210.json"
    monkeypatch.setattr(runner, "PRIMARY_OUT", primary)
    primary.write_text("existing", encoding="utf-8")
    with pytest.raises(runner.GateError):
        runner.check_output_target(primary, mode="execute")
    with pytest.raises(runner.GateError):
        runner.check_output_target(primary, mode="smoke")
