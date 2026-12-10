"""Persistent synthetic-output watermark and machine-readable provenance."""
from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin, TiffImagePlugin

from . import MODEL_IDS, PREPROCESSING, WEIGHT_SHA256

WATERMARK_LABEL = "SYNTHETIC — RESEARCH USE ONLY"
PROVENANCE_KEY = "he_dapi_provenance"
OUTPUT_KINDS = {
    "he2dapi": "synthetic DAPI visualization",
    "dapi2he": "synthetic H&E-like visualization",
}
QC_SCHEMA_VERSION = "he-dapi-output-qc-v1"
RESEARCH_USE_LIMITATION = (
    "Research use only; not for diagnosis; no model-quality or statistical-OOD verdict."
)
ESCALATION_ROUTE = "review-input-and-identity-then-human-review; statistical-OOD=UNSET"


def _expected_model(direction: str | None) -> dict | None:
    if direction not in MODEL_IDS:
        return None
    return {"model_id": MODEL_IDS[direction], "model_sha256": WEIGHT_SHA256[direction]}


def abstention_record(
    code: str,
    message: str,
    *,
    requested_direction: str | None = None,
    resolved_direction: str | None = None,
    expected_model: dict | None = None,
    actual_model: dict | None = None,
    unavailable_reason: str | None = None,
    preprocessing: str | None = None,
    input_sha256: str | None = None,
    input_unavailable_reason: str | None = None,
) -> dict:
    """Build the required non-pixel audit record for any fail-closed path."""
    direction = resolved_direction or (
        requested_direction if requested_direction in MODEL_IDS else None
    )
    if expected_model is None:
        expected_model = _expected_model(direction)
    if preprocessing is None and direction in PREPROCESSING:
        preprocessing = PREPROCESSING[direction]
    if actual_model is None and unavailable_reason is None:
        unavailable_reason = message
    return {
        "status": "ABSTAINED",
        "reason": code,
        "code": code,
        "message": message,
        "abstain": True,
        "timestamp_utc": _utc_now(),
        "requested_direction": requested_direction,
        "resolved_direction": resolved_direction,
        "expected_model": expected_model,
        "actual_model": actual_model,
        "unavailable_reason": unavailable_reason,
        "preprocessing": preprocessing,
        "qc_schema_version": QC_SCHEMA_VERSION,
        "qc_rule_sha256": None,
        "qc_rule_status": "UNFROZEN_DRAFT_NO_STATISTICAL_THRESHOLDS",
        "input_sha256": input_sha256,
        "input_unavailable_reason": (
            input_unavailable_reason if input_sha256 is None else None
        ),
        "output_sha256": None,
        "output_pixels_returned": False,
        "research_use_limitation": RESEARCH_USE_LIMITATION,
        "escalation_route": ESCALATION_ROUTE,
    }


class OutputQCError(ValueError):
    """Output abstention carrying a JSON-serializable non-pixel audit record."""

    def __init__(self, record: dict):
        super().__init__(record["message"])
        self.record = record

    def to_json(self) -> str:
        return json.dumps(self.record, ensure_ascii=True, sort_keys=True)


def write_abstention(path: str | Path, record: dict) -> str:
    """Atomically quarantine metadata only; never create a placeholder image."""
    if record.get("status") != "ABSTAINED" or record.get("output_pixels_returned") is not False:
        raise ValueError("invalid abstention record")
    destination = Path(path)
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=True, sort_keys=True), encoding="utf-8")
    temporary.replace(destination)
    return str(destination)


def sha256_pixels(image: np.ndarray) -> str:
    """Hash the exact contiguous uint8 pixel bytes, not a container encoding."""
    arr = np.asarray(image)
    if arr.dtype != np.uint8:
        raise ValueError("provenance hashes require uint8 pixels")
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()


