"""S3-016/S3-024 synthetic wiring tests; CPU-only, no checkpoints or data files.

The no-head count probe intentionally pins a separate defect documented by the
S3-016 audit; it is not an assertion of desired behavior.
"""
import numpy as np
import pytest
import torch
from scipy import ndimage as ndi
from torch import nn
from torch.nn import functional as F

from src.models.losses import (
    AuxNucleiHead,
    ForegroundMassLoss,
    InstanceNucleiLoss,
    NucleiDiceLoss,
)
from src.models.train_paired import train_one_epoch


torch.set_num_threads(1)
torch.manual_seed(16016)


class _TinyGenerator(nn.Module):
    def __init__(self):
        super().__init__()
        self.level = nn.Parameter(torch.tensor(0.5))

    def forward(self, source):
        return self.level.expand(source.shape[0], 1, *source.shape[-2:])


class _TinyDiscriminator(nn.Module):
    def __init__(self):
        super().__init__()
        self.logit = nn.Parameter(torch.tensor(0.0))

    def forward(self, pair):
        return self.logit.expand(pair.shape[0], 1, 1, 1)


class _RecordingInstanceLoss:
    def __init__(self):
        self.inner = InstanceNucleiLoss()
        self.aux_keys = []
        self.separation_logits = []
        self.separation_losses = []
        self.nonseparation_losses = []
        self.separation_grads = []

    def __call__(self, fg, centre, boundary, aux, separation_logit=None):
        self.aux_keys.append(set(aux))
        self.separation_logits.append(separation_logit)
        nonseparation_aux = {key: value for key, value in aux.items()
                             if key != "separation"}
        nonseparation_loss = self.inner(
            fg, centre, boundary, nonseparation_aux,
            separation_logit=separation_logit,
        )
        self.nonseparation_losses.append(nonseparation_loss.detach())
        if separation_logit is not None and "separation" in aux:
            target = aux["separation"].float()
            separation_loss = (
                F.binary_cross_entropy_with_logits(separation_logit, target)
                + self.inner._dice(torch.sigmoid(separation_logit), target)
            )
            separation_logit.register_hook(
                lambda grad: self.separation_grads.append(grad.detach().clone())
            )
        else:
            separation_loss = nonseparation_loss.new_zeros(())
        self.separation_losses.append(separation_loss.detach())
        return self.inner(
            fg, centre, boundary, aux, separation_logit=separation_logit
        )


class _RecordingCountLoss:
    def __init__(self):
        self.inner = ForegroundMassLoss()
        self.calls = 0

    def __call__(self, fake, fg):
        self.calls += 1
        return self.inner(fake, fg)


def _weights(instance=1.0, count=1.0):
    return {
        "gan": 0.0,
        "l1": 1.0,
        "ssim": 0.0,
        "dists": 0.0,
        "nuclei": 0.0,
        "color": 0.0,
        "grad": 0.0,
        "instance": instance,
        "he_nuclei": 0.0,
        "count": count,
    }


def _batch():
    shape = (1, 1, 16, 16)
    batch = {
        "he": torch.zeros(1, 3, 16, 16),
        "dapi": torch.zeros(shape),
        "fg": torch.zeros(shape),
        "centre": torch.zeros(shape),
        "boundary": torch.zeros(shape),
        "separation": torch.zeros(shape),
    }
    batch["dapi"][..., 4:12, 3:7] = 1.0
    batch["dapi"][..., 4:12, 10:14] = 1.0
    batch["fg"][..., 4:12, 3:7] = 1.0
    batch["fg"][..., 4:12, 10:14] = 1.0
    batch["centre"][..., 8, 5] = 1.0
    batch["centre"][..., 8, 12] = 1.0
    batch["separation"][..., 8, 8] = 1.0
    return batch


def _run_wiring_probe(instance_loss, count_loss, with_head, separation=True):
    generator = _TinyGenerator()
    discriminator = _TinyDiscriminator()
    head = (AuxNucleiHead(in_ch=1, hidden=1, separation=separation)
            if with_head else None)
    optim_g = torch.optim.Adam(generator.parameters(), lr=1e-4)
    optim_d = torch.optim.Adam(discriminator.parameters(), lr=1e-4)
    optim_h = torch.optim.Adam(head.parameters(), lr=1e-4) if head else None
    losses = {"count": count_loss}
    if instance_loss is not None:
        losses["instance"] = instance_loss
    batch = _batch()
    if not separation:
        batch.pop("separation")
    result = train_one_epoch(
        generator,
        discriminator,
        [batch],
        optim_g,
        optim_d,
        torch.device("cpu"),
        losses,
        _weights(instance=1.0 if head else 0.0),
        direction="he2dapi",
        aux_head=head,
        optimH=optim_h,
    )
    return result


def test_wiring_routes_separation_and_preserves_existing_terms():
    instance = _RecordingInstanceLoss()
    count = _RecordingCountLoss()
    result = _run_wiring_probe(instance, count, with_head=True)
    assert count.calls == 1
    assert instance.aux_keys == [{"fg", "centre", "boundary", "separation"}]
    assert instance.separation_logits[0] is not None
    separation_loss = instance.separation_losses[0]
    assert torch.isfinite(separation_loss)
    assert float(separation_loss) > 0.0
    assert len(instance.separation_grads) == 1
    assert torch.isfinite(instance.separation_grads[0]).all()
    assert torch.count_nonzero(instance.separation_grads[0]) > 0
    expected_instance = float(
        instance.nonseparation_losses[0] + separation_loss
    )
    assert result["instance"] == pytest.approx(expected_instance, abs=1e-6)
    expected_count = float(ForegroundMassLoss()(
        torch.full((1, 1, 16, 16), 0.5), _batch()["fg"]
    ))
    assert result["count"] == pytest.approx(expected_count, abs=1e-7)


