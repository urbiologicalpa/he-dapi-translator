"""Patch + tiled inference for H&E <-> DAPI virtual staining."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from PIL import Image
from he_dapi_release import MODEL_IDS, PREPROCESSING, WEIGHT_SHA256
from he_dapi_release.provenance import (
    OutputQCError,
    abstention_record,
    add_provenance,
    canonical_input,
    format_for_path,
    sha256_pixels,
    write_abstention,
    write_output,
)

from .model import INPUT_CHANNELS, load_generator

TILE = 512
STRIDE = 256
_MULT = 16  # 4 downsamplings in the UNet


def _as_uint8(image, direction: str) -> np.ndarray:
    """Accept a path, PIL image, or array without changing DAPI channels."""
    if direction not in INPUT_CHANNELS:
        raise ValueError(f"Unknown direction {direction!r}; have {sorted(INPUT_CHANNELS)}")
    if isinstance(image, (str, bytes)) or hasattr(image, "__fspath__"):
        image = Image.open(image)
    if isinstance(image, Image.Image):
        if direction == "dapi2he" and image.mode in {"1", "L", "I", "I;16", "F"}:
            arr = np.array(image)
        else:
            arr = np.array(image.convert("RGB"))
    else:
        arr = np.asarray(image)
    if arr.ndim == 2:
        if direction == "he2dapi":
            arr = np.stack([arr] * 3, axis=-1)
    elif arr.ndim == 3 and arr.shape[2] == 1:
        if direction == "he2dapi":
            arr = np.repeat(arr, 3, axis=2)
        else:
            arr = arr[..., 0]
    elif arr.ndim == 3 and arr.shape[2] >= 3:
        arr = arr[..., :3]
    else:
        raise ValueError(f"Image must be HxW, HxWx1, or HxWx3+, got {arr.shape}")
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    return np.ascontiguousarray(arr)


def _as_rgb_uint8(image) -> np.ndarray:
    """Accept a path, PIL image, or array -> HxWx3 uint8 RGB."""
    return _as_uint8(image, "he2dapi")


def preprocess(image, direction: str = "he2dapi") -> torch.Tensor:
    """Convert an input to the selected direction's normalized NCHW tensor."""
    arr = _as_uint8(image, direction)
    if direction == "he2dapi":
        tensor = torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).float()
        return tensor / 127.5 - 1.0
    dapi = arr if arr.ndim == 2 else arr[..., 2]
    tensor = torch.from_numpy(np.ascontiguousarray(dapi)).unsqueeze(0).unsqueeze(0).float()
    return tensor / 255.0 * 2.0 - 1.0


@torch.no_grad()
def _infer_patch(model, image: np.ndarray, direction: str, device: str) -> np.ndarray:
    h, w = image.shape[:2]
    ph, pw = (-h) % _MULT, (-w) % _MULT
    if ph or pw:
        padding = ((0, ph), (0, pw)) + (((0, 0),) if image.ndim == 3 else ())
        image = np.pad(image, padding, mode="reflect")
    tensor = preprocess(image, direction).to(device)
    out = model(tensor)[0].clamp(0, 1).cpu().numpy()
    if direction == "he2dapi":
        return out[0, :h, :w]
    return out.transpose(1, 2, 0)[:h, :w]


def _positions(total: int, tile: int = TILE, stride: int = STRIDE) -> list[int]:
    if total <= tile:
        return [0]
    pos = list(range(0, total - tile + 1, stride))
    if pos[-1] != total - tile:
        pos.append(total - tile)
    return pos


