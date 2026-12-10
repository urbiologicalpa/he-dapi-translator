"""P0-1 selected-artifact distribution identity tests (no model/checkpoint load)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from unittest import mock

import numpy as np
import pytest

from he_dapi.model import (
    HF_REPO_ID,
    MODEL_IDS,
    WEIGHT_FILES,
    WEIGHT_SHA256,
    load_generator,
    resolve_weights,
)


ROOT = Path(__file__).resolve().parents[1]
DIRECTIONS = ("he2dapi", "dapi2he")


def test_package_release_identity_matches_local_manifest():
    manifest = json.loads((ROOT / "resources/models/manifest.json").read_text())
    assert manifest["schema_version"] == 1
    assert set(manifest["models"]) == set(DIRECTIONS)
    for direction in DIRECTIONS:
        spec = manifest["models"][direction]
        assert MODEL_IDS[direction] == spec["model_id"]
        assert WEIGHT_SHA256[direction] == spec["sha256"]
    assert WEIGHT_FILES == {
        "he2dapi": "he2dapi_unet_epoch200.pt",
        "dapi2he": "dapi2he_unet_stage25b_epoch20.pt",
    }


def test_backend_local_manifest_resolution_remains_same_sha():
    from src.backend.main import _model_info

    for direction in DIRECTIONS:
        info = _model_info(direction)
        assert info["ready"] is True
        assert info["model_id"] == MODEL_IDS[direction]
        assert info["sha256"] == WEIGHT_SHA256[direction]


def test_api_manifest_override_cannot_change_selected_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    from src.backend.main import _model_info

    manifest = json.loads((ROOT / "resources/models/manifest.json").read_text())
    manifest["models"]["dapi2he"]["sha256"] = "0" * 64
    override = tmp_path / "manifest.json"
    override.write_text(json.dumps(manifest))
    monkeypatch.setattr("src.backend.main.MANIFEST_PATH", override)
    info = _model_info("dapi2he")
    assert info["ready"] is False
    assert info["error"] == "manifest SHA-256 does not match the selected artifact"


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_exact_selected_local_artifact_resolves(direction: str):
    manifest = json.loads((ROOT / "resources/models/manifest.json").read_text())
    checkpoint = ROOT / manifest["models"][direction]["checkpoint"]
    assert resolve_weights(direction, checkpoint) == checkpoint


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_explicit_local_override_cannot_bypass_sha(direction: str, tmp_path: Path):
    wrong = tmp_path / f"{direction}-wrong.pt"
    wrong.write_bytes(b"not the selected generator")
    with mock.patch("he_dapi.model.torch.load") as torch_load:
        with pytest.raises(ValueError, match="SHA-256 mismatch"):
            load_generator(direction, weights=wrong)
    torch_load.assert_not_called()


@pytest.mark.parametrize("direction", DIRECTIONS)
def test_hub_download_uses_selected_filename_and_verifies_sha(
    direction: str, tmp_path: Path
):
    wrong = tmp_path / f"{direction}-hub.pt"
    wrong.write_bytes(b"wrong Hub content")
    with mock.patch("huggingface_hub.hf_hub_download", return_value=wrong) as download:
        with pytest.raises(ValueError, match="SHA-256 mismatch"):
            resolve_weights(direction)
    download.assert_called_once_with(repo_id=HF_REPO_ID, filename=WEIGHT_FILES[direction])


def test_package_preprocessing_matches_frozen_r2_fixture_matrix():
    from he_dapi import preprocess

    r2_dir = ROOT / "docs/research/s4/reverse/r2"
    fixtures = json.loads((r2_dir / "fixture_manifest.json").read_text())
    matrix = json.loads((r2_dir / "matrix.json").read_text())
    assert fixtures["rule_sha256"] == (
        "7dbe63cbafc141cd0fce6073d71ce01fe567ae16acd65a268d52f906687f1f2c"
    )
    assert matrix["verdict"] == "PASS"
    tensors = {}
    for name, fixture in fixtures["fixtures"].items():
        image = np.asarray(fixture["data"], dtype=np.uint8)
        assert hashlib.sha256(image.tobytes()).hexdigest() == fixture["pixels_sha256"]
        tensor = preprocess(image, "dapi2he")
        assert tensor.shape == (1, 1, 2, 4)
        assert str(tensor.dtype) == "torch.float32"
        digest = hashlib.sha256(tensor.numpy().tobytes()).hexdigest()
        assert digest == matrix["fixtures"][name]["tensor_bytes_sha256"]
        tensors[name] = tensor
    reference = tensors["grayscale"]
    for name in ("replicated_rgb", "blue_only_rgb", "luma_discordant_rgb"):
        assert tensors[name].numpy().tobytes() == reference.numpy().tobytes()


def test_missing_and_unknown_artifacts_fail_closed(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        resolve_weights("he2dapi", tmp_path / "missing.pt")
    with pytest.raises(FileNotFoundError):
        resolve_weights("dapi2he", tmp_path)
    with pytest.raises(ValueError, match="Unknown/unavailable direction"):
        resolve_weights("unknown", tmp_path)
