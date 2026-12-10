"""P0-4b fail-closed structural QC tests; no model/checkpoint loading."""
from __future__ import annotations

import asyncio
import io
import json

import numpy as np
import pytest
from fastapi import HTTPException, UploadFile
from PIL import Image

from he_dapi_release import MODEL_IDS, PREPROCESSING, WEIGHT_SHA256
from he_dapi_release.provenance import PROVENANCE_KEY
from src.backend import main


DIRECTIONS = ("he2dapi", "dapi2he")


def _upload(payload: bytes) -> UploadFile:
    return UploadFile(filename="fixture.png", file=io.BytesIO(payload))


def _png(image: np.ndarray) -> bytes:
    payload = io.BytesIO()
    Image.fromarray(image).save(payload, format="PNG")
    return payload.getvalue()


def _chromatic(direction: str) -> np.ndarray:
    image = np.zeros((64, 96, 3), dtype=np.uint8)
    if direction == "dapi2he":
        image[16:48, 24:72, 2] = 255  # demonstrated blue-only pseudocolor DAPI
    else:
        image[..., 0] = 210
        image[..., 1] = 120
        image[..., 2] = 170
        image[16:48, 24:72] = 220
    return image


def _model_info(direction: str) -> dict:
    return {
        "direction": direction,
        "model_id": MODEL_IDS[direction],
        "model_sha256": WEIGHT_SHA256[direction],
        "sha256": WEIGHT_SHA256[direction],
        "expected_sha256": WEIGHT_SHA256[direction],
        "preprocessing": PREPROCESSING[direction],
        "checkpoint": "synthetic-fixture-only.pt",
        "ready": True,
    }


def _safe_ram(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "src.utils.resource_monitor.get_ram_state",
        lambda: {"used_pct": 0, "avail_mb": 1024},
    )


def _error_code(exc: pytest.ExceptionInfo[HTTPException]) -> str:
    assert exc.value.detail["abstain"] is True
    return exc.value.detail["code"]


def test_auto_blue_pseudocolor_abstains_before_model_or_watermark(
    monkeypatch: pytest.MonkeyPatch,
):
    _safe_ram(monkeypatch)
    monkeypatch.setattr(
        main, "_require_model", lambda direction: (_ for _ in ()).throw(AssertionError("model access"))
    )
    monkeypatch.setattr(
        main,
        "_run_inference",
        lambda *args: (_ for _ in ()).throw(AssertionError("inference called")),
    )
    monkeypatch.setattr(
        main,
        "add_provenance",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("watermark called")),
    )
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main.translate(_upload(_png(_chromatic("dapi2he"))), "auto"))
    assert exc.value.status_code == 400
    assert _error_code(exc) == "DIRECTION_AMBIGUOUS"
    assert "direction=dapi2he" in exc.value.detail["message"]


@pytest.mark.parametrize("direction", DIRECTIONS)
@pytest.mark.parametrize("value", (0, 255))
def test_uniform_blank_input_abstains_before_model(
    direction: str, value: int, monkeypatch: pytest.MonkeyPatch
):
    _safe_ram(monkeypatch)
    monkeypatch.setattr(
        main, "_require_model", lambda actual: (_ for _ in ()).throw(AssertionError("model access"))
    )
    blank = np.full((32, 32, 3), value, dtype=np.uint8)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main.translate(_upload(_png(blank)), direction))
    assert exc.value.status_code == 400
    assert _error_code(exc) == "BLANK_INPUT"


@pytest.mark.parametrize(
    "payload,expected",
    ((b"", "EMPTY_UPLOAD"), (b"not an image", "INVALID_IMAGE")),
)
def test_empty_and_non_image_inputs_have_typed_client_errors(
    payload: bytes, expected: str, monkeypatch: pytest.MonkeyPatch
):
    _safe_ram(monkeypatch)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main.translate(_upload(payload), "he2dapi"))
    assert exc.value.status_code == 400
    assert _error_code(exc) == expected


