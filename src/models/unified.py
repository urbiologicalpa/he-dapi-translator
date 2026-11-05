"""U-001: one bidirectional generator with modality-specific stems and heads.

The morphology trunk (enc2-enc4, dec2-dec4) is shared. Input stems and output
heads are modality-specific, and every normalization layer carries separate
H&E/DAPI affine parameters and running statistics. Only one direction executes
at inference.
"""
from __future__ import annotations

from typing import Mapping

import torch
import torch.nn as nn


class _DirectionBN(nn.Module):
    def __init__(self, channels: int):
        super().__init__()
        self.he = nn.BatchNorm2d(channels)
        self.dapi = nn.BatchNorm2d(channels)

    def forward(self, x: torch.Tensor, direction: str) -> torch.Tensor:
        if direction == "he2dapi":
            return self.he(x)
        if direction == "dapi2he":
            return self.dapi(x)
        raise ValueError(f"unknown direction: {direction}")


class _EncoderBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.conv = nn.Conv2d(in_ch, out_ch, 4, 2, 1)
        self.bn = _DirectionBN(out_ch)
        self.act = nn.LeakyReLU(0.2)

    def forward(self, x: torch.Tensor, direction: str) -> torch.Tensor:
        return self.act(self.bn(self.conv(x), direction))


class _DecoderBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.conv = nn.ConvTranspose2d(in_ch, out_ch, 4, 2, 1)
        self.bn = _DirectionBN(out_ch)
        self.act = nn.ReLU()

    def forward(self, x: torch.Tensor, direction: str) -> torch.Tensor:
        return self.act(self.bn(self.conv(x), direction))


class UnifiedUNetGenerator(nn.Module):
    """Shared-trunk Pix2Pix generator for H&E<->DAPI.

    ``direction`` is explicit so preprocessing, normalization and uncertainty
    cannot be silently routed.
    """

    is_unified = True

    def __init__(self, ngf: int = 64):
        super().__init__()
        self.ngf = ngf
        self.enc1_he = nn.Sequential(nn.Conv2d(3, ngf, 4, 2, 1), nn.LeakyReLU(0.2))
        self.enc1_dapi = nn.Sequential(nn.Conv2d(1, ngf, 4, 2, 1), nn.LeakyReLU(0.2))
        self.enc2 = _EncoderBlock(ngf, ngf * 2)
        self.enc3 = _EncoderBlock(ngf * 2, ngf * 4)
        self.enc4 = _EncoderBlock(ngf * 4, ngf * 8)
        self.dec4 = _DecoderBlock(ngf * 8, ngf * 4)
        self.dec3 = _DecoderBlock(ngf * 8, ngf * 2)
        self.dec2 = _DecoderBlock(ngf * 4, ngf)
        self.dec1_dapi = nn.Sequential(nn.ConvTranspose2d(ngf * 2, 1, 4, 2, 1), nn.Tanh())
        self.dec1_he = nn.Sequential(nn.ConvTranspose2d(ngf * 2, 3, 4, 2, 1), nn.Tanh())

    def forward(self, x: torch.Tensor, direction: str) -> torch.Tensor:
        if direction == "he2dapi":
            e1 = self.enc1_he(x)
        elif direction == "dapi2he":
            e1 = self.enc1_dapi(x)
        else:
            raise ValueError(f"unknown direction: {direction}")
        e2 = self.enc2(e1, direction)
        e3 = self.enc3(e2, direction)
        e4 = self.enc4(e3, direction)
        d4 = self.dec4(e4, direction)
        d3 = self.dec3(torch.cat([d4, e3], 1), direction)
        d2 = self.dec2(torch.cat([d3, e2], 1), direction)
        joined = torch.cat([d2, e1], 1)
        head = self.dec1_dapi if direction == "he2dapi" else self.dec1_he
        return (head(joined) + 1) / 2

    def parameter_count(self) -> int:
        return sum(p.numel() for p in self.parameters())


def _state(ckpt: Mapping) -> Mapping[str, torch.Tensor]:
    state = ckpt.get("G", ckpt.get("generator", ckpt))
    if not isinstance(state, Mapping):
        raise TypeError("checkpoint does not contain a state dict")
    if any(str(k).startswith("module.") for k in state):
        state = {str(k).removeprefix("module."): v for k, v in state.items()}
    return state


def _copy_conv(dst: Mapping, src: Mapping, dst_prefix: str, src_prefix: str) -> None:
    for suffix in ("weight", "bias"):
        key = f"{src_prefix}.{suffix}"
        if key not in src:
            raise KeyError(f"missing donor tensor {key}")
        dst[f"{dst_prefix}.{suffix}"] = src[key]


def _copy_conv_avg(dst: Mapping, a: Mapping, b: Mapping,
                   dst_prefix: str, src_a: str, src_b: str) -> None:
    for suffix in ("weight", "bias"):
        key_a, key_b = f"{src_a}.{suffix}", f"{src_b}.{suffix}"
        if key_a not in a or key_b not in b:
            raise KeyError(f"missing donor tensor {key_a} or {key_b}")
        dst[f"{dst_prefix}.{suffix}"] = 0.5 * (a[key_a] + b[key_b])


def _copy_bn(dst: Mapping, src: Mapping, dst_prefix: str, src_prefix: str) -> None:
    for suffix in ("weight", "bias", "running_mean", "running_var", "num_batches_tracked"):
        key = f"{src_prefix}.{suffix}"
        if key not in src:
            raise KeyError(f"missing donor tensor {key}")
        dst[f"{dst_prefix}.{suffix}"] = src[key]


def merge_separate_generators(forward_ckpt: Mapping, reverse_ckpt: Mapping,
                              ngf: int = 64) -> UnifiedUNetGenerator:
    """Merge the two separate teachers into a U-001 initialization.

    Shared convolutions are averaged, while direction-specific normalization
    keeps each teacher's statistics. This is an initialization for an
    integration pilot, not a claim that the two mappings are inverses.
    """
    fwd = _state(forward_ckpt)
    rev = _state(reverse_ckpt)
    model = UnifiedUNetGenerator(ngf=ngf)
    state: dict[str, torch.Tensor] = {}
    _copy_conv(state, fwd, "enc1_he.0", "enc1.0")
    _copy_conv(state, rev, "enc1_dapi.0", "enc1.0")
    for block in ("enc2", "enc3", "enc4", "dec2", "dec3", "dec4"):
        _copy_conv_avg(state, fwd, rev, f"{block}.conv", f"{block}.0", f"{block}.0")
        _copy_bn(state, fwd, f"{block}.bn.he", f"{block}.1")
        _copy_bn(state, rev, f"{block}.bn.dapi", f"{block}.1")
    _copy_conv(state, fwd, "dec1_dapi.0", "dec1.0")
    _copy_conv(state, rev, "dec1_he.0", "dec1.0")
    model.load_state_dict(state)
    return model


def split_teacher_state(ckpt: Mapping) -> Mapping[str, torch.Tensor]:
    """Expose the raw generator state, rejecting wrapped or malformed files."""
    state = _state(ckpt)
    if not any(str(k).startswith("enc1.") for k in state):
        raise ValueError("expected a separate UNetGenerator checkpoint")
    return state
