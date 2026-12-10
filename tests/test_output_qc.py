"""P0-4c deterministic pre-watermark output QC and abstention audits."""
from __future__ import annotations

import asyncio
import io
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest
import torch
from fastapi import HTTPException, UploadFile
from PIL import Image

from he_dapi import translate_to_file, translate_with_provenance
from he_dapi_release import MODEL_IDS, PREPROCESSING, WEIGHT_SHA256
from he_dapi_release.provenance import (
    OutputQCError,
    add_provenance,
    canonical_input,
    sha256_pixels,
)
from src.backend.wsi_worker import WSILimits, WSIWorker


DIRECTIONS = ("he2dapi", "dapi2he")


def _identity(direction: str) -> dict:
    return {
        "direction": direction,
        "model_id": MODEL_IDS[direction],
        "model_sha256": WEIGHT_SHA256[direction],
        "preprocessing": PREPROCESSING[direction],
    }


def _source(direction: str) -> np.ndarray:
    source = np.zeros((64, 96, 3), dtype=np.uint8)
    if direction == "he2dapi":
        source[..., 0] = 200
        source[..., 1] = 100
        source[..., 2] = 150
        source[16:48, 24:72] = 220
    else:
        source[16:48, 24:72, 2] = 220
    return source


def _stub(direction: str, value: float):
    class Stub:
        _he_dapi_provenance = _identity(direction)

        def __call__(self, tensor):
            _, _, height, width = tensor.shape
            channels = 1 if direction == "he2dapi" else 3
            return tensor.new_full((1, channels, height, width), value)

    return Stub()


def _assert_audit(record: dict, direction: str, code: str) -> None:
    assert record["status"] == "ABSTAINED"
    assert record["reason"] == code
    assert record["code"] == code
    assert record["resolved_direction"] == direction
    assert record["expected_model"] == {
        "model_id": MODEL_IDS[direction],
        "model_sha256": WEIGHT_SHA256[direction],
    }
    assert record["actual_model"] == record["expected_model"]
    assert record["preprocessing"] == PREPROCESSING[direction]
    assert record["qc_schema_version"] == "he-dapi-output-qc-v1"
    assert record["qc_rule_sha256"] is None
    assert record["qc_rule_status"] == "UNFROZEN_DRAFT_NO_STATISTICAL_THRESHOLDS"
    assert record["input_sha256"]
    assert record["output_sha256"] is None
    assert record["output_pixels_returned"] is False
    assert "Research use only" in record["research_use_limitation"]
    assert "human-review" in record["escalation_route"]
    datetime.fromisoformat(record["timestamp_utc"].replace("Z", "+00:00"))
    assert record["timestamp_utc"].endswith("Z")


@pytest.mark.parametrize("direction", DIRECTIONS)
@pytest.mark.parametrize("value", (0, 255, 37))
def test_constant_output_abstains_each_direction_before_watermark(
    direction: str, value: int, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(
        "he_dapi_release.provenance.watermark_output",
        lambda image: (_ for _ in ()).throw(AssertionError("watermark must not run")),
    )
    with pytest.raises(OutputQCError) as exc:
        translate_with_provenance(
            _source(direction), direction=direction, model=_stub(direction, value / 255.0)
        )
    record = exc.value.record
    _assert_audit(record, direction, "OUTPUT_QC_FAIL")
    assert record["requested_direction"] == direction
    assert record["input_sha256"] == sha256_pixels(
        canonical_input(_source(direction), direction)
    )
    assert json.loads(exc.value.to_json()) == record


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_package_constant_output_quarantines_only_json(
    direction: str, tmp_path: Path
):
    output = tmp_path / "generated.png"
    with pytest.raises(OutputQCError) as exc:
        translate_to_file(
            _source(direction), output, direction=direction, model=_stub(direction, 0.0)
        )
    assert not output.exists()
    audit = tmp_path / "generated.png.abstention.json"
    assert audit.is_file()
    record = json.loads(audit.read_text())
    assert record == exc.value.record
    _assert_audit(record, direction, "OUTPUT_QC_FAIL")
    assert not list(tmp_path.glob("*.png"))


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_api_constant_output_returns_nonpixel_abstention_record(
    direction: str, monkeypatch: pytest.MonkeyPatch
):
    from src.backend import main

    source = _source(direction)
    payload = io.BytesIO()
    Image.fromarray(source).save(payload, format="PNG")
    info = {**_identity(direction), "sha256": WEIGHT_SHA256[direction], "checkpoint": "fixture.pt"}
    monkeypatch.setattr(main, "_require_model", lambda actual, requested=None: info)
    monkeypatch.setattr("src.backend.direction.resolve_direction", lambda requested, image: direction)
    monkeypatch.setattr(
        "src.utils.resource_monitor.get_ram_state",
        lambda: {"used_pct": 0, "avail_mb": 1024},
    )
    monkeypatch.setattr(
        main,
        "_run_inference",
        lambda tile, actual, checkpoint: np.zeros((64, 96), dtype=np.uint8)
        if direction == "he2dapi"
        else np.zeros((64, 96, 3), dtype=np.uint8),
    )
    monkeypatch.setattr(
        "he_dapi_release.provenance.watermark_output",
        lambda image: (_ for _ in ()).throw(AssertionError("watermark must not run")),
    )
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main.translate(UploadFile(filename="input.png", file=io.BytesIO(payload.getvalue())), "auto"))
    assert exc.value.status_code == 422
    record = exc.value.detail
    _assert_audit(record, direction, "OUTPUT_QC_FAIL")
    assert record["requested_direction"] == "auto"


