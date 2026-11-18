"""Tests for the M1 soft H&E-nuclei prior input channel."""
import sys
from pathlib import Path

import h5py
import numpy as np
import pytest

from src.models.datasets import PairedHEMITDataset


def _write_pair(path: Path, n: int = 2, patch: int = 8) -> None:
    he = np.zeros((n, patch, patch, 3), dtype=np.uint8)
    he[..., 0] = 100
    he[..., 1] = 150
    he[..., 2] = 200
    mihc = np.zeros((n, patch, patch, 3), dtype=np.uint8)
    mihc[..., 2] = 30
    with h5py.File(path, "w") as f:
        f.create_dataset("he", data=he)
        f.create_dataset("mihc", data=mihc)
        f.attrs["patch_size"] = patch


def _write_prior(path: Path, n: int = 2, patch: int = 8, value: float = 0.25) -> None:
    with h5py.File(path, "w") as f:
        f.create_dataset(
            "he_nuclei",
            data=np.full((n, patch, patch), value, dtype=np.float32),
        )


def test_default_input_stays_three_channels(tmp_path):
    data = tmp_path / "pair.h5"
    prior = tmp_path / "prior.h5"
    _write_pair(data)
    _write_prior(prior)
    ds = PairedHEMITDataset(
        h5_path=str(data), patch_size=8, augment=False, indices=range(1),
        he_nuclei_h5=str(prior),
    )
    sample = ds[0]
    assert tuple(sample["he"].shape) == (3, 8, 8)
    assert tuple(sample["he_nuclei"].shape) == (1, 8, 8)


def test_prior_as_input_yields_four_channels_and_keeps_target(tmp_path):
    data = tmp_path / "pair.h5"
    prior = tmp_path / "prior.h5"
    _write_pair(data)
    _write_prior(prior, value=0.25)
    ds = PairedHEMITDataset(
        h5_path=str(data), patch_size=8, augment=False, indices=range(1),
        he_nuclei_h5=str(prior), he_nuclei_as_input=True,
    )
    sample = ds[0]
    he = sample["he"]
    assert tuple(he.shape) == (4, 8, 8)
    assert he[0, 0, 0].item() == pytest.approx(100 / 127.5 - 1.0)
    assert he[3, 0, 0].item() == pytest.approx(0.25 * 2.0 - 1.0)
    target = sample["he_nuclei"]
    assert tuple(target.shape) == (1, 8, 8)
    assert target[0, 0, 0].item() == pytest.approx(0.25)


def test_missing_prior_fails_closed(tmp_path):
    data = tmp_path / "pair.h5"
    _write_pair(data)
    with pytest.raises(RuntimeError, match="requires he_nuclei_h5"):
        PairedHEMITDataset(
            h5_path=str(data), patch_size=8, augment=False,
            he_nuclei_as_input=True,
        )


def test_row_count_mismatch_fails_closed(tmp_path):
    data = tmp_path / "pair.h5"
    prior = tmp_path / "prior.h5"
    _write_pair(data, n=2)
    _write_prior(prior, n=3)
    with pytest.raises(RuntimeError, match="row mismatch"):
        PairedHEMITDataset(
            h5_path=str(data), patch_size=8, augment=False,
            he_nuclei_h5=str(prior), he_nuclei_as_input=True,
        )


def test_spatial_mismatch_fails_closed(tmp_path):
    data = tmp_path / "pair.h5"
    prior = tmp_path / "prior.h5"
    _write_pair(data, n=2, patch=8)
    _write_prior(prior, n=2, patch=4)
    ds = PairedHEMITDataset(
        h5_path=str(data), patch_size=8, augment=False, indices=range(1),
        he_nuclei_h5=str(prior), he_nuclei_as_input=True,
    )
    with pytest.raises(RuntimeError, match="shape mismatch"):
        _ = ds[0]


def test_source_extra_channels_rejected_with_prior_input(tmp_path, monkeypatch):
    from src.models import train_paired

    cfg = tmp_path / "cfg.yaml"
    cfg.write_text(
        "data:\n"
        "  direction: dapi2he\n"
        "  source_extra_channels: [0]\n"
        "  he_nuclei_as_input: true\n"
        "model:\n"
        "  loss:\n"
        "    he_nuclei_weight: 0.0\n"
    )
    monkeypatch.setattr(
        sys, "argv",
        ["train_paired", "--config", str(cfg), "--dummy"],
    )
    with pytest.raises(SystemExit, match="not supported with he_nuclei_as_input"):
        train_paired.main()
