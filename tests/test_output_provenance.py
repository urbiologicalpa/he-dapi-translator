"""P0-4a persistent output provenance tests using synthetic fixtures only."""
from __future__ import annotations

import asyncio
import io
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest
import torch
from fastapi import UploadFile
from PIL import Image

from he_dapi import translate_to_file, translate_with_provenance
from he_dapi_release import MODEL_IDS, PREPROCESSING, WEIGHT_SHA256
from he_dapi_release.provenance import (
    PROVENANCE_KEY,
    WATERMARK_LABEL,
    add_provenance,
    canonical_input,
    encode_output,
    sha256_pixels,
)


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
        source[..., 0] = np.arange(96, dtype=np.uint8)[None, :] + 80
        source[..., 1] = 100
        source[..., 2] = 160
    else:
        source[16:48, 24:72, 2] = 200
    return source


def _stub(direction: str):
    class Stub:
        _he_dapi_provenance = _identity(direction)

        def __call__(self, tensor):
            _, _, height, width = tensor.shape
            channels = 1 if direction == "he2dapi" else 3
            base = tensor.new_full((1, channels, height, width), 0.5)
            ramp = torch.linspace(0, 0.1, width)[None, None, None, :]
            return base + ramp

    return Stub()


def _read_provenance(path: Path) -> tuple[np.ndarray, dict]:
    with Image.open(path) as image:
        if path.suffix == ".png":
            payload = image.info[PROVENANCE_KEY]
        else:
            payload = image.tag_v2[270]
        return np.array(image), json.loads(payload)


@pytest.mark.parametrize("direction", DIRECTIONS)
@pytest.mark.parametrize("suffix", (".png", ".tiff"))
def test_package_files_have_watermark_and_embedded_provenance(
    direction: str, suffix: str, tmp_path: Path
):
    source = _source(direction)
    output = tmp_path / f"result{suffix}"
    assert translate_to_file(source, output, direction=direction, model=_stub(direction)) == str(output)
    pixels, provenance = _read_provenance(output)
    assert pixels.shape == ((64, 96) if direction == "he2dapi" else (64, 96, 3))
    assert np.any(pixels[-1] != pixels[0])  # visible bottom-band pixels
    assert provenance["label"] == WATERMARK_LABEL
    assert provenance["model_id"] == MODEL_IDS[direction]
    assert provenance["model_sha256"] == WEIGHT_SHA256[direction]
    assert provenance["direction"] == direction
    assert provenance["preprocessing"] == PREPROCESSING[direction]
    assert provenance["input_sha256"] == sha256_pixels(canonical_input(source, direction))
    assert provenance["output_sha256"] == sha256_pixels(pixels)
    assert provenance["output_kind"] == (
        "synthetic DAPI visualization"
        if direction == "he2dapi"
        else "synthetic H&E-like visualization"
    )
    datetime.fromisoformat(provenance["generated_utc"].replace("Z", "+00:00"))
    assert provenance["generated_utc"].endswith("Z")


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_package_array_result_returns_matching_provenance(direction: str):
    source = _source(direction)
    pixels, provenance = translate_with_provenance(
        source, direction=direction, model=_stub(direction)
    )
    assert pixels.dtype == np.uint8
    assert provenance["output_sha256"] == sha256_pixels(pixels)
    assert np.any(pixels[-1] != pixels[0])


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_api_response_uses_actual_direction_and_embeds_identity(
    direction: str, monkeypatch: pytest.MonkeyPatch
):
    from src.backend import main

    source = _source(direction)
    upload_buffer = io.BytesIO()
    Image.fromarray(source).save(upload_buffer, format="PNG")
    info = {
        **_identity(direction),
        "sha256": WEIGHT_SHA256[direction],
        "checkpoint": "unused-fixture.pt",
    }
    monkeypatch.setattr(main, "_require_model", lambda actual, requested=None: info)
    monkeypatch.setattr(
        "src.backend.direction.resolve_direction", lambda requested, image: direction
    )
    monkeypatch.setattr(
        "src.utils.resource_monitor.get_ram_state",
        lambda: {"used_pct": 0, "avail_mb": 1024},
    )

    def fake_inference(tile, actual, checkpoint):
        assert actual == direction
        output = np.zeros((64, 96), dtype=np.uint8) if direction == "he2dapi" else np.zeros((64, 96, 3), dtype=np.uint8)
        output[0, 1] = 1
        return output

    monkeypatch.setattr(main, "_run_inference", fake_inference)

    async def call():
        upload = UploadFile(filename="input.png", file=io.BytesIO(upload_buffer.getvalue()))
        response = await main.translate(upload, "auto")
        body = b"".join([chunk async for chunk in response.body_iterator])
        return response, body

    response, body = asyncio.run(call())
    assert response.headers["X-Direction"] == direction
    assert response.headers["X-Model-Id"] == MODEL_IDS[direction]
    assert response.headers["X-Model-SHA256"] == WEIGHT_SHA256[direction]
    with Image.open(io.BytesIO(body)) as image:
        pixels = np.array(image)
        provenance = json.loads(image.info[PROVENANCE_KEY])
    assert provenance["direction"] == direction
    assert provenance["model_id"] == response.headers["X-Model-Id"]
    assert provenance["model_sha256"] == response.headers["X-Model-SHA256"]
    assert provenance["input_sha256"] == response.headers["X-Input-SHA256"]
    assert provenance["output_sha256"] == response.headers["X-Output-SHA256"]
    assert provenance["output_sha256"] == sha256_pixels(pixels)
    assert provenance["generated_utc"] == response.headers["X-Generated-UTC"]
    assert np.any(pixels != 0)


