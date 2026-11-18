import numpy as np
from scipy import ndimage as ndi

from scripts.data.register_hemit_h5 import (
    _group_id,
    _select_shift,
    _shift_mixture,
)


def test_group_id_uses_filename_prefix():
    assert _group_id("[15769,56500]_patch_3_4.tif") == "[15769,56500]"


def test_shift_mixture_aligns_synthetic_channels():
    rng = np.random.default_rng(0)
    source = rng.integers(0, 256, (64, 64, 3), dtype=np.uint8)
    shifted = np.stack([
        ndi.shift(source[..., channel].astype(np.float32), (3.0, -2.0),
                  order=1, mode="constant", cval=0).clip(0, 255).astype(np.uint8)
        for channel in range(3)
    ], axis=-1)
    recovered = _shift_mixture(shifted, np.array([-3.0, 2.0]))
    core = (slice(5, -5), slice(5, -5))
    assert np.mean(np.abs(recovered[core].astype(float) - source[core])) < 20


def test_select_shift_prefers_patch_when_gain_and_cap_pass():
    group = np.array([8.0, 0.0])
    patch = np.array([1.0, -1.0])
    chosen, by = _select_shift(
        group, patch, 0.30, 0.60, min_patch_gain=0.02, max_patch_shift=64.0
    )
    assert by == "patch"
    assert np.allclose(chosen, patch)


def test_select_shift_falls_back_when_gain_too_small():
    group = np.array([8.0, 0.0])
    patch = np.array([1.0, -1.0])
    chosen, by = _select_shift(
        group, patch, 0.50, 0.51, min_patch_gain=0.02, max_patch_shift=64.0
    )
    assert by == "group"
    assert np.allclose(chosen, group)


def test_select_shift_falls_back_when_patch_shift_exceeds_cap():
    group = np.array([8.0, 0.0])
    patch = np.array([100.0, 0.0])
    chosen, by = _select_shift(
        group, patch, 0.20, 0.80, min_patch_gain=0.02, max_patch_shift=64.0
    )
    assert by == "group"
    assert np.allclose(chosen, group)
