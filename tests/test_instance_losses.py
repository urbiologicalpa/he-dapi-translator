"""Tests for the training-only instance-aware Arm B path."""
import numpy as np
import torch

from src.models.datasets import nuclei_aux_targets
from src.models.losses import AuxNucleiHead, InstanceNucleiLoss


def _two_nuclei(size: int = 64) -> np.ndarray:
    dapi = np.zeros((size, size), dtype=np.uint8)
    yy, xx = np.ogrid[:size, :size]
    for cy, cx in [(20, 20), (44, 40)]:
        dapi[(yy - cy) ** 2 + (xx - cx) ** 2 <= 25] = 200
    return dapi


def test_aux_targets_shapes_and_content():
    fg, centre, boundary = nuclei_aux_targets(
        _two_nuclei(), centre_sigma=2.0, peak_min_distance=3)
    for arr in (fg, centre, boundary):
        assert arr.shape == (64, 64)
        assert arr.dtype == np.float32
        assert arr.min() >= 0.0 and arr.max() <= 1.0
    assert fg.sum() > 0
    assert boundary.sum() > 0
    assert centre.max() > 0.5
    from scipy import ndimage as ndi
    _, n_centres = ndi.label(centre > 0.5)
    assert n_centres == 2


def test_aux_targets_empty_dapi_is_safe():
    fg, centre, boundary = nuclei_aux_targets(np.zeros((32, 32), dtype=np.uint8))
    assert fg.sum() == 0
    assert centre.sum() == 0
    assert boundary.sum() == 0


def test_instance_loss_is_finite_and_differentiable():
    head = AuxNucleiHead(in_ch=1, hidden=8)
    fake = torch.rand(2, 1, 32, 32, requires_grad=True)
    fg_logit, centre_logit, boundary_logit = head(fake)
    aux = {key: torch.zeros(2, 1, 32, 32) for key in ("fg", "centre", "boundary")}
    aux["fg"][:, :, 8:24, 8:24] = 1.0
    aux["centre"][:, :, 16, 16] = 1.0
    aux["boundary"][:, :, 8:24, 8:24] = 1.0
    loss = InstanceNucleiLoss()(fg_logit, centre_logit, boundary_logit, aux)
    assert torch.isfinite(loss)
    assert loss.item() >= 0.0
    loss.backward()
    assert fake.grad is not None
    assert torch.isfinite(fake.grad).all()


def test_foreground_mass_loss_penalizes_overprediction():
    from src.models.losses import ForegroundMassLoss

    loss = ForegroundMassLoss()
    fg = torch.ones((1, 1, 16, 16))
    on_target = torch.full((1, 1, 16, 16), 0.9, requires_grad=True)
    empty = torch.full((1, 1, 16, 16), 0.0, requires_grad=True)
    assert float(loss(on_target, fg)) < 0.1
    assert float(loss(empty, fg)) > 0.5
    assert torch.isfinite(loss(empty, fg))

def _touching_nuclei(size: int = 64) -> np.ndarray:
    dapi = np.zeros((size, size), dtype=np.uint8)
    yy, xx = np.ogrid[:size, :size]
    for cy, cx in [(32, 24), (32, 40)]:
        dapi[(yy - cy) ** 2 + (xx - cx) ** 2 <= 100] = 200
    return dapi


def test_aux_targets_internal_separation_only():
    fg, centre, boundary, separation = nuclei_aux_targets(
        _touching_nuclei(), centre_sigma=2.0, peak_min_distance=3,
        return_separation=True)
    assert separation.shape == (64, 64)
    assert separation.dtype == np.float32
    assert separation.sum() > 0
    assert boundary.sum() > 0
    assert separation.sum() < boundary.sum()
    from scipy import ndimage as ndi
    _, n_centres = ndi.label(centre > 0.5)
    assert n_centres >= 2


def test_separation_loss_is_finite_and_differentiable():
    head = AuxNucleiHead(in_ch=1, hidden=8, separation=True)
    fake = torch.rand(2, 1, 32, 32, requires_grad=True)
    fg_logit, centre_logit, boundary_logit, separation_logit = head(fake)
    aux = {key: torch.zeros(2, 1, 32, 32) for key in
           ("fg", "centre", "boundary", "separation")}
    aux["fg"][:, :, 8:24, 8:24] = 1.0
    aux["centre"][:, :, 16, 16] = 1.0
    aux["boundary"][:, :, 8:24, 8:24] = 1.0
    aux["separation"][:, :, 8:24, 16] = 1.0
    loss = InstanceNucleiLoss()(
        fg_logit, centre_logit, boundary_logit, aux,
        separation_logit=separation_logit)
    assert torch.isfinite(loss)
    assert loss.item() >= 0.0
    loss.backward()
    assert fake.grad is not None
    assert torch.isfinite(fake.grad).all()


def test_foreground_mass_loss_one_sided_ignores_underprediction():
    from src.models.losses import ForegroundMassLoss

    fg = torch.full((1, 1, 16, 16), 0.5)
    under = torch.zeros((1, 1, 16, 16), requires_grad=True)
    over = torch.full((1, 1, 16, 16), 0.9, requires_grad=True)
    symmetric = ForegroundMassLoss()
    one_sided = ForegroundMassLoss(mode="one_sided")
    assert float(symmetric(under, fg)) > 0.5
    assert float(one_sided(under, fg)) == 0.0
    assert float(one_sided(over, fg)) > 0.0
    assert torch.isfinite(one_sided(over, fg))
    one_sided(over, fg).backward()
    assert over.grad is not None
    assert torch.isfinite(over.grad).all()


def test_foreground_mass_loss_symmetric_mode_is_default():
    from src.models.losses import ForegroundMassLoss

    fg = torch.ones((1, 1, 16, 16))
    fake = torch.rand((1, 1, 16, 16)) * 2.0 - 1.0
    assert float(ForegroundMassLoss()(fake, fg)) == float(
        ForegroundMassLoss(mode="symmetric")(fake, fg)
    )
    try:
        ForegroundMassLoss(mode="bogus")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown mode should raise")
