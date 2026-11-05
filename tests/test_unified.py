import pytest
import torch

from src.models.train_paired import (
    PatchGANDiscriminator,
    UNetGenerator,
    _scale_grads,
    frozen,
)
from src.models.unified import UnifiedUNetGenerator, merge_separate_generators


def test_u001_parameter_budget_and_direction_shapes():
    model = UnifiedUNetGenerator(ngf=64)
    assert model.parameter_count() == 6_179_524
    assert model(torch.randn(1, 3, 64, 64), "he2dapi").shape == (1, 1, 64, 64)
    assert model(torch.randn(1, 1, 64, 64), "dapi2he").shape == (1, 3, 64, 64)
    with pytest.raises(ValueError):
        model(torch.randn(1, 3, 64, 64), "auto")


def test_frozen_discriminator_blocks_gradient_contamination():
    torch.manual_seed(0)
    D = PatchGANDiscriminator(in_ch=4)
    x = torch.randn(1, 4, 32, 32, requires_grad=True)
    D(x).mean().backward()
    before = [p.grad.detach().clone() if p.grad is not None else None for p in D.parameters()]
    with frozen(D):
        D(x).mean().backward()
    after = [p.grad for p in D.parameters()]
    assert all(a is None if b is None else torch.equal(a, b) for a, b in zip(before, after))


def test_gradient_accumulation_tail_is_averaged_by_group_size():
    layer = torch.nn.Linear(3, 1, bias=False)
    layer.weight.grad = torch.full_like(layer.weight, 6.0)
    _scale_grads(layer, 3)
    assert torch.allclose(layer.weight.grad, torch.full_like(layer.weight, 2.0))


def test_merge_separate_teachers_preserves_direction_stems():
    torch.manual_seed(1)
    fwd = UNetGenerator(in_ch=3, out_ch=1, ngf=8)
    rev = UNetGenerator(in_ch=1, out_ch=3, ngf=8)
    merged = merge_separate_generators({"G": fwd.state_dict()}, {"G": rev.state_dict()}, ngf=8)
    assert merged.parameter_count() > 0
    assert merged(torch.randn(1, 3, 64, 64), "he2dapi").shape == (1, 1, 64, 64)
    assert merged(torch.randn(1, 1, 64, 64), "dapi2he").shape == (1, 3, 64, 64)
    assert not torch.equal(merged.enc2.bn.he.running_mean, merged.enc2.bn.dapi.running_mean)
