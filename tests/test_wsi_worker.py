"""P0-3 tiny synthetic WSI worker/tiling tests; no slide or model loading."""
from __future__ import annotations

import asyncio
import json
import threading
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from fastapi import HTTPException
from PIL import Image

from he_dapi_release import MODEL_IDS, PREPROCESSING, WEIGHT_SHA256, sha256_file
from he_dapi_release.provenance import PROVENANCE_KEY
from src.backend.wsi_worker import WSIError, WSILimits, WSIWorker
from src.utils.tiling import TiledInference


DIRECTIONS = ("he2dapi", "dapi2he")


def _limits(**updates) -> WSILimits:
    values = {
        "max_input_bytes": 1024 * 1024,
        "max_pixels": 4096,
        "max_output_bytes": 1024 * 1024,
        "max_scratch_bytes": 1024 * 1024,
        "max_merge_bytes": 1024 * 1024,
        "max_workers": 1,
        "max_queue": 2,
        "wall_seconds": 10.0,
        "tile_size": 16,
        "stride": 8,
    }
    values.update(updates)
    return WSILimits(**values)


def _info(direction: str) -> dict:
    return {
        "direction": direction,
        "model_id": MODEL_IDS[direction],
        "model_sha256": WEIGHT_SHA256[direction],
        "preprocessing": PREPROCESSING[direction],
    }


def _image() -> np.ndarray:
    image = np.zeros((32, 48, 3), dtype=np.uint8)
    image[..., 0] = np.arange(48, dtype=np.uint8)[None, :]
    image[..., 1] = np.arange(32, dtype=np.uint8)[:, None]
    image[..., 2] = 100
    image[8:24, 12:36, 2] = 220
    return image


def _tile_fn(direction: str):
    def run(tile: np.ndarray) -> np.ndarray:
        return 255 - tile[..., 1] if direction == "he2dapi" else 255 - tile

    return run


def _expected(direction: str, image: np.ndarray) -> np.ndarray:
    return 255 - image[..., 1] if direction == "he2dapi" else 255 - image


@pytest.mark.parametrize("shape", ((3, 5), (17, 19), (33, 35)))
def test_tiling_ragged_small_coverage_and_no_overlap_seams(shape: tuple[int, int]):
    height, width = shape
    image = np.random.default_rng(height * width).integers(
        0, 255, (height, width, 3), dtype=np.uint8
    )
    tiler = TiledInference(tile_size=16, stride=8, blend="uniform")
    covered = np.zeros(shape, dtype=np.uint32)
    tiles = []
    for (y, x), tile in tiler.extract_tiles(image):
        assert tile.shape == (16, 16, 3)
        y1, x1 = min(y + 16, height), min(x + 16, width)
        covered[y:y1, x:x1] += 1
        tiles.append(((y, x), 255 - tile))
    assert int(covered.min()) >= 1
    merged = tiler.merge_tiles(tiles, (height, width, 3))
    assert np.array_equal(merged, 255 - image)


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_worker_success_direction_identity_provenance_and_cleanup(
    direction: str, tmp_path: Path
):
    worker = WSIWorker(tmp_path, _limits())
    image = _image()
    job_id = worker.submit_array(image, direction, _info(direction), _tile_fn(direction))
    status = worker.wait(job_id)
    assert status["state"] == "completed"
    assert status["completed_tiles"] == status["total_tiles"]
    assert status["model_id"] == MODEL_IDS[direction]
    assert status["model_sha256"] == WEIGHT_SHA256[direction]
    output = Path(status["output"])
    assert sha256_file(output) == status["output_file_sha256"]
    with Image.open(output) as rendered:
        pixels = np.array(rendered)
        provenance = json.loads(rendered.info[PROVENANCE_KEY])
    expected = _expected(direction, image)
    assert np.array_equal(pixels[:8], expected[:8])  # seam-free unwatermarked region
    assert np.any(pixels[-8:] != expected[-8:])  # persistent final-pixel watermark
    assert provenance["direction"] == direction
    assert provenance["model_id"] == MODEL_IDS[direction]
    assert provenance["model_sha256"] == WEIGHT_SHA256[direction]
    assert provenance["preprocessing"] == PREPROCESSING[direction]
    assert provenance["output_kind"] == (
        "synthetic DAPI visualization" if direction == "he2dapi" else "synthetic H&E-like visualization"
    )
    assert not (output.parent / "tiles").exists()


