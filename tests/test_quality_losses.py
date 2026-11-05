"""Colour/contrast and gradient losses used by the H&E quality pass."""
import numpy as np
import pytest
import torch
from skimage.metrics import structural_similarity

from src.models.losses import ColorStatsLoss, GradientLoss, SSIMLoss


def test_color_stats_zero_for_identical():
    x = torch.rand(1, 3, 16, 16)
    assert ColorStatsLoss()(x, x).item() < 1e-6


def test_gradient_zero_for_identical():
    x = torch.rand(1, 3, 16, 16)
    assert GradientLoss()(x, x).item() < 1e-6


def test_quality_losses_positive_for_flat_vs_textured():
    flat = torch.zeros(1, 3, 16, 16)
    textured = torch.rand(1, 3, 16, 16)
    assert ColorStatsLoss()(flat, textured).item() > 0
    assert GradientLoss()(flat, textured).item() > 0


def test_ssim_matches_skimage_gaussian_definition():
    generator = torch.Generator().manual_seed(3)
    pred = torch.rand(1, 1, 64, 64, generator=generator)
    target = torch.rand(1, 1, 64, 64, generator=generator)
    loss = SSIMLoss()(pred, target).item()
    expected = structural_similarity(
        target[0, 0].numpy(), pred[0, 0].numpy(), data_range=1.0,
        gaussian_weights=True, sigma=1.5, use_sample_covariance=False,
        win_size=11,
    )
    assert loss == pytest.approx(1.0 - expected, abs=1e-5)


def test_ssim_identical_is_zero_and_different_is_positive():
    x = torch.rand(2, 3, 32, 32)
    assert SSIMLoss()(x, x).item() == pytest.approx(0.0, abs=1e-7)
    assert SSIMLoss()(x, torch.zeros_like(x)).item() > 0


def test_ssim_fails_closed_on_bad_input():
    with pytest.raises(ValueError, match="shape mismatch"):
        SSIMLoss()(torch.zeros(1, 1, 32, 32), torch.zeros(1, 1, 16, 16))
    with pytest.raises(ValueError, match="smaller than window"):
        SSIMLoss()(torch.zeros(1, 1, 5, 5), torch.zeros(1, 1, 5, 5))
    with pytest.raises(ValueError, match="non-finite"):
        SSIMLoss()(torch.full((1, 1, 16, 16), float("nan")),
                   torch.zeros(1, 1, 16, 16))
