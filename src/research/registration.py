"""Measure H&E/DAPI registration without training or a GPU.

The audit answers a narrow question: are paired patches spatially aligned well
enough for pixel-supervised translation?  It estimates a translation with
phase correlation on high-passed images, then reports the normalized
cross-correlation (NCC) before and after applying that translation.  A large
shift with a large NCC gain is evidence of misregistration; a large shift with
no gain is evidence that the estimator locked onto unrelated structure.

This is a screening tool, not a deformable registration method.  It does not
correct rotation, scale, or tissue deformation.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import h5py
import numpy as np
from scipy import ndimage as ndi
from skimage.color import rgb2hed
from skimage.registration import phase_cross_correlation


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _high_pass(image: np.ndarray, sigma: float) -> np.ndarray:
    image = np.asarray(image, dtype=np.float32)
    return image - ndi.gaussian_filter(image, sigma)


def normalize_for_correlation(image: np.ndarray, sigma: float = 8.0) -> np.ndarray:
    """High-pass and z-score an image so phase correlation is scale-free."""
    image = _high_pass(image, sigma)
    std = float(image.std())
    if not np.isfinite(std) or std < 1e-6:
        return np.zeros_like(image, dtype=np.float32)
    return (image - float(image.mean())) / std


def _ncc(reference: np.ndarray, moving: np.ndarray) -> float:
    a = np.asarray(reference, dtype=np.float64)
    b = np.asarray(moving, dtype=np.float64)
    a = a - a.mean()
    b = b - b.mean()
    denom = float(np.sqrt((a * a).sum()) * np.sqrt((b * b).sum()))
    if not np.isfinite(denom) or denom < 1e-12:
        return 0.0
    return float((a * b).sum() / denom)


def estimate_translation(
    reference: np.ndarray,
    moving: np.ndarray,
    *,
    scale: float = 0.5,
    sigma: float = 8.0,
    upsample_factor: int = 10,
) -> np.ndarray:
    """Return the (dy, dx) shift to apply to ``moving`` to align it to ``reference``.

    ``scale`` downsamples both images before estimation for speed and returns
    the shift in original-image pixels.  A constant image returns ``[0, 0]``.
    """
    if scale <= 0:
        raise ValueError("scale must be positive")
    reference = np.asarray(reference, dtype=np.float32)
    moving = np.asarray(moving, dtype=np.float32)
    if reference.shape != moving.shape:
        raise ValueError(
            f"reference and moving shapes differ: {reference.shape} vs {moving.shape}"
        )
    if reference.size == 0:
        raise ValueError("empty images are not supported")
    if scale != 1.0:
        reference = ndi.zoom(reference, scale, order=1)
        moving = ndi.zoom(moving, scale, order=1)
    a = normalize_for_correlation(reference, sigma)
    b = normalize_for_correlation(moving, sigma)
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        return np.zeros(2, dtype=np.float64)
    if float(a.std()) < 1e-6 or float(b.std()) < 1e-6:
        return np.zeros(2, dtype=np.float64)
    shift, _, _ = phase_cross_correlation(
        a, b, upsample_factor=upsample_factor, normalization=None
    )
    return np.asarray(shift, dtype=np.float64) / float(scale)


def registration_row(
    he: np.ndarray,
    dapi: np.ndarray,
    *,
    scale: float = 0.5,
    sigma: float = 8.0,
    upsample_factor: int = 10,
) -> dict:
    """Measure translation between an RGB H&E patch and a grayscale DAPI patch."""
    he = np.asarray(he)
    dapi = np.asarray(dapi)
    if he.ndim != 3 or he.shape[-1] != 3:
        raise ValueError(f"H&E must be HxWx3, got {he.shape}")
    if dapi.ndim != 2:
        raise ValueError(f"DAPI must be HxW, got {dapi.shape}")
    if he.shape[:2] != dapi.shape:
        raise ValueError(f"H&E/DAPI shapes differ: {he.shape[:2]} vs {dapi.shape}")
    hematoxylin = rgb2hed(he.astype(np.float32) / 255.0)[..., 0]
    dapi_float = dapi.astype(np.float32) / 255.0
    shift = estimate_translation(
        hematoxylin,
        dapi_float,
        scale=scale,
        sigma=sigma,
        upsample_factor=upsample_factor,
    )
    if scale != 1.0:
        h = ndi.zoom(hematoxylin, scale, order=1)
        d = ndi.zoom(dapi_float, scale, order=1)
    else:
        h, d = hematoxylin, dapi_float
    a = normalize_for_correlation(h, sigma)
    b = normalize_for_correlation(d, sigma)
    scaled_shift = shift * scale
    aligned = ndi.shift(b, scaled_shift, order=1, mode="nearest")
    return {
        "shift_dy_dx": [float(shift[0]), float(shift[1])],
        "shift_magnitude_px": float(np.linalg.norm(shift)),
        "ncc_zero": _ncc(a, b),
        "ncc_shifted": _ncc(a, aligned),
    }


def _source_files(provenance_root: Path, split: str) -> list[Path]:
    input_dir = provenance_root / split / "input"
    files = sorted(input_dir.glob("*.tif"))
    if not files:
        raise FileNotFoundError(f"no input TIFFs under {input_dir}")
    return files


def _group_id(name: str) -> str:
    match = re.match(r"(\[[^\]]+\])", name)
    if match:
        return match.group(1)
    if "_patch_" in name:
        return name.split("_patch_", 1)[0]
    return name


def iter_h5_rows(
    h5_path: str | Path,
    *,
    split: str,
    provenance_root: str | Path = "data/raw/hemit/extracted",
    num: int | None = None,
    stride: int = 1,
    dapi_channel: int = 2,
    scale: float = 0.5,
) -> list[dict]:
    """Audit selected rows of a paired H5 and attach source filenames/groups."""
    h5_path = Path(h5_path)
    if stride < 1:
        raise ValueError("stride must be >= 1")
    files = _source_files(Path(provenance_root), split)
    rows: list[dict] = []
    with h5py.File(h5_path, "r") as handle:
        if "he" not in handle:
            raise ValueError(f"{h5_path} has no 'he' dataset")
        if "mihc" in handle:
            n = int(handle["mihc"].shape[0])
        elif "dapi" in handle:
            n = int(handle["dapi"].shape[0])
        else:
            raise ValueError(f"{h5_path} has neither 'mihc' nor 'dapi'")
        requested = n if num is None else min(int(num), n)
        if len(files) < requested:
            raise ValueError(
                f"provenance has {len(files)} files for {split}, expected {requested}"
            )
        for index in range(0, requested, stride):
            he = handle["he"][index]
            if "mihc" in handle:
                dapi = handle["mihc"][index, ..., dapi_channel]
            else:
                dapi = handle["dapi"][index]
                if dapi.ndim == 3:
                    dapi = dapi[..., dapi_channel]
            row = registration_row(he, dapi, scale=scale)
            row["index"] = index
            row["source_file"] = files[index].name
            row["group_id"] = _group_id(files[index].name)
            rows.append(row)
    return rows


def summarize(rows: list[dict]) -> dict:
    """Aggregate per-patch registration rows."""
    if not rows:
        raise ValueError("no rows to summarize")
    magnitudes = np.asarray([row["shift_magnitude_px"] for row in rows], dtype=float)
    return {
        "n": len(rows),
        "shift_median_px": float(np.median(magnitudes)),
        "shift_p90_px": float(np.percentile(magnitudes, 90)),
        "shift_frac_gt2px": float((magnitudes > 2.0).mean()),
        "shift_frac_gt5px": float((magnitudes > 5.0).mean()),
        "ncc_zero_median": float(np.median([row["ncc_zero"] for row in rows])),
        "ncc_shifted_median": float(
            np.median([row["ncc_shifted"] for row in rows])
        ),
        "ncc_gain_median": float(
            np.median([row["ncc_shifted"] - row["ncc_zero"] for row in rows])
        ),
        "ncc_gain_frac_gt_0.02": float(
            np.mean([row["ncc_shifted"] - row["ncc_zero"] > 0.02 for row in rows])
        ),
    }


def group_summary(rows: list[dict]) -> dict:
    """Per-source-group registration summary."""
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row["group_id"], []).append(row)
    out = {}
    for group, members in sorted(groups.items()):
        shifts = np.asarray(
            [member["shift_dy_dx"] for member in members], dtype=float
        )
        out[group] = {
            "n": len(members),
            "shift_median_px": float(
                np.median(np.linalg.norm(shifts, axis=1))
            ),
            "mean_direction_px": [float(v) for v in shifts.mean(axis=0)],
            "std_direction_px": [float(v) for v in shifts.std(axis=0)],
            "ncc_zero_median": float(
                np.median([member["ncc_zero"] for member in members])
            ),
            "ncc_shifted_median": float(
                np.median([member["ncc_shifted"] for member in members])
            ),
            "ncc_gain_median": float(
                np.median([
                    member["ncc_shifted"] - member["ncc_zero"]
                    for member in members
                ])
            ),
        }
    return out


def h5_sha256(path: str | Path) -> str:
    return _sha256(Path(path))