def test_resume_verifies_and_reuses_atomic_tile_checkpoints(tmp_path: Path):
    limits = _limits()
    worker = WSIWorker(tmp_path, limits)
    calls = []

    def fail_third(tile):
        calls.append(1)
        if len(calls) == 3:
            raise RuntimeError("synthetic tile failure")
        return 255 - tile

    job_id = worker.submit_array(_image(), "dapi2he", _info("dapi2he"), fail_third)
    failed = worker.wait(job_id)
    assert failed["state"] == "failed"
    assert failed["completed_tiles"] == 2
    checkpoint = json.loads((tmp_path / "jobs" / job_id / "checkpoint.json").read_text())
    assert checkpoint["next_tile"] == 2
    assert not (tmp_path / "jobs" / job_id / "output.png").exists()

    resumed = WSIWorker(tmp_path, limits)
    resumed_calls = []

    def succeed(tile):
        resumed_calls.append(1)
        return 255 - tile

    resumed.resume(job_id, succeed)
    completed = resumed.wait(job_id)
    assert completed["state"] == "completed"
    assert len(resumed_calls) == completed["total_tiles"] - 2


def test_resume_rejects_tampered_checkpoint_without_inference(tmp_path: Path):
    worker = WSIWorker(tmp_path, _limits())
    calls = []

    def fail_second(tile):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("stop after one cached tile")
        return 255 - tile[..., 1]

    job_id = worker.submit_array(_image(), "he2dapi", _info("he2dapi"), fail_second)
    assert worker.wait(job_id)["state"] == "failed"
    tile = tmp_path / "jobs" / job_id / "tiles" / "00000000.npy"
    with tile.open("ab") as handle:
        handle.write(b"tamper")
    resumed = WSIWorker(tmp_path, _limits())
    resumed.resume(job_id, lambda tile: (_ for _ in ()).throw(AssertionError("must not infer")))
    failed = resumed.wait(job_id)
    assert failed["state"] == "failed"
    assert failed["error"]["code"] == "WSI_CHECKPOINT_INVALID"


def test_cancel_rolls_back_partial_tiles_and_blocks_resume(tmp_path: Path):
    worker = WSIWorker(tmp_path, _limits())
    started = threading.Event()
    release = threading.Event()

    def blocking(tile):
        started.set()
        assert release.wait(5)
        return 255 - tile

    job_id = worker.submit_array(_image(), "dapi2he", _info("dapi2he"), blocking)
    assert started.wait(5)
    assert worker.cancel(job_id)["state"] == "cancel_requested"
    release.set()
    status = worker.wait(job_id)
    assert status["state"] == "canceled"
    assert not (tmp_path / "jobs" / job_id / "tiles").exists()
    assert not (tmp_path / "jobs" / job_id / "output.png").exists()
    with pytest.raises(WSIError, match="cannot resume"):
        worker.resume(job_id, _tile_fn("dapi2he"))


def test_queue_limit_and_wall_deadline_fail_closed(tmp_path: Path):
    worker = WSIWorker(tmp_path, _limits(max_queue=1))
    started = threading.Event()
    release = threading.Event()

    def blocking(tile):
        started.set()
        assert release.wait(5)
        return 255 - tile[..., 1]

    job_id = worker.submit_array(_image(), "he2dapi", _info("he2dapi"), blocking)
    assert started.wait(5)
    with pytest.raises(WSIError) as exc:
        worker.submit_array(_image(), "he2dapi", _info("he2dapi"), _tile_fn("he2dapi"))
    assert exc.value.code == "WSI_QUEUE_FULL"
    worker.cancel(job_id)
    release.set()
    assert worker.wait(job_id)["state"] == "canceled"

    expired = WSIWorker(tmp_path / "expired", _limits(wall_seconds=0))
    expired_id = expired.submit_array(
        _image(), "he2dapi", _info("he2dapi"), _tile_fn("he2dapi")
    )
    status = expired.wait(expired_id)
    assert status["state"] == "failed"
    assert status["error"]["code"] == "WSI_DEADLINE_EXCEEDED"
    assert not (tmp_path / "expired" / "jobs" / expired_id / "output.png").exists()


