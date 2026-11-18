import numpy as np
import pytest
from scipy import ndimage as ndi

from src.research.registration import (
    estimate_translation,
    group_summary,
    normalize_for_correlation,
    summarize,
)


def _blob(size=128, y=64, x=64, sigma=5.0):
    yy, xx = np.mgrid[0:size, 0:size]
    return np.exp(-((yy - y) ** 2 + (xx - x) ** 2) / (2 * sigma ** 2)).astype(
        np.float32
    )


def test_estimate_translation_recovers_known_shift():
    reference = _blob()
    moving = ndi.shift(reference, (3.0, -2.0), order=1, mode="nearest")
    shift = estimate_translation(reference, moving, scale=1.0, sigma=4.0)
    assert np.allclose(np.abs(shift), [3.0, 2.0], atol=0.75)


def test_estimate_translation_constant_image_is_zero():
    image = np.full((32, 32), 7.0, dtype=np.float32)
    assert np.allclose(estimate_translation(image, image), [0.0, 0.0])


def test_estimate_translation_rejects_shape_mismatch():
    with pytest.raises(ValueError):
        estimate_translation(np.zeros((8, 8)), np.zeros((8, 9)))


def test_normalize_for_correlation_constant_is_zero():
    out = normalize_for_correlation(np.full((16, 16), 3.0))
    assert out.shape == (16, 16)
    assert np.allclose(out, 0.0)


def test_summarize_and_group_summary():
    rows = [
        {
            "index": 0,
            "source_file": "[1,2]_patch_0_0.tif",
            "group_id": "[1,2]",
            "shift_magnitude_px": 0.1,
            "shift_dy_dx": [0.0, 0.1],
            "ncc_zero": 0.9,
            "ncc_shifted": 0.91,
        },
        {
            "index": 10,
            "source_file": "[1,2]_patch_1_0.tif",
            "group_id": "[1,2]",
            "shift_magnitude_px": 8.0,
            "shift_dy_dx": [-6.0, 5.3],
            "ncc_zero": 0.3,
            "ncc_shifted": 0.7,
        },
        {
            "index": 20,
            "source_file": "[3,4]_patch_0_0.tif",
            "group_id": "[3,4]",
            "shift_magnitude_px": 1.0,
            "shift_dy_dx": [1.0, 0.0],
            "ncc_zero": 0.8,
            "ncc_shifted": 0.81,
        },
    ]
    agg = summarize(rows)
    assert agg["n"] == 3
    assert agg["shift_frac_gt2px"] == pytest.approx(1 / 3)
    groups = group_summary(rows)
    assert groups["[1,2]"]["n"] == 2
    assert groups["[1,2]"]["shift_median_px"] == pytest.approx(4.05, abs=0.01)
    assert groups["[3,4]"]["ncc_gain_median"] == pytest.approx(0.01)
