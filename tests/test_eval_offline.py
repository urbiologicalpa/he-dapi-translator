"""Regression tests for fail-closed, provenance-aware offline evaluation."""
import json
from pathlib import Path

import h5py
import numpy as np
import pytest

from src.models.eval_offline import (
    _cluster_bootstrap,
    _load_provenance,
    _manifest_identity,
    _validate_h5,
)


def test_provenance_and_cluster_bootstrap_are_deterministic(tmp_path: Path):
    for split_dir in ("input", "label"):
        directory = tmp_path / "val" / split_dir
        directory.mkdir(parents=True)
        for name in (
            "[1,2]_patch_0_0.tif",
            "[1,2]_patch_0_1.tif",
            "[3,4]_patch_0_0.tif",
            "[3,4]_patch_0_1.tif",
        ):
            (directory / name).touch()

    rows = _load_provenance(str(tmp_path), "val", 4)
    assert [row["group_id"] for row in rows] == ["[1,2]", "[1,2]", "[3,4]", "[3,4]"]
    for index, row in enumerate(rows):
        row.update(L1=float(index), PSNR_dB=20.0 + index, SSIM=0.5 + index / 100)

    first = _cluster_bootstrap(rows, resamples=200, seed=17)
    second = _cluster_bootstrap(rows, resamples=200, seed=17)
    assert first == second
    assert first["groups"] == 2
    assert "not verified patient IDs" in first["scope"]
    assert first["metrics"]["L1"]["mean"] == pytest.approx(1.5)
    assert len(first["metrics"]["L1"]["ci95"]) == 2


def test_manifest_identity_fails_on_sha_or_patch_mismatch(tmp_path: Path):
    checkpoint = tmp_path / "generator.pt"
    checkpoint.write_bytes(b"real-artifact")
    import hashlib

    sha = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"models": {"he2dapi": {
        "model_id": "forward-test",
        "revision": "epoch1",
        "architecture": "unet-ngf64",
        "preprocessing": "test",
        "target_channel": "DAPI",
        "quality_status": "test",
        "patch_size": 512,
        "sha256": sha,
    }}}))

    identity = _manifest_identity(str(manifest), str(checkpoint), "he2dapi", 512)
    assert identity["model_id"] == "forward-test"
    assert identity["checkpoint_sha256"] == sha
    checkpoint.write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        _manifest_identity(str(manifest), str(checkpoint), "he2dapi", 512)
    loose = _manifest_identity(
        str(manifest), str(checkpoint), "he2dapi", 512, allow_unmanifested=True
    )
    assert loose["manifest_status"] == "UNMANIFESTED_OR_MISMATCH"
    assert loose["manifest_expected_sha256"] == sha
    checkpoint.write_bytes(b"real-artifact")
    with pytest.raises(ValueError, match="patch size"):
        _manifest_identity(str(manifest), str(checkpoint), "he2dapi", 256)
    loose_patch = _manifest_identity(
        str(manifest), str(checkpoint), "he2dapi", 256, allow_unmanifested=True
    )
    assert loose_patch["manifest_status"] == "UNMANIFESTED_OR_MISMATCH"
    assert loose_patch["evaluation_requested_patch_size"] == 256


def test_h5_validation_never_falls_back_to_dummy_data(tmp_path: Path):
    missing = tmp_path / "missing.h5"
    with pytest.raises(FileNotFoundError):
        _validate_h5(str(missing), 1)

    path = tmp_path / "val.h5"
    with h5py.File(path, "w") as handle:
        handle.create_dataset("he", data=np.zeros((2, 4, 4, 3), dtype=np.uint8))
        handle.create_dataset("mihc", data=np.zeros((2, 4, 4, 3), dtype=np.uint8))
    _validate_h5(str(path), 2)
    with pytest.raises(ValueError, match="contains 2 rows"):
        _validate_h5(str(path), 3)