@pytest.mark.parametrize(
    "updates,code",
    (
        ({"max_output_bytes": 1}, "WSI_OUTPUT_BUDGET_EXCEEDED"),
        ({"max_scratch_bytes": 1}, "WSI_SCRATCH_BUDGET_EXCEEDED"),
        ({"max_merge_bytes": 1}, "WSI_MERGE_BUDGET_EXCEEDED"),
        ({"max_pixels": 10}, "WSI_PIXEL_LIMIT"),
    ),
)
def test_configured_budgets_reject_before_job_creation(
    updates: dict, code: str, tmp_path: Path
):
    worker = WSIWorker(tmp_path, _limits(**updates))
    with pytest.raises(WSIError) as exc:
        worker.submit_array(_image(), "he2dapi", _info("he2dapi"), _tile_fn("he2dapi"))
    assert exc.value.code == code
    assert not any((tmp_path / "jobs").iterdir())


def test_free_disk_input_format_and_direction_identity_guards(tmp_path: Path):
    worker = WSIWorker(tmp_path, _limits())
    original = __import__("shutil").disk_usage
    __import__("shutil").disk_usage = lambda path: original(path)._replace(free=0)
    try:
        with pytest.raises(WSIError) as exc:
            worker.submit_array(_image(), "he2dapi", _info("he2dapi"), _tile_fn("he2dapi"))
        assert exc.value.code == "WSI_DISK_SPACE_EXCEEDED"
    finally:
        __import__("shutil").disk_usage = original
    with pytest.raises(WSIError) as exc:
        worker.submit_png(b"not-a-real-slide", "he2dapi", _info("he2dapi"), _tile_fn("he2dapi"))
    assert exc.value.code == "INVALID_IMAGE"
    wrong = _info("dapi2he")
    wrong["model_sha256"] = "0" * 64
    with pytest.raises(WSIError) as exc:
        worker.submit_array(_image(), "dapi2he", wrong, _tile_fn("dapi2he"))
    assert exc.value.code == "WSI_MODEL_IDENTITY_MISMATCH"


def test_wsi_api_is_disabled_by_default(monkeypatch: pytest.MonkeyPatch):
    from src.backend import main

    monkeypatch.delenv("HE_DAPI_WSI_ENABLED", raising=False)
    monkeypatch.setattr(main, "_WSI_WORKER", None)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main.translate_wsi(None))
    assert exc.value.status_code == 501
    assert exc.value.detail["code"] == "WSI_DISABLED"
    with pytest.raises(HTTPException) as status_exc:
        main.wsi_job_status("0" * 32)
    assert status_exc.value.status_code == 501


def test_opt_in_api_job_and_hash_checked_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    from src.backend import main

    worker = WSIWorker(tmp_path, _limits())
    monkeypatch.setenv("HE_DAPI_WSI_ENABLED", "1")
    monkeypatch.setattr(main, "_WSI_WORKER", worker)
    monkeypatch.setattr(main, "_require_model", lambda direction: _info(direction) | {"checkpoint": "fixture.pt"})
    monkeypatch.setattr(
        main,
        "_infer_tile",
        lambda tile, direction, checkpoint: _tile_fn(direction)(tile),
    )
    payload = BytesIO()
    Image.fromarray(_image()).save(payload, format="PNG")
    upload = main.UploadFile(filename="fixture.png", file=BytesIO(payload.getvalue()))
    response = asyncio.run(main.translate_wsi(upload, "dapi2he"))
    assert response.status_code == 202
    job_id = json.loads(response.body)["job_id"]
    assert worker.wait(job_id)["state"] == "completed"
    download = main.wsi_job_download(job_id)
    assert download.headers["X-Direction"] == "dapi2he"
    assert download.headers["X-Model-SHA256"] == WEIGHT_SHA256["dapi2he"]
    assert sha256_file(download.path) == worker.get_status(job_id)["output_file_sha256"]


def test_tiff_and_input_byte_limit_are_rejected(tmp_path: Path):
    worker = WSIWorker(tmp_path, _limits(max_input_bytes=8))
    with pytest.raises(WSIError) as exc:
        worker.submit_png(b"123456789", "he2dapi", _info("he2dapi"), _tile_fn("he2dapi"))
    assert exc.value.code == "UPLOAD_TOO_LARGE"
    worker = WSIWorker(tmp_path, _limits())
    payload = BytesIO()
    Image.fromarray(_image()).save(payload, format="TIFF")
    with pytest.raises(WSIError) as exc:
        worker.submit_png(payload.getvalue(), "he2dapi", _info("he2dapi"), _tile_fn("he2dapi"))
    assert exc.value.code == "REAL_WSI_LOADER_UNAVAILABLE"
