"""Fast CPU checks for the registered H&E nuclei prior contract."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import h5py
import numpy as np
import pytest

from scripts.data.make_he_nuclei_masks import verify_prior


def _pair(
    tmp_path: Path,
    *,
    rows: int = 4,
    patch: int = 8,
    out_rows: int | None = None,
    out_patch: int | None = None,
    empties: set[int] | None = None,
) -> tuple[Path, Path]:
    src = tmp_path / "src.h5"
    out = tmp_path / "out.h5"
    with h5py.File(src, "w") as handle:
        handle.create_dataset(
            "he", data=np.zeros((rows, patch, patch, 3), dtype=np.uint8)
        )
    out_rows = rows if out_rows is None else out_rows
    out_patch = patch if out_patch is None else out_patch
    empties = empties or set()
    masks = np.zeros((out_rows, out_patch, out_patch), dtype=np.uint8)
    for index in range(out_rows):
        if index not in empties:
            masks[index, 0, 0] = 255
    with h5py.File(out, "w") as handle:
        handle.create_dataset("he_nuclei", data=masks)
    return src, out


def test_verify_prior_accepts_aligned_output(tmp_path: Path):
    src, out = _pair(tmp_path)
    stats = verify_prior(src, out, patch=8, expected_rows=4)
    assert stats["actual_rows"] == 4
    assert stats["source_rows"] == 4
    assert stats["non_empty_rate"] == 1.0
    assert stats["empty_indices"] == []


def test_verify_prior_rejects_expected_row_mismatch(tmp_path: Path):
    src, out = _pair(tmp_path)
    with pytest.raises(ValueError, match="expected 5 rows, found 4"):
        verify_prior(src, out, patch=8, expected_rows=5)


def test_verify_prior_rejects_source_row_mismatch(tmp_path: Path):
    src, out = _pair(tmp_path, rows=4, out_rows=3)
    with pytest.raises(ValueError, match="row mismatch: source 4, output 3"):
        verify_prior(src, out, patch=8, expected_rows=None)


def test_verify_prior_rejects_wrong_shape(tmp_path: Path):
    src, out = _pair(tmp_path, patch=8, out_patch=4)
    with pytest.raises(ValueError, match="does not match"):
        verify_prior(src, out, patch=8, expected_rows=4)


def test_verify_prior_rejects_all_empty_masks(tmp_path: Path):
    src, out = _pair(tmp_path, rows=2, empties={0, 1})
    with pytest.raises(ValueError, match="no non-empty masks"):
        verify_prior(src, out, patch=8, expected_rows=2)


def test_verify_prior_reports_non_empty_rate(tmp_path: Path):
    src, out = _pair(tmp_path, rows=4, empties={1, 3})
    stats = verify_prior(src, out, patch=8, expected_rows=4)
    assert stats["non_empty"] == 2
    assert stats["non_empty_rate"] == 0.5
    assert stats["empty_indices"] == [1, 3]


def test_module_import_does_not_load_stardist():
    root = Path(__file__).resolve().parents[1]
    code = (
        "import sys\n"
        "import scripts.data.make_he_nuclei_masks as module\n"
        "for name in ('stardist', 'tensorflow', 'csbdeep'):\n"
        "    assert name not in sys.modules, name\n"
        "print(module.DETECTOR)\n"
    )
    env = {**os.environ, "PYTHONPATH": str(root)}
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert "stardist_2D_versatile_he" in result.stdout
