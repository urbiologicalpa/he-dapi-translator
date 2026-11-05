"""Reverse inference must use the trained paired U-Net, not the CycleGAN stub."""
from pathlib import Path

import numpy as np
import pytest
import torch

from src.models.infer import run_torch_model, to_dapi_uint8
from src.models.train_paired import UNetGenerator
from src.models.unified import UnifiedUNetGenerator


def test_dapi_rgb_uses_blue_channel_not_luma():
    rgb = np.zeros((2, 2, 3), dtype=np.uint8)
    rgb[..., 2] = 255
    assert np.array_equal(to_dapi_uint8(rgb), np.full((2, 2), 255, dtype=np.uint8))
    assert int(round(255 * 0.114)) == 29


def test_dapi_grayscale_is_preserved():
    gray = np.arange(16, dtype=np.uint8).reshape(4, 4)
    assert np.array_equal(to_dapi_uint8(gray), gray)
    assert np.array_equal(to_dapi_uint8(gray[..., None]), gray)


def test_grayscale_dapi_png_upload_matches_training_channel():
    import io

    from PIL import Image

    from src.backend.main import _decode_image

    dapi = np.random.default_rng(7).integers(0, 256, (32, 32), dtype=np.uint8)
    payload = io.BytesIO()
    Image.fromarray(dapi, mode="L").save(payload, format="PNG")
    decoded = _decode_image(payload.getvalue())
    assert decoded.shape == (32, 32, 3)
    assert np.array_equal(to_dapi_uint8(decoded), dapi)


def test_reverse_infer_uses_unet_checkpoint(tmp_path: Path):
    G = UNetGenerator(in_ch=1, out_ch=3, ngf=64).eval()
    ckpt = tmp_path / "g.pt"
    torch.save({"G": G.state_dict()}, ckpt)
    tile = np.random.default_rng(0).integers(0, 255, (32, 32), dtype=np.uint8)
    out = run_torch_model(tile, "dapi2he", str(ckpt))
    assert out.shape == (32, 32, 3)
    assert out.dtype == np.uint8

    inp = torch.from_numpy(tile).unsqueeze(0).unsqueeze(0).float() / 255.0
    expected = (G(inp * 2 - 1)[0].permute(1, 2, 0).detach().numpy() * 255).astype(np.uint8)
    assert np.allclose(out, expected, atol=1)


def test_unified_checkpoint_routes_both_directions(tmp_path: Path):
    G = UnifiedUNetGenerator().eval()
    ckpt = tmp_path / "u001.pt"
    torch.save({"G": G.state_dict(), "model_type": "u001"}, ckpt)
    rng = np.random.default_rng(1)
    he = rng.integers(0, 255, (64, 64, 3), dtype=np.uint8)
    dapi = rng.integers(0, 255, (64, 64), dtype=np.uint8)
    assert run_torch_model(he, "he2dapi", str(ckpt)).shape == (64, 64)
    assert run_torch_model(dapi, "dapi2he", str(ckpt)).shape == (64, 64, 3)


def test_inference_fails_closed_without_checkpoint():
    import pytest

    tile = np.zeros((8, 8, 3), dtype=np.uint8)
    with pytest.raises(ValueError, match="checkpoint is required"):
        run_torch_model(tile, "he2dapi")
    with pytest.raises(FileNotFoundError):
        run_torch_model(tile, "he2dapi", "/tmp/definitely-missing-he-dapi.pt")


def test_backend_wsi_route_is_disabled():
    import asyncio

    import pytest
    from fastapi import HTTPException

    from src.backend.main import translate_wsi

    with pytest.raises(HTTPException) as exc:
        asyncio.run(translate_wsi(None, "he2dapi"))
    assert exc.value.status_code == 501


def test_model_manifest_is_complete():
    import json
    from pathlib import Path

    manifest = json.loads(Path("resources/models/manifest.json").read_text())
    assert manifest["schema_version"] == 1
    for direction in ("he2dapi", "dapi2he"):
        spec = manifest["models"][direction]
        assert spec["model_id"]
        assert spec["revision"]
        assert spec["patch_size"] in (512, 1024)
        assert len(spec["sha256"]) == 64
        assert spec["target_channel"]
        assert spec["quality_status"]
        assert "luma" not in spec["preprocessing"].lower()
    assert "mihc[...,2]" in manifest["models"]["dapi2he"]["preprocessing"]


@pytest.mark.slow
def test_real_manifest_artifacts_pass_both_direction_api_contract():
    """M1 signature gate: real HEMIT input, pinned weights, signed output."""
    import asyncio
    import io
    import json

    import h5py
    from fastapi import UploadFile
    from PIL import Image

    from src.backend.main import _decode_image, health, translate

    async def call(direction: str, payload: bytes):
        upload = UploadFile(filename="patch.png", file=io.BytesIO(payload))
        response = await translate(upload, direction)
        body = b"".join([chunk async for chunk in response.body_iterator])
        return response, body

    manifest = json.loads(Path("resources/models/manifest.json").read_text())
    with h5py.File("data/processed/hemit_val_512.h5", "r") as handle:
        he = handle["he"][0]
        dapi = handle["mihc"][0, ..., 2]
    for direction, image, mode in (
        ("he2dapi", he, "L"),
        ("dapi2he", dapi, "RGB"),
    ):
        patch = image[224:288, 224:288]
        payload = io.BytesIO()
        Image.fromarray(patch).save(payload, format="PNG")
        spec = manifest["models"][direction]
        response, body = asyncio.run(call(direction, payload.getvalue()))
        assert response.status_code == 200
        assert response.headers["X-Direction"] == direction
        assert response.headers["X-Model-Id"] == spec["model_id"]
        assert response.headers["X-Model-SHA256"] == spec["sha256"]
        assert response.headers["X-Warning"] == "SYNTHETIC - not for diagnosis"
        with Image.open(io.BytesIO(body)) as output:
            assert output.size == (64, 64)
            assert output.mode == mode
    payload = io.BytesIO()
    Image.fromarray(dapi).save(payload, format="PNG")
    assert np.array_equal(to_dapi_uint8(_decode_image(payload.getvalue())), dapi)
    health_result = health()
    assert health_result["ready"] is True
    for direction, spec in manifest["models"].items():
        assert health_result["models"][direction]["sha256"] == spec["sha256"]