@pytest.mark.parametrize(
    "pixels,code",
    (
        (np.array([[0.0, np.nan]], dtype=np.float32), "OUTPUT_INVALID"),
        (np.array([[0.0, np.inf]], dtype=np.float32), "OUTPUT_INVALID"),
        (np.array([[0.0, 256.0]], dtype=np.float32), "OUTPUT_INVALID"),
        (np.array([[-1.0, 0.0]], dtype=np.float32), "OUTPUT_INVALID"),
        (np.array([[0.0, 0.5]], dtype=np.float32), "OUTPUT_QC_FAIL"),
        (np.zeros((2, 2, 2), dtype=np.uint8), "OUTPUT_INVALID"),
        (np.array([["0", "1"]]), "OUTPUT_INVALID"),
    ),
)
def test_nonfinite_range_shape_and_dtype_output_invalid(pixels: np.ndarray, code: str):
    with pytest.raises(OutputQCError) as exc:
        add_provenance(_source("he2dapi"), pixels, **_identity("he2dapi"))
    _assert_audit(exc.value.record, "he2dapi", code)


def test_nonfinite_package_output_is_rejected_before_cast():
    with pytest.raises(OutputQCError) as exc:
        translate_with_provenance(
            _source("he2dapi"), model=_stub("he2dapi", float("nan"))
        )
    _assert_audit(exc.value.record, "he2dapi", "OUTPUT_INVALID")


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_wsi_constant_output_persists_only_abstention_metadata(
    direction: str, tmp_path: Path
):
    limits = WSILimits(
        max_input_bytes=1024 * 1024,
        max_pixels=10000,
        max_output_bytes=1024 * 1024,
        max_scratch_bytes=1024 * 1024,
        max_merge_bytes=1024 * 1024,
        max_workers=1,
        max_queue=1,
        wall_seconds=10,
        tile_size=16,
        stride=8,
    )
    worker = WSIWorker(tmp_path, limits)

    def constant(tile):
        return np.zeros((16, 16), dtype=np.uint8) if direction == "he2dapi" else np.zeros((16, 16, 3), dtype=np.uint8)

    job_id = worker.submit_array(_source(direction), direction, _identity(direction), constant)
    status = worker.wait(job_id)
    assert status["state"] == "abstained"
    assert status["status"] == "ABSTAINED"
    assert status["output_sha256"] is None
    assert status["output_pixels_returned"] is False
    _assert_audit(status["abstention"], direction, "OUTPUT_QC_FAIL")
    job = tmp_path / "jobs" / job_id
    assert (job / "abstention.json").is_file()
    assert not (job / "output.png").exists()
    assert not (job / "tiles").exists()


def test_wsi_invalid_tile_has_nonpixel_output_invalid_audit(tmp_path: Path):
    worker = WSIWorker(
        tmp_path,
        WSILimits(
            max_pixels=10000,
            max_output_bytes=1024 * 1024,
            max_scratch_bytes=1024 * 1024,
            max_merge_bytes=1024 * 1024,
            max_workers=1,
            max_queue=1,
            wall_seconds=10,
            tile_size=16,
            stride=8,
        ),
    )

    def nonfinite(tile):
        return np.full((16, 16), np.nan, dtype=np.float32)

    job_id = worker.submit_array(_source("he2dapi"), "he2dapi", _identity("he2dapi"), nonfinite)
    status = worker.wait(job_id)
    assert status["state"] == "failed"
    assert status["status"] == "ABSTAINED"
    _assert_audit(status["abstention"], "he2dapi", "OUTPUT_INVALID")
    job = tmp_path / "jobs" / job_id
    assert (job / "abstention.json").is_file()
    assert not (job / "output.png").exists()