def test_structurally_tiny_patch_is_a_client_error(monkeypatch: pytest.MonkeyPatch):
    _safe_ram(monkeypatch)
    tiny = np.arange(8 * 8 * 3, dtype=np.uint8).reshape(8, 8, 3)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main.translate(_upload(_png(tiny)), "he2dapi"))
    assert exc.value.status_code == 400
    assert _error_code(exc) == "PATCH_TOO_SMALL"


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_explicit_direction_success_retains_provenance(
    direction: str, monkeypatch: pytest.MonkeyPatch
):
    _safe_ram(monkeypatch)
    monkeypatch.setattr(main, "_require_model", lambda actual, requested=None: _model_info(actual))

    def fake_inference(tile, actual, checkpoint):
        assert actual == direction
        output = np.zeros((64, 96), dtype=np.uint8) if direction == "he2dapi" else np.zeros((64, 96, 3), dtype=np.uint8)
        output[0, 1] = 1
        return output

    monkeypatch.setattr(main, "_run_inference", fake_inference)

    async def call():
        response = await main.translate(
            _upload(_png(_chromatic(direction))), direction
        )
        return response, b"".join([chunk async for chunk in response.body_iterator])

    response, body = asyncio.run(call())
    assert response.headers["X-Direction"] == direction
    assert response.headers["X-Model-SHA256"] == WEIGHT_SHA256[direction]
    with Image.open(io.BytesIO(body)) as image:
        provenance = json.loads(image.info[PROVENANCE_KEY])
        assert np.any(np.array(image) != 0)
    assert provenance["direction"] == direction
    assert provenance["model_id"] == MODEL_IDS[direction]
    assert provenance["model_sha256"] == WEIGHT_SHA256[direction]
    assert provenance["preprocessing"] == PREPROCESSING[direction]
    assert provenance["output_sha256"] == response.headers["X-Output-SHA256"]


@pytest.mark.parametrize("reason", ("checkpoint missing", "checkpoint SHA-256 mismatch"))
def test_degraded_health_and_models_return_diagnostic_503(
    reason: str, monkeypatch: pytest.MonkeyPatch
):
    def degraded(direction: str) -> dict:
        if direction == "he2dapi":
            return {"direction": direction, "ready": True, "sha256": WEIGHT_SHA256[direction]}
        return {
            "direction": direction,
            "model_id": MODEL_IDS[direction],
            "ready": False,
            "expected_sha256": WEIGHT_SHA256[direction],
            "sha256": "0" * 64,
            "error": reason,
        }

    monkeypatch.setattr(main, "_model_info", degraded)
    for probe in (main.health, main.list_models):
        response = probe()
        assert response.status_code == 503
        payload = json.loads(response.body)
        assert payload["ready"] is False
        assert payload["status"] == "degraded"
        assert payload["error"]["code"] == "MODEL_NOT_READY"
        assert payload["models"]["dapi2he"]["error"] == reason
        assert payload["models"]["dapi2he"]["sha256"] == "0" * 64


def test_ready_health_remains_200_shape_and_require_model_is_typed(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(
        main,
        "_model_info",
        lambda direction: {"direction": direction, "ready": True, "sha256": WEIGHT_SHA256[direction]},
    )
    assert main.health()["ready"] is True
    monkeypatch.setattr(
        main,
        "_model_info",
        lambda direction: {
            "direction": direction,
            "ready": False,
            "error": "checkpoint missing",
            "expected_sha256": WEIGHT_SHA256[direction],
        },
    )
    with pytest.raises(HTTPException) as exc:
        main._require_model("dapi2he")
    assert exc.value.status_code == 503
    assert _error_code(exc) == "MODEL_UNAVAILABLE"
    assert exc.value.detail["expected_sha256"] == WEIGHT_SHA256["dapi2he"]


def test_react_displays_structured_abstention_message():
    from pathlib import Path

    source = Path("src/frontend/src/App.jsx").read_text()
    assert "payload.detail?.message" in source
    assert "payload.detail?.code" in source