def test_unverified_or_mismatched_package_model_fails_before_inference():
    class Unverified:
        called = False

        def __call__(self, tensor):
            self.called = True
            raise AssertionError("must not infer")

    model = Unverified()
    with pytest.raises(ValueError, match="verified model provenance"):
        translate_with_provenance(_source("he2dapi"), model=model)
    assert model.called is False
    model._he_dapi_provenance = _identity("he2dapi")
    with pytest.raises(ValueError, match="matching direction"):
        translate_with_provenance(
            _source("dapi2he"), direction="dapi2he", model=model
        )
    assert model.called is False


def test_tampered_identity_or_output_metadata_fails_closed(tmp_path: Path):
    source = _source("dapi2he")
    raw = np.zeros((64, 96, 3), dtype=np.uint8)
    raw[0, 1] = 1
    marked, provenance = add_provenance(source, raw, **_identity("dapi2he"))
    wrong = _identity("dapi2he")
    wrong["model_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="model identity"):
        add_provenance(source, raw, **wrong)
    provenance["direction"] = "he2dapi"
    with pytest.raises(ValueError, match="model ID mismatch"):
        encode_output(marked, provenance, "PNG")
    output = tmp_path / "raw.jpg"
    with pytest.raises(ValueError, match="output must be .png, .tif, or .tiff"):
        translate_to_file(source, output, direction="dapi2he", model=_stub("dapi2he"))
    assert not output.exists()
    assert (tmp_path / "raw.jpg.abstention.json").is_file()


def test_react_consumes_actual_headers_and_downloads_original_response():
    source = Path("src/frontend/src/App.jsx").read_text()
    assert "res.headers.get('X-Direction')" in source
    assert "res.headers.get('X-Model-Id')" in source
    assert "res.headers.get('X-Model-SHA256')" in source
    assert "setResultDirection(responseDirection)" in source
    assert "setResultDirection(direction)" not in source
    assert "const downloadUrl = rawResultUrl || resultUrl" in source
    assert "Model SHA-256:" in source
    assert "H&amp;E-like visualization" in source


def test_built_react_bundle_exposes_response_provenance_contract():
    bundles = list(Path("src/frontend/dist/assets").glob("index-*.js"))
    assert len(bundles) == 1
    bundle = bundles[0].read_text()
    for header in (
        "X-Direction",
        "X-Model-Id",
        "X-Model-SHA256",
        "X-Input-SHA256",
        "X-Output-SHA256",
        "X-Generated-UTC",
    ):
        assert header in bundle
    assert "Download watermarked PNG + provenance" in bundle
    assert "Model SHA-256:" in bundle