def _translate_raw(
    image,
    direction: str,
    model,
    weights,
    device: str,
    tile: int,
    stride: int,
):
    source = _as_uint8(image, direction)
    if model is None:
        model = load_generator(direction, weights=weights, device=device)
    identity = getattr(model, "_he_dapi_provenance", None)
    expected = {
        "direction": direction,
        "model_id": MODEL_IDS[direction],
        "model_sha256": WEIGHT_SHA256[direction],
        "preprocessing": PREPROCESSING[direction],
    }
    if not isinstance(identity, dict) or any(
        identity.get(key) != value for key, value in expected.items()
    ):
        actual = (
            {"model_id": identity.get("model_id"), "model_sha256": identity.get("model_sha256")}
            if isinstance(identity, dict)
            else None
        )
        raise OutputQCError(
            abstention_record(
                "OUTPUT_INVALID",
                "verified model provenance and matching direction are required",
                resolved_direction=direction,
                expected_model={
                    "model_id": MODEL_IDS[direction],
                    "model_sha256": WEIGHT_SHA256[direction],
                },
                actual_model=actual,
                preprocessing=PREPROCESSING[direction],
                input_sha256=sha256_pixels(canonical_input(source, direction)),
            )
        )
    H, W = source.shape[:2]

    if max(H, W) <= tile:
        pred = _infer_patch(model, source, direction, device)
    else:
        output_shape = (H, W) if direction == "he2dapi" else (H, W, 3)
        acc = np.zeros(output_shape, np.float32)
        cnt = np.zeros((H, W), np.float32)
        for y in _positions(H, tile, stride):
            for x in _positions(W, tile, stride):
                pred_t = _infer_patch(
                    model, source[y:y + tile, x:x + tile], direction, device
                )
                acc[y:y + tile, x:x + tile] += pred_t
                cnt[y:y + tile, x:x + tile] += 1.0
        if direction == "dapi2he":
            cnt = cnt[..., None]
        pred = acc / np.maximum(cnt, 1e-6)

    return pred * 255, source, identity


def translate_with_provenance(
    image,
    direction: str = "he2dapi",
    model=None,
    weights=None,
    device: str = "cpu",
    tile: int = TILE,
    stride: int = STRIDE,
) -> tuple[np.ndarray, dict]:
    """Return watermarked uint8 pixels and their machine-readable provenance."""
    raw, source, identity = _translate_raw(
        image, direction, model, weights, device, tile, stride
    )
    return add_provenance(source, raw, **identity)


def translate(
    image,
    direction: str = "he2dapi",
    model=None,
    weights=None,
    device: str = "cpu",
    tile: int = TILE,
    stride: int = STRIDE,
) -> np.ndarray:
    """Virtual-stain ``image`` and return watermarked uint8 output pixels.

    Forward returns ``HxW`` DAPI; reverse returns ``HxWx3`` H&E-like pixels.
    Large inputs are processed in tiles with overlap averaging. Injected models
    must carry the verified identity attached by :func:`load_generator`.
    """
    result, _ = translate_with_provenance(
        image, direction, model, weights, device, tile, stride
    )
    return result


def translate_to_file(image, out_path, **kwargs) -> str:
    """Write success PNG/TIFF or only an ``.abstention.json`` sidecar."""
    direction = kwargs.get("direction", "he2dapi")
    try:
        format_for_path(out_path)
        result, provenance = translate_with_provenance(image, **kwargs)
        return write_output(out_path, result, provenance)
    except OutputQCError as exc:
        Path(out_path).unlink(missing_ok=True)
        write_abstention(f"{out_path}.abstention.json", exc.record)
        raise
    except ValueError as exc:
        expected = (
            {"model_id": MODEL_IDS[direction], "model_sha256": WEIGHT_SHA256[direction]}
            if direction in MODEL_IDS
            else None
        )
        record = abstention_record(
            "OUTPUT_SURFACE_UNAVAILABLE" if "output must be" in str(exc) else "OUTPUT_INVALID",
            str(exc),
            resolved_direction=direction,
            expected_model=expected,
            preprocessing=PREPROCESSING.get(direction),
            input_unavailable_reason="input was not converted before output failure",
        )
        Path(out_path).unlink(missing_ok=True)
        write_abstention(f"{out_path}.abstention.json", record)
        raise OutputQCError(record) from exc
