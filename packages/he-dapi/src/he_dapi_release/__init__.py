"""Versioned selected-artifact contract shared by the API and distributions."""
from __future__ import annotations

import hashlib
from pathlib import Path

RELEASE_SCHEMA_VERSION = 1
HF_REPO_ID = "urbiologicalpa/he-dapi-translator"
WEIGHT_FILES = {
    "he2dapi": "he2dapi_unet_epoch200.pt",
    "dapi2he": "dapi2he_unet_stage25b_epoch20.pt",
}
WEIGHT_SHA256 = {
    "he2dapi": "849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a",
    "dapi2he": "8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c",
}
MODEL_IDS = {
    "he2dapi": "he2dapi-unet-legacy512-epoch200",
    "dapi2he": "dapi2he-unet-stage25b-epoch20",
}
PREPROCESSING = {
    "he2dapi": "RGB uint8 / 127.5 - 1",
    "dapi2he": (
        "DAPI mihc[...,2] uint8 / 255 * 2 - 1 "
        "(grayscale preserved; RGB uses blue channel)"
    ),
}


def selected_spec(manifest: dict, direction: str) -> dict:
    """Return a manifest entry only when it names the pinned selected artifact."""
    if manifest.get("schema_version") != RELEASE_SCHEMA_VERSION:
        raise ValueError("unsupported model manifest schema")
    spec = manifest.get("models", {}).get(direction)
    if not spec:
        raise ValueError("not in manifest")
    if direction not in MODEL_IDS:
        raise ValueError(f"unknown direction: {direction}")
    if spec.get("model_id") != MODEL_IDS[direction]:
        raise ValueError("manifest model ID does not match the selected artifact")
    if spec.get("sha256") != WEIGHT_SHA256[direction]:
        raise ValueError("manifest SHA-256 does not match the selected artifact")
    if spec.get("preprocessing") != PREPROCESSING[direction]:
        raise ValueError("manifest preprocessing does not match the selected artifact")
    if not spec.get("checkpoint"):
        raise ValueError("selected artifact checkpoint is missing from manifest")
    return spec


def checkpoint_path(spec: dict, root: str | Path) -> Path:
    """Resolve a manifest checkpoint location without relaxing its identity."""
    path = Path(spec["checkpoint"])
    return path if path.is_absolute() else Path(root) / path


def sha256_file(path: str | Path) -> str:
    """Stream a file's SHA-256 without loading the checkpoint into memory."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()