def test_wiring_without_separation_preserves_three_logit_behavior():
    instance = _RecordingInstanceLoss()
    count = _RecordingCountLoss()
    result = _run_wiring_probe(
        instance, count, with_head=True, separation=False
    )
    assert count.calls == 1
    assert instance.aux_keys == [{"fg", "centre", "boundary"}]
    assert instance.separation_logits == [None]
    assert instance.separation_losses[0].item() == 0.0
    assert result["instance"] == pytest.approx(
        float(instance.nonseparation_losses[0]), abs=1e-7
    )
    expected_count = float(ForegroundMassLoss()(
        torch.full((1, 1, 16, 16), 0.5), _batch()["fg"]
    ))
    assert result["count"] == pytest.approx(expected_count, abs=1e-7)


def test_current_wiring_silently_skips_count_without_instance_head():
    count = _RecordingCountLoss()
    result = _run_wiring_probe(None, count, with_head=False)
    assert count.calls == 0
    assert result["count"] == 0.0


def _topology_predictions():
    # Foreground occupies 35% so the default soft-threshold background mass
    # cannot masquerade as overprediction after one object is removed.
    split = torch.zeros(1, 1, 32, 32)
    split[..., 4:22, 2:12] = 1.0
    split[..., 4:22, 22:32] = 1.0
    merged = torch.zeros_like(split)
    merged[..., 4:22, 6:16] = 1.0
    merged[..., 4:22, 16:26] = 1.0
    assert ndi.label(split[0, 0].numpy())[1] == 2
    assert ndi.label(merged[0, 0].numpy())[1] == 1
    extra = split.clone()
    extra[..., 24:30, 2:12] = 1.0
    missing = split.clone()
    missing[..., 4:22, 2:12] = 0.0
    return split, merged, extra, missing


def test_count_loss_is_mass_sensitive_but_split_merge_invariant():
    split, merged, extra, missing = _topology_predictions()
    target = (split > 0.5).float()
    symmetric = ForegroundMassLoss(mode="symmetric")
    one_sided = ForegroundMassLoss(mode="one_sided")
    base = float(symmetric(split, target))
    assert float(symmetric(merged, target)) == pytest.approx(base, abs=1e-12)
    assert float(symmetric(extra, target)) > base
    assert float(symmetric(missing, target)) > base
    assert float(one_sided(extra, target)) > float(one_sided(split, target))
    assert float(one_sided(missing, target)) == 0.0


def test_one_sided_count_has_no_gradient_for_missing_nucleus():
    split, _, _, missing = _topology_predictions()
    target = (split > 0.5).float()
    missing.requires_grad_(True)
    loss = ForegroundMassLoss(mode="one_sided")(missing, target)
    loss.backward()
    assert float(loss.detach()) == 0.0
    assert torch.count_nonzero(missing.grad) == 0


def _aux_with_centres_and_separation():
    aux = {key: torch.zeros(1, 1, 32, 32) for key in ("fg", "centre", "boundary", "separation")}
    aux["centre"][..., 16, 12] = 1.0
    aux["centre"][..., 16, 20] = 1.0
    aux["separation"][..., 14:19, 16] = 1.0
    return aux


def test_centre_objective_penalizes_merged_single_peak():
    aux = _aux_with_centres_and_separation()
    logits = torch.full((3, 1, 1, 32, 32), -8.0)
    split_centres = logits[1].clone()
    split_centres[..., 16, 12] = 8.0
    split_centres[..., 16, 20] = 8.0
    merged_centre = logits[1].clone()
    merged_centre[..., 16, 12] = 8.0
    objective = InstanceNucleiLoss(
        fg_weight=0.0, centre_weight=1.0, boundary_weight=0.0,
        separation_weight=0.0,
    )
    split_loss = objective(logits[0], split_centres, logits[2], aux)
    merged_loss = objective(logits[0], merged_centre, logits[2], aux)
    assert float(split_loss) < float(merged_loss)


def test_separation_objective_rewards_interface_and_has_correct_gradient():
    aux = _aux_with_centres_and_separation()
    other = torch.full((1, 1, 32, 32), -8.0)
    split = other.clone()
    split[..., 14:19, 16] = 8.0
    merged = other.clone().requires_grad_(True)
    objective = InstanceNucleiLoss(
        fg_weight=0.0, centre_weight=0.0, boundary_weight=0.0,
        separation_weight=1.0,
    )
    split_loss = objective(other, other, other, aux, separation_logit=split)
    merged_loss = objective(other, other, other, aux, separation_logit=merged)
    assert float(split_loss) < float(merged_loss.detach())
    merged_loss.backward()
    assert (merged.grad[..., 14:19, 16] < 0).all()


def test_pixel_dice_and_l1_do_not_reward_splitting_a_binary_merged_target():
    split, merged, _, _ = _topology_predictions()
    target = (merged > 0.5).float()
    dice = NucleiDiceLoss(thresh=0.1, temperature=0.05)
    assert float(dice(merged, target)) < float(dice(split, target))
    assert float(F.l1_loss(merged, target)) < float(F.l1_loss(split, target))