def canonical_input(image: np.ndarray, direction: str) -> np.ndarray:
    """Return the direction's uint8 input pixels for cross-surface hashing."""
    if direction not in MODEL_IDS:
        raise ValueError(f"unknown direction: {direction}")
    arr = np.asarray(image)
    if arr.dtype != np.uint8:
        raise ValueError("provenance input must be uint8")
    if arr.ndim == 2:
        if direction == "he2dapi":
            arr = np.stack([arr] * 3, axis=-1)
    elif arr.ndim == 3 and arr.shape[2] == 1:
        arr = np.repeat(arr, 3, axis=2) if direction == "he2dapi" else arr[..., 0]
    elif arr.ndim == 3 and arr.shape[2] >= 3:
        arr = arr[..., :3] if direction == "he2dapi" else arr[..., 2]
    else:
        raise ValueError(f"unsupported input shape: {arr.shape}")
    return np.ascontiguousarray(arr)


def _font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow 10.0 compatibility
        return ImageFont.load_default()


def _watermark_layout(draw: ImageDraw.ImageDraw, width: int, height: int):
    candidates = (
        [WATERMARK_LABEL],
        ["SYNTHETIC —", "RESEARCH USE ONLY"],
        ["SYNTHETIC —", "RESEARCH", "USE ONLY"],
    )
    for lines in candidates:
        for size in range(min(16, max(4, height // (len(lines) + 2))), 0, -1):
            font = _font(size)
            boxes = [draw.textbbox((0, 0), line, font=font) for line in lines]
            widths = [box[2] - box[0] for box in boxes]
            heights = [box[3] - box[1] for box in boxes]
            band_height = sum(heights) + 4 + 2 * (len(lines) - 1)
            if max(widths) <= width - 4 and band_height <= height:
                return lines, font, boxes, band_height
    raise ValueError("image is too small for a persistent synthetic watermark")


def watermark_output(image: np.ndarray) -> np.ndarray:
    """Overlay a visible persistent label without changing shape or dtype."""
    arr = np.asarray(image)
    if arr.dtype != np.uint8:
        raise ValueError("watermark output must be uint8")
    if arr.ndim == 3 and arr.shape[2] == 1:
        arr = arr[..., 0]
    if arr.ndim not in (2, 3) or (arr.ndim == 3 and arr.shape[2] != 3):
        raise ValueError(f"unsupported output shape: {arr.shape}")
    height, width = arr.shape[:2]
    rendered = Image.fromarray(np.ascontiguousarray(arr))
    draw = ImageDraw.Draw(rendered)
    lines, font, boxes, band_height = _watermark_layout(draw, width, height)
    background = 0 if rendered.mode == "L" else (0, 0, 0)
    foreground = 255 if rendered.mode == "L" else (255, 255, 255)
    draw.rectangle((0, height - band_height, width, height), fill=background)
    y = height - band_height + 2
    for line, box in zip(lines, boxes):
        text_width = box[2] - box[0]
        draw.text(((width - text_width) / 2, y), line, font=font, fill=foreground)
        y += box[3] - box[1] + 2
    return np.ascontiguousarray(np.array(rendered))


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _output_error(
    code: str,
    message: str,
    input_image: np.ndarray,
    direction: str | None,
    model_id: str | None,
    model_sha256: str | None,
    preprocessing: str | None,
    requested_direction: str | None,
):
    try:
        input_sha256 = sha256_pixels(canonical_input(input_image, direction))
        input_unavailable = None
    except Exception as exc:
        input_sha256 = None
        input_unavailable = str(exc)
    expected = _expected_model(direction)
    actual = (
        {"model_id": model_id, "model_sha256": model_sha256}
        if model_id is not None or model_sha256 is not None
        else None
    )
    record = abstention_record(
        code,
        message,
        requested_direction=requested_direction or direction,
        resolved_direction=direction,
        expected_model=expected,
        actual_model=actual,
        unavailable_reason=None if actual == expected else message,
        preprocessing=preprocessing,
        input_sha256=input_sha256,
        input_unavailable_reason=input_unavailable,
    )
    raise OutputQCError(record)


def canonical_output(
    output_image: np.ndarray,
    input_image: np.ndarray,
    *,
    direction: str,
    model_id: str,
    model_sha256: str,
    preprocessing: str,
    requested_direction: str | None = None,
) -> np.ndarray:
    """Validate canonical pre-watermark pixels, then apply legacy uint8 casting."""
    arr = np.asarray(output_image)
    context = (input_image, direction, model_id, model_sha256, preprocessing, requested_direction)
    valid_shape = (
        direction == "he2dapi" and (arr.ndim == 2 or (arr.ndim == 3 and arr.shape[2] == 1))
    ) or (direction == "dapi2he" and arr.ndim == 3 and arr.shape[2] == 3)
    if not valid_shape or arr.size == 0:
        _output_error("OUTPUT_INVALID", f"invalid generated output shape: {arr.shape}", *context)
    if not (np.issubdtype(arr.dtype, np.integer) or np.issubdtype(arr.dtype, np.floating)):
        _output_error("OUTPUT_INVALID", f"invalid generated output dtype: {arr.dtype}", *context)
    if not bool(np.isfinite(arr).all()):
        _output_error("OUTPUT_INVALID", "generated output contains non-finite pixels", *context)
    if float(arr.min()) < 0.0 or float(arr.max()) > 255.0:
        _output_error("OUTPUT_INVALID", "generated output is outside [0,255]", *context)
    if np.ptp(arr) == 0:
        _output_error(
            "OUTPUT_QC_FAIL",
            f"generated output is exact-uniform/all-black/all-white (value={arr.flat[0]})",
            *context,
        )
    if arr.ndim == 3 and arr.shape[2] == 1:
        arr = arr[..., 0]
    canonical = np.ascontiguousarray(arr.astype(np.uint8))
    if np.ptp(canonical) == 0:
        _output_error(
            "OUTPUT_QC_FAIL",
            "generated output is exact-uniform after canonical uint8 conversion",
            *context,
        )
    return canonical


def add_provenance(
    input_image: np.ndarray,
    output_image: np.ndarray,
    *,
    direction: str,
    model_id: str,
    model_sha256: str,
    preprocessing: str,
    generated_utc: str | None = None,
    requested_direction: str | None = None,
) -> tuple[np.ndarray, dict]:
    """Validate raw output, then watermark and return success provenance."""
    if direction not in MODEL_IDS:
        _output_error(
            "OUTPUT_INVALID",
            f"unknown direction: {direction}",
            input_image,
            direction,
            model_id,
            model_sha256,
            preprocessing,
            requested_direction,
        )
    source = canonical_input(input_image, direction)
    if model_id != MODEL_IDS[direction] or model_sha256 != WEIGHT_SHA256[direction]:
        _output_error(
            "OUTPUT_INVALID",
            "output model identity does not match the selected artifact",
            input_image,
            direction,
            model_id,
            model_sha256,
            preprocessing,
            requested_direction,
        )
    if preprocessing != PREPROCESSING[direction]:
        _output_error(
            "OUTPUT_INVALID",
            "output preprocessing does not match the selected artifact",
            input_image,
            direction,
            model_id,
            model_sha256,
            preprocessing,
            requested_direction,
        )
    canonical = canonical_output(
        output_image,
        source,
        direction=direction,
        model_id=model_id,
        model_sha256=model_sha256,
        preprocessing=preprocessing,
        requested_direction=requested_direction,
    )
    marked = watermark_output(canonical)
    metadata = {
        "schema_version": 1,
        "label": WATERMARK_LABEL,
        "output_kind": OUTPUT_KINDS[direction],
        "model_id": model_id,
        "model_sha256": model_sha256,
        "direction": direction,
        "preprocessing": preprocessing,
        "generated_utc": generated_utc or _utc_now(),
        "input_sha256": sha256_pixels(source),
        "output_sha256": sha256_pixels(marked),
        "hash_scope": "SHA-256 of contiguous uint8 pixels; output includes watermark",
        "input_shape": list(source.shape),
        "output_shape": list(marked.shape),
    }
    datetime.fromisoformat(metadata["generated_utc"].replace("Z", "+00:00"))
    return marked, metadata


def _validated_json(image: np.ndarray, provenance: dict) -> str:
    required = {
        "label",
        "output_kind",
        "model_id",
        "model_sha256",
        "direction",
        "preprocessing",
        "generated_utc",
        "input_sha256",
        "output_sha256",
    }
    if not required.issubset(provenance):
        raise ValueError("incomplete output provenance")
    direction = provenance["direction"]
    if direction not in MODEL_IDS:
        raise ValueError("unknown output direction")
    if provenance["model_id"] != MODEL_IDS[direction]:
        raise ValueError("output model ID mismatch")
    if provenance["model_sha256"] != WEIGHT_SHA256[direction]:
        raise ValueError("output model SHA-256 mismatch")
    if provenance["preprocessing"] != PREPROCESSING[direction]:
        raise ValueError("output preprocessing mismatch")
    if provenance["label"] != WATERMARK_LABEL:
        raise ValueError("output synthetic label mismatch")
    if provenance["output_kind"] != OUTPUT_KINDS[direction]:
        raise ValueError("output kind mismatch")
    if provenance["output_sha256"] != sha256_pixels(image):
        raise ValueError("output pixels do not match provenance SHA-256")
    datetime.fromisoformat(provenance["generated_utc"].replace("Z", "+00:00"))
    # TIFF ImageDescription is ASCII-safe; JSON escapes preserve Unicode on read.
    return json.dumps(provenance, ensure_ascii=True, sort_keys=True)


def encode_output(image: np.ndarray, provenance: dict, image_format: str) -> bytes:
    """Encode PNG or TIFF with visible pixels and embedded provenance JSON."""
    try:
        payload = _validated_json(image, provenance)
        arr = np.asarray(image)
        if arr.ndim == 3 and arr.shape[2] == 1:
            arr = arr[..., 0]
        rendered = Image.fromarray(arr)
        buffer = io.BytesIO()
        image_format = image_format.upper()
        if image_format == "PNG":
            info = PngImagePlugin.PngInfo()
            info.add_text(PROVENANCE_KEY, payload)
            info.add_text("Description", WATERMARK_LABEL)
            rendered.save(buffer, format="PNG", pnginfo=info)
        elif image_format == "TIFF":
            info = TiffImagePlugin.ImageFileDirectory_v2()
            info[270] = payload  # ImageDescription
            info[305] = "he-dapi persistent synthetic provenance"
            rendered.save(buffer, format="TIFF", tiffinfo=info)
        else:
            raise ValueError("only PNG and TIFF support embedded provenance")
        return buffer.getvalue()
    except Exception as exc:
        direction = provenance.get("direction")
        record = abstention_record(
            "OUTPUT_INVALID",
            f"output encoding/provenance failed: {exc}",
            resolved_direction=direction,
            expected_model=_expected_model(direction),
            actual_model={
                "model_id": provenance.get("model_id"),
                "model_sha256": provenance.get("model_sha256"),
            },
            preprocessing=provenance.get("preprocessing"),
            input_sha256=provenance.get("input_sha256"),
            input_unavailable_reason="canonical input hash unavailable",
        )
        raise OutputQCError(record) from exc


def format_for_path(path: str | Path) -> str:
    suffix = Path(path).suffix.lower()
    if suffix == ".png":
        return "PNG"
    if suffix in {".tif", ".tiff"}:
        return "TIFF"
    raise ValueError("output must be .png, .tif, or .tiff for persistent provenance")


def write_output(path: str | Path, image: np.ndarray, provenance: dict) -> str:
    """Write a provenance-bearing PNG/TIFF; never silently emit a raw image."""
    image_format = format_for_path(path)
    Path(path).write_bytes(encode_output(image, provenance, image_format))
    return str(path)
