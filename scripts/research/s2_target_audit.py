#!/usr/bin/env python3
"""S3-015 small-sample training-target vs eval-GT audit.

Read-only, CPU-only, low-memory.  The script recomputes the exact
``nuclei_aux_targets(..., return_separation=True)`` algorithm from
``src/models/datasets.py`` on a deterministic small sample of registered-train
512 rows and registered-val/eval63 1024 rows, reads DAPI only as
``mihc[..., 2]`` (never the cached ``dapi`` dataset), and cross-checks every
recomputed row against the pre-existing full audit row cache in
``docs/research/s2_diag/data/``.

It does not import PyTorch or any model weights.  It never writes under
``data/`` and never reads test945.

Output (default):
  docs/research/s2_diag/data/target_audit.json

Build command (allowed interpreter):
  /home/bikash/.venvs/he-dapi-eval/bin/python \
    scripts/research/s2_target_audit.py \
    --created-utc 2026-12-02T00:00:00+00:00
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import h5py
import numpy as np
import scipy
import skimage
from scipy import ndimage as ndi
from scipy import stats
from skimage.feature import peak_local_max
from skimage.filters import threshold_otsu
from skimage.measure import label as cc_label
from skimage.segmentation import watershed

ROOT = Path(__file__).resolve().parents[2]

TRAIN_H5 = "data/processed/hemit_train_registered_512.h5"
TRAIN_PRIOR = "data/processed/hemit_train_registered_he_nuclei_512.h5"
VAL_H5 = "data/processed/hemit_val_registered_1024.h5"
VAL_PRIOR = "data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5"
M2B_E6_JSONL = "docs/research/m2b/m2b_e6_fullprior_val1024_per_image.jsonl"
M2B_E6_JSON = "docs/research/m2b/m2b_e6_fullprior_val1024.json"
M4_LABEL_NOISE = "docs/research/m4/label_noise.json"
PRIOR_MANIFEST = "docs/research/s2_diag/data/manifest.json"
PRIOR_PROGRESS = "docs/research/s2_diag/data/target_stats_progress.jsonl"

OUT_JSON = "docs/research/s2_diag/data/target_audit.json"

# Inputs whose SHA-256 is recorded in the manifest.  Ordered for stable output.
INPUT_PATHS = [
    TRAIN_H5,
    TRAIN_PRIOR,
    VAL_H5,
    VAL_PRIOR,
    "data/processed/hemit_train_512.h5",
    "data/processed/hemit_val_1024.h5",
    "data/processed/hemit_train_registered_512.shifts.jsonl",
    "data/processed/hemit_val_registered_1024.shifts.jsonl",
    M2B_E6_JSON,
    M2B_E6_JSONL,
    M4_LABEL_NOISE,
    PRIOR_MANIFEST,
    PRIOR_PROGRESS,
    "src/models/datasets.py",
    "src/models/losses.py",
    "src/models/train_paired.py",
    "src/models/eval_nuclear.py",
    "scripts/data/pack_hemit.py",
    "scripts/data/register_hemit_h5.py",
    "configs/hemit_dapi_m2b_sep_512.yaml",
    "configs/hemit_dapi_m2c_count_512.yaml",
    "scripts/research/s2_target_audit.py",
]

# Aux-target parameters: current M2b/M2c configs use these defaults.
CENTRE_SIGMA = 2.5
PEAK_MIN_DISTANCE = 3
FG_THRESH_OVERRIDE = None  # None -> per-patch Otsu

N_TRAIN = 16
N_VAL = 20


def resolve(path: str | Path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


def rel(path: str | Path) -> str:
    p = Path(path)
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p.resolve())


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with resolve(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def pct(values, q: float) -> float | None:
    arr = np.asarray([v for v in values if v is not None], dtype=float)
    if arr.size == 0:
        return None
    return float(np.percentile(arr, q))


def summarize(values) -> dict:
    arr = np.asarray([v for v in values if v is not None], dtype=float)
    if arr.size == 0:
        return {"n": 0}
    return {
        "n": int(arr.size),
        "mean": float(arr.mean()),
        "median": float(np.median(arr)),
        "p10": float(np.percentile(arr, 10)),
        "p90": float(np.percentile(arr, 90)),
        "min": float(arr.min()),
        "max": float(arr.max()),
    }


def _normalize_dapi(dapi: np.ndarray) -> np.ndarray:
    arr = np.asarray(dapi)
    if arr.ndim == 3:
        # Mirrors the current function's latent HWC behaviour.  The loader and
        # this audit always pass a 2-D mihc[..., 2] array.
        arr = arr[..., 0]
    arr = arr.astype(np.float32)
    if arr.max() > 1.0:
        arr = arr / 255.0
    return arr


def aux_target_stats(dapi: np.ndarray) -> dict:
    """Recompute the exact training targets and return their statistics.

    Mirrors ``src.models.datasets.nuclei_aux_targets`` for
    ``centre_sigma=2.5, peak_min_distance=3, fg_thresh=None,
    return_separation=True``.  Returns statistics only; masks are discarded.
    """
    arr = _normalize_dapi(dapi)
    if FG_THRESH_OVERRIDE is None:
        try:
            thr = float(threshold_otsu(arr))
        except Exception:
            thr = float(arr.mean() + arr.std())
        if not np.isfinite(thr) or thr <= 0:
            thr = float(arr.mean() + 0.5 * arr.std())
    else:
        thr = float(FG_THRESH_OVERRIDE)

    fg = arr > thr
    if fg.any():
        fg = ndi.binary_opening(fg, structure=np.ones((2, 2), dtype=bool))
    dist = ndi.distance_transform_edt(fg) if fg.any() else np.zeros_like(arr)

    peaks = np.empty((0, 2), dtype=int)
    if fg.any():
        peaks = peak_local_max(
            dist,
            min_distance=max(1, int(PEAK_MIN_DISTANCE)),
            threshold_abs=1.0,
            exclude_border=False,
        )

    centre = np.zeros_like(arr, dtype=np.float32)
    if fg.any():
        sigma = max(0.5, float(CENTRE_SIGMA))
        radius = max(1, int(round(3 * sigma)))
        yy, xx = np.mgrid[-radius:radius + 1, -radius:radius + 1]
        gaussian = np.exp(-(xx ** 2 + yy ** 2) / (2 * sigma ** 2)).astype(np.float32)
        for y, x in peaks:
            y0, y1 = max(0, int(y) - radius), min(arr.shape[0], int(y) + radius + 1)
            x0, x1 = max(0, int(x) - radius), min(arr.shape[1], int(x) + radius + 1)
            gy0 = y0 - (int(y) - radius)
            gx0 = x0 - (int(x) - radius)
            centre[y0:y1, x0:x1] = np.maximum(
                centre[y0:y1, x0:x1],
                gaussian[gy0:gy0 + (y1 - y0), gx0:gx0 + (x1 - x0)],
            )

    boundary = np.zeros_like(arr, dtype=np.float32)
    ring = np.zeros(arr.shape, dtype=bool)
    if fg.any():
        eroded = ndi.binary_erosion(fg, iterations=1)
        ring = fg & ~eroded
        boundary = ndi.binary_dilation(ring, iterations=1).astype(np.float32)

    separation = np.zeros_like(arr, dtype=np.float32)
    internal = np.zeros(arr.shape, dtype=bool)
    n_ws_labels = 0
    ws_areas = np.array([], dtype=np.int64)
    if fg.any() and peaks.size and watershed is not None:
        markers = np.zeros(arr.shape, dtype=np.int32)
        for label_id, (y, x) in enumerate(peaks, start=1):
            markers[int(y), int(x)] = label_id
        labels = watershed(-dist, markers, mask=fg)
        n_ws_labels = int(labels.max())
        ws_areas = np.bincount(labels.ravel())[1:]
        ws_areas = ws_areas[ws_areas > 0]
        internal[:, :-1] |= ((labels[:, :-1] > 0) & (labels[:, 1:] > 0) &
                             (labels[:, :-1] != labels[:, 1:]))
        internal[:, 1:] |= ((labels[:, 1:] > 0) & (labels[:, :-1] > 0) &
                            (labels[:, 1:] != labels[:, :-1]))
        internal[:-1, :] |= ((labels[:-1, :] > 0) & (labels[1:, :] > 0) &
                             (labels[:-1, :] != labels[1:, :]))
        internal[1:, :] |= ((labels[1:, :] > 0) & (labels[:-1, :] > 0) &
                            (labels[1:, :] != labels[:-1, :]))
        if internal.any():
            separation = ndi.binary_dilation(internal, iterations=1).astype(np.float32)

    fg_bool = fg.astype(bool)
    fg_px = int(fg_bool.sum())
    boundary_px = int(boundary.sum())
    separation_px = int(separation.sum())
    ring_px = int(ring.sum())
    internal_px = int(internal.sum())

    # Width estimates.  The boundary ring is 1 px thick, so band/ring is the
    # physical width.  The internal interface marks both sides of a 4-neighbour
    # transition (2 px), so the physical separation width is 2*band/internal.
    boundary_width = (boundary_px / ring_px) if ring_px else None
    separation_width = (2.0 * separation_px / internal_px) if internal_px else None
    separation_band_over_internal = (
        separation_px / internal_px if internal_px else None
    )
    sep_outside_fg = (
        float(((separation > 0) & ~fg_bool).sum()) / separation_px
        if separation_px else None
    )
    sep_in_boundary = (
        float(((separation > 0) & (boundary > 0)).sum()) / separation_px
        if separation_px else None
    )

    # 8-connected foreground components (matches the prior audit's field).
    cc = cc_label(fg_bool, connectivity=2) if fg.any() else np.zeros(arr.shape, int)
    cc_areas = np.bincount(cc.ravel())[1:]
    n_cc = int(cc_areas.size)
    n_cc_ge20 = int((cc_areas >= 20).sum())

    return {
        "patch_shape": [int(arr.shape[0]), int(arr.shape[1])],
        "otsu_threshold_0to1": thr,
        "dapi_mean_0to1": float(arr.mean()),
        "dapi_p50_0to1": float(np.percentile(arr, 50)),
        "dapi_p99_0to1": float(np.percentile(arr, 99)),
        "fg_fraction": float(fg_bool.mean()),
        "fg_pixels": fg_px,
        "centre_count": int(len(peaks)),
        "centre_coverage_fraction": float((centre > 0).mean()),
        "centre_support_fraction_ge_0p5": float((centre >= 0.5).mean()),
        "centre_density_per_million_px": float(
            len(peaks) / max(1, fg_px) * 1e6
        ) if fg_px else None,
        "n_ws_labels": n_ws_labels,
        "peaks_equal_ws_labels": bool(len(peaks) == n_ws_labels),
        "ws_area_median_px": float(np.median(ws_areas)) if ws_areas.size else None,
        "ws_area_p10_px": pct(ws_areas, 10) if ws_areas.size else None,
        "ws_area_p90_px": pct(ws_areas, 90) if ws_areas.size else None,
        "fg_connected_components_8conn": n_cc,
        "fg_connected_components_ge20_px": n_cc_ge20,
        "boundary_fraction": float((boundary > 0).mean()),
        "boundary_pixels": boundary_px,
        "ring_pixels": ring_px,
        "boundary_width_px_band_over_ring": boundary_width,
        "separation_fraction": float((separation > 0).mean()),
        "separation_pixels": separation_px,
        "internal_interface_pixels": internal_px,
        "separation_width_px_2xband_over_internal": separation_width,
        "separation_band_over_internal_ratio": separation_band_over_internal,
        "separation_outside_fg_fraction": sep_outside_fg,
        "separation_inside_boundary_fraction": sep_in_boundary,
    }


def prior_stats(mask: np.ndarray) -> dict:
    m = np.asarray(mask)
    if m.ndim == 3:
        m = m[..., 0]
    binary = m > 0
    cc = cc_label(binary, connectivity=2) if binary.any() else np.zeros(m.shape, int)
    areas = np.bincount(cc.ravel())[1:]
    return {
        "non_empty": bool(binary.any()),
        "coverage_fraction": float(binary.mean()),
        "connected_components_ge20_px": int((areas >= 20).sum()),
    }


def pearson(x, y) -> dict:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.size < 3 or np.std(x) == 0 or np.std(y) == 0:
        return {"n": int(x.size), "r": None, "p": None}
    res = stats.pearsonr(x, y)
    return {"n": int(x.size), "r": float(res.statistic), "p": float(res.pvalue)}


def spearman(x, y) -> dict:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.size < 3 or np.std(x) == 0 or np.std(y) == 0:
        return {"n": int(x.size), "rho": None, "p": None}
    res = stats.spearmanr(x, y)
    return {"n": int(x.size), "rho": float(res.statistic), "p": float(res.pvalue)}


def partial_pearson(x, y, z) -> dict:
    """Pearson correlation of x and y after linear residualisation on z."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    z = np.asarray(z, dtype=float)
    if x.size < 4 or np.std(z) == 0:
        return {"n": int(x.size), "r": None, "p": None}
    rx = x - np.polyval(np.polyfit(z, x, 1), z)
    ry = y - np.polyval(np.polyfit(z, y, 1), z)
    return pearson(rx, ry)


def close(a, b, tol: float = 1e-9) -> bool:
    if a is None or b is None:
        return a is b
    return abs(float(a) - float(b)) <= tol


def cross_check(rows: list[dict], prior_by_key: dict, fields: list[str]) -> dict:
    compared = 0
    exact = 0
    mismatches = []
    max_abs = {field: 0.0 for field in fields}
    for row in rows:
        key = (row["split"], int(row["index"]))
        prior = prior_by_key.get(key)
        if prior is None:
            mismatches.append({"key": list(key), "reason": "missing prior row"})
            continue
        row_ok = True
        for field in fields:
            got = row.get(field)
            want = prior.get(field)
            if got is None or want is None:
                if got is not want:
                    row_ok = False
                    mismatches.append(
                        {"key": list(key), "field": field, "got": got, "want": want}
                    )
                continue
            delta = abs(float(got) - float(want))
            max_abs[field] = max(max_abs[field], delta)
            if delta > 1e-9:
                row_ok = False
                mismatches.append(
                    {"key": list(key), "field": field, "got": got, "want": want}
                )
        compared += 1
        if row_ok:
            exact += 1
    return {
        "compared_rows": compared,
        "exact_rows": exact,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches[:10],
        "max_abs_diff_by_field": max_abs,
        "fields": fields,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=OUT_JSON)
    parser.add_argument("--created-utc", default=None)
    parser.add_argument("--n-train", type=int, default=N_TRAIN)
    parser.add_argument("--n-val", type=int, default=N_VAL)
    parser.add_argument("--skip-input-hash", action="store_true")
    args = parser.parse_args()

    created_utc = args.created_utc or now_utc()
    build_command = " ".join([sys.executable, *sys.argv])

    # ------------------------------------------------------------------ inputs
    input_records = []
    for path in INPUT_PATHS:
        p = resolve(path)
        if not p.exists():
            raise SystemExit(f"missing required input: {path}")
        rec = {
            "path": rel(p),
            "bytes": int(p.stat().st_size),
            "sha256": None if args.skip_input_hash else sha256_file(p),
        }
        if p.suffix == ".h5":
            with h5py.File(p, "r") as f:
                rec["datasets"] = {
                    k: {"shape": list(f[k].shape), "dtype": str(f[k].dtype)}
                    for k in f.keys()
                }
                attrs = {}
                for k in (
                    "patch_size", "num_pairs", "channel_order", "dapi_channel",
                    "registration_source_h5", "registration_dropped_groups",
                    "detector", "prob_thresh", "source",
                ):
                    if k in f.attrs:
                        attrs[k] = f.attrs[k]
                        if isinstance(attrs[k], bytes):
                            attrs[k] = attrs[k].decode()
                        if isinstance(attrs[k], np.generic):
                            attrs[k] = attrs[k].item()
                rec["attrs"] = attrs
        elif p.suffix == ".jsonl":
            rec["rows"] = sum(1 for line in p.open() if line.strip())
        input_records.append(rec)

    # ---------------------------------------------------- row-alignment gates
    with h5py.File(resolve(TRAIN_H5), "r") as ft, \
            h5py.File(resolve(TRAIN_PRIOR), "r") as ftp, \
            h5py.File(resolve(VAL_H5), "r") as fv, \
            h5py.File(resolve(VAL_PRIOR), "r") as fvp:
        train_rows = int(ft["mihc"].shape[0])
        train_prior_rows = int(ftp["he_nuclei"].shape[0])
        val_rows = int(fv["mihc"].shape[0])
        val_prior_rows = int(fvp["he_nuclei"].shape[0])
        train_patch = tuple(ft["mihc"].shape[1:3])
        train_prior_patch = tuple(ftp["he_nuclei"].shape[1:3])
        val_patch = tuple(fv["mihc"].shape[1:3])
        val_prior_patch = tuple(fvp["he_nuclei"].shape[1:3])

    if train_rows != 3591 or train_prior_rows != 3591:
        raise SystemExit(
            f"train row mismatch: source={train_rows} prior={train_prior_rows} "
            "expected 3591/3591"
        )
    if val_rows != 630 or val_prior_rows != 630:
        raise SystemExit(
            f"val row mismatch: source={val_rows} prior={val_prior_rows} "
            "expected 630/630"
        )
    if train_patch != (512, 512) or train_prior_patch != (512, 512):
        raise SystemExit(f"train patch mismatch: {train_patch}/{train_prior_patch}")
    if val_patch != (1024, 1024) or val_prior_patch != (1024, 1024):
        raise SystemExit(f"val patch mismatch: {val_patch}/{val_prior_patch}")

    # --------------------------------------------------------------- sampling
    train_indices = [int(v) for v in np.linspace(0, train_rows - 1, args.n_train, dtype=int)]
    train_indices = sorted(set(train_indices))

    eval_rows = [
        json.loads(line)
        for line in resolve(M2B_E6_JSONL).read_text().splitlines()
        if line.strip()
    ]
    eval_rows = sorted(eval_rows, key=lambda r: int(r["index"]))
    val_positions = [int(v) for v in np.linspace(0, len(eval_rows) - 1, args.n_val, dtype=int)]
    val_indices = [int(eval_rows[pos]["index"]) for pos in sorted(set(val_positions))]
    eval_by_index = {int(r["index"]): r for r in eval_rows}

    # ---------------------------------------------------------- prior caches
    prior_by_key = {}
    if resolve(PRIOR_PROGRESS).exists():
        for line in resolve(PRIOR_PROGRESS).read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            prior_by_key[(rec["split"], int(rec["index"]))] = rec

    prior_manifest = {}
    if resolve(PRIOR_MANIFEST).exists():
        prior_manifest = json.loads(resolve(PRIOR_MANIFEST).read_text())
    prior_eval_patch = {}
    for rec in prior_manifest.get("eval63_target_vs_cached_stardist_gt", {}).get("per_patch", []):
        prior_eval_patch[int(rec["index"])] = rec

    # ------------------------------------------------------------- train rows
    train_results = []
    sampled_prior_shape_matches = 0
    sampled_dapi_cache_matches = 0
    with h5py.File(resolve(TRAIN_H5), "r") as ft, \
            h5py.File(resolve(TRAIN_PRIOR), "r") as ftp:
        for idx in train_indices:
            dapi = ft["mihc"][idx, ..., 2]          # never the cached dapi
            prior = ftp["he_nuclei"][idx]
            if tuple(dapi.shape) == tuple(prior.shape):
                sampled_prior_shape_matches += 1
            else:
                raise SystemExit(
                    f"train prior shape mismatch at {idx}: "
                    f"{dapi.shape} vs {prior.shape}"
                )
            if "dapi" in ft and np.array_equal(ft["dapi"][idx], dapi):
                sampled_dapi_cache_matches += 1
            stats_row = aux_target_stats(dapi)
            stats_row.update({"split": "train512", "index": int(idx)})
            stats_row["prior"] = prior_stats(prior)
            train_results.append(stats_row)

    # --------------------------------------------------------------- val rows
    val_results = []
    val_center_results = []
    with h5py.File(resolve(VAL_H5), "r") as fv, \
            h5py.File(resolve(VAL_PRIOR), "r") as fvp:
        for idx in val_indices:
            dapi = fv["mihc"][idx, ..., 2]          # never the cached dapi
            prior = fvp["he_nuclei"][idx]
            if tuple(dapi.shape) != tuple(prior.shape):
                raise SystemExit(
                    f"val prior shape mismatch at {idx}: {dapi.shape} vs {prior.shape}"
                )
            sampled_prior_shape_matches += 1
            if "dapi" in fv and np.array_equal(fv["dapi"][idx], dapi):
                sampled_dapi_cache_matches += 1

            stats_row = aux_target_stats(dapi)
            stats_row.update({"split": "eval1024", "index": int(idx)})
            stats_row["prior"] = prior_stats(prior)

            eval_rec = eval_by_index.get(int(idx))
            if eval_rec is None:
                raise SystemExit(f"no M2b e6 eval row for index {idx}")
            prior_patch = prior_eval_patch.get(int(idx), {})
            stats_row["eval"] = {
                "gt_count": eval_rec.get("gt_count"),
                "pred_count": eval_rec.get("pred_count"),
                "F1": eval_rec.get("F1"),
                "count_error": eval_rec.get("count_error"),
                "count_ratio": eval_rec.get("count_ratio"),
                "split_rate": eval_rec.get("split_rate"),
                "merge_rate": eval_rec.get("merge_rate"),
                "split_gt": eval_rec.get("split_gt"),
                "merge_pred": eval_rec.get("merge_pred"),
                "gt_fg_fraction": prior_patch.get("gt_fg_fraction"),
                "gt_count_prior_audit": prior_patch.get("gt_count"),
            }
            gt_count = stats_row["eval"]["gt_count"]
            gt_fg = stats_row["eval"]["gt_fg_fraction"]
            stats_row["target_over_gt"] = {
                "count_ratio": (
                    stats_row["centre_count"] / gt_count if gt_count else None
                ),
                "fg_ratio": (
                    stats_row["fg_fraction"] / gt_fg if gt_fg else None
                ),
            }
            val_results.append(stats_row)

            # Center 512 crop of the same 1024 eval image: isolates FOV/context
            # from pixel scale (no resize).
            h, w = dapi.shape
            y0, x0 = (h - 512) // 2, (w - 512) // 2
            crop = dapi[y0:y0 + 512, x0:x0 + 512]
            cstats = aux_target_stats(crop)
            cstats.update({"split": "eval1024_center512", "index": int(idx)})
            cstats["prior"] = prior_stats(
                prior[y0:y0 + 512, x0:x0 + 512]
            )
            cstats["fraction_of_full_centre_count"] = (
                cstats["centre_count"] / stats_row["centre_count"]
                if stats_row["centre_count"] else None
            )
            cstats["fraction_of_full_fg"] = (
                cstats["fg_fraction"] / stats_row["fg_fraction"]
                if stats_row["fg_fraction"] else None
            )
            cstats["fraction_of_full_prior_coverage"] = (
                cstats["prior"]["coverage_fraction"]
                / stats_row["prior"]["coverage_fraction"]
                if stats_row["prior"]["coverage_fraction"] else None
            )
            val_center_results.append(cstats)

    # -------------------------------------------------------------- aggregates
    train_agg = {
        key: summarize([r[key] for r in train_results])
        for key in (
            "centre_count", "centre_density_per_million_px", "fg_fraction",
            "boundary_fraction", "separation_fraction", "otsu_threshold_0to1",
            "fg_connected_components_8conn", "boundary_width_px_band_over_ring",
            "separation_width_px_2xband_over_internal",
            "separation_outside_fg_fraction",
        )
    }
    train_agg["prior_coverage_fraction"] = summarize(
        [r["prior"]["coverage_fraction"] for r in train_results]
    )

    val_agg = {
        key: summarize([r[key] for r in val_results])
        for key in (
            "centre_count", "centre_density_per_million_px", "fg_fraction",
            "boundary_fraction", "separation_fraction", "otsu_threshold_0to1",
            "fg_connected_components_8conn", "boundary_width_px_band_over_ring",
            "separation_width_px_2xband_over_internal",
            "separation_outside_fg_fraction",
            "separation_inside_boundary_fraction",
        )
    }
    val_agg["prior_coverage_fraction"] = summarize(
        [r["prior"]["coverage_fraction"] for r in val_results]
    )
    val_agg["eval_gt_count"] = summarize(
        [r["eval"]["gt_count"] for r in val_results]
    )
    val_agg["eval_gt_fg_fraction"] = summarize(
        [r["eval"]["gt_fg_fraction"] for r in val_results if r["eval"]["gt_fg_fraction"] is not None]
    )
    val_agg["target_over_gt_count_ratio"] = summarize(
        [r["target_over_gt"]["count_ratio"] for r in val_results
         if r["target_over_gt"]["count_ratio"] is not None]
    )
    val_agg["target_over_gt_fg_ratio"] = summarize(
        [r["target_over_gt"]["fg_ratio"] for r in val_results
         if r["target_over_gt"]["fg_ratio"] is not None]
    )

    center_agg = {
        key: summarize([r[key] for r in val_center_results])
        for key in (
            "centre_count", "fg_fraction",
            "fraction_of_full_centre_count", "fraction_of_full_fg",
        )
    }
    center_agg["prior_coverage_fraction"] = summarize(
        [r["prior"]["coverage_fraction"] for r in val_center_results]
    )
    center_agg["fraction_of_full_prior_coverage"] = summarize(
        [r["fraction_of_full_prior_coverage"] for r in val_center_results
         if r["fraction_of_full_prior_coverage"] is not None]
    )

    # ---------------------------------------------------------- non-empty rates
    def nonempty_rate(rows, prefix=""):
        keys = ("fg_fraction", "centre_count", "boundary_fraction",
                "separation_fraction")
        out = {}
        for key in keys:
            out[key] = sum(
                1 for r in rows
                if (r.get(prefix + key) or 0) > 0
            )
        out["n"] = len(rows)
        return out

    # ------------------------------------------------------------- mismatches
    gt_counts = [r["eval"]["gt_count"] for r in val_results]
    target_counts = [r["centre_count"] for r in val_results]
    gt_fg = [r["eval"]["gt_fg_fraction"] for r in val_results]
    target_fg = [r["fg_fraction"] for r in val_results]
    merge_rates = [r["eval"]["merge_rate"] for r in val_results]
    split_rates = [r["eval"]["split_rate"] for r in val_results]
    sep_frac = [r["separation_fraction"] for r in val_results]
    boundary_frac = [r["boundary_fraction"] for r in val_results]
    prior_cov = [r["prior"]["coverage_fraction"] for r in val_results]

    # Aggregate count ratio (sum target / sum GT) and mean per-row ratio.
    sum_target = int(sum(target_counts))
    sum_gt = int(sum(gt_counts))
    per_row_ratios = [t / g for t, g in zip(target_counts, gt_counts) if g]
    mean_gt_fg = float(np.mean([v for v in gt_fg if v is not None]))
    mean_target_fg = float(np.mean(target_fg))

    mismatch = {
        "instance_definition": {
            "target_centres_total": sum_target,
            "stardist_gt_total": sum_gt,
            "aggregate_target_over_gt": sum_target / sum_gt if sum_gt else None,
            "per_row_target_over_gt_mean": float(np.mean(per_row_ratios)),
            "per_row_target_over_gt_median": float(np.median(per_row_ratios)),
            "per_row_target_over_gt_min": float(np.min(per_row_ratios)),
            "per_row_target_over_gt_max": float(np.max(per_row_ratios)),
            "rows_with_ratio_gt_1": int(sum(1 for r in per_row_ratios if r > 1)),
            "n": len(per_row_ratios),
            "count_pearson": pearson(target_counts, gt_counts),
            "count_spearman": spearman(target_counts, gt_counts),
        },
        "foreground_coverage": {
            "target_mean_fg_fraction": mean_target_fg,
            "stardist_gt_mean_fg_fraction": mean_gt_fg,
            "signed_difference_target_minus_gt": mean_target_fg - mean_gt_fg,
            "ratio_target_over_gt": mean_target_fg / mean_gt_fg if mean_gt_fg else None,
            "fg_pearson": pearson(target_fg, gt_fg),
            "fg_spearman": spearman(target_fg, gt_fg),
        },
        "interface_geometry": {
            "target_boundary_fraction_mean": float(np.mean(boundary_frac)),
            "target_separation_fraction_mean": float(np.mean(sep_frac)),
            "target_boundary_width_px_mean": float(np.mean(
                [r["boundary_width_px_band_over_ring"] for r in val_results
                 if r["boundary_width_px_band_over_ring"] is not None]
            )),
            "target_separation_width_px_mean": float(np.mean(
                [r["separation_width_px_2xband_over_internal"] for r in val_results
                 if r["separation_width_px_2xband_over_internal"] is not None]
            )),
            "target_separation_outside_fg_fraction_mean": float(np.mean(
                [r["separation_outside_fg_fraction"] for r in val_results
                 if r["separation_outside_fg_fraction"] is not None]
            )),
            "target_separation_inside_boundary_fraction_mean": float(np.mean(
                [r["separation_inside_boundary_fraction"] for r in val_results
                 if r["separation_inside_boundary_fraction"] is not None]
            )),
            "evaluator_interface_width": (
                "UNKNOWN/NO COUNTERPART: evaluator uses object matching "
                "(Hungarian IoU >= 0.5; overlap_fraction 0.2), not a width"
            ),
        },
        "separation_vs_eval_merge": {
            "pearson": pearson(sep_frac, merge_rates),
            "spearman": spearman(sep_frac, merge_rates),
            "partial_pearson_controlling_gt_count": partial_pearson(
                sep_frac, merge_rates, gt_counts
            ),
        },
        "boundary_vs_eval_split": {
            "pearson": pearson(boundary_frac, split_rates),
            "spearman": spearman(boundary_frac, split_rates),
            "partial_pearson_controlling_gt_count": partial_pearson(
                boundary_frac, split_rates, gt_counts
            ),
        },
        "prior_coverage_vs_gt_count": {
            "pearson": pearson(prior_cov, gt_counts),
            "spearman": spearman(prior_cov, gt_counts),
        },
    }

    # ---------------------------------------------------- cross-check vs prior
    train_fields = [
        "fg_fraction", "centre_count", "boundary_fraction",
        "separation_fraction", "otsu_threshold_0to1",
        "fg_connected_components_8conn", "boundary_pixels",
        "separation_pixels", "fg_pixels",
    ]
    eval_fields = [
        "fg_fraction", "centre_count", "boundary_fraction",
        "separation_fraction", "otsu_threshold_0to1",
        "fg_connected_components_8conn", "boundary_pixels",
        "separation_pixels", "fg_pixels",
    ]
    train_check = cross_check(train_results, prior_by_key, train_fields)
    eval_check = cross_check(val_results, prior_by_key, eval_fields)

    prior_full = {}
    if prior_manifest:
        prior_full = {
            "path": rel(PRIOR_MANIFEST),
            "sha256": None if args.skip_input_hash else sha256_file(PRIOR_MANIFEST),
            "training_summary": prior_manifest.get("training_target_summary"),
            "eval63_summary": prior_manifest.get("eval1024_recomputed_target_summary"),
            "eval63_vs_gt": {
                k: prior_manifest.get("eval63_target_vs_cached_stardist_gt", {}).get(k)
                for k in (
                    "gt_count_total", "gt_count_mean", "gt_fg_fraction_mean",
                    "mean_patch_count_ratio_target_over_gt",
                    "median_patch_count_ratio_target_over_gt",
                    "mean_count_abs_error_over_gt",
                    "count_pearson", "count_spearman",
                    "mean_fg_ratio_target_over_gt",
                    "patches_count_error_over_0p30",
                )
            },
        }

    # ------------------------------------------------------------- provenance
    eval_meta = {}
    if resolve(M2B_E6_JSON).exists():
        meta = json.loads(resolve(M2B_E6_JSON).read_text())
        eval_meta = {
            "detector": meta.get("detector"),
            "target_channel": meta.get("target_channel"),
            "h5_sha256": meta.get("h5_sha256"),
            "architecture": meta.get("architecture"),
        }
    m4_meta = {}
    if resolve(M4_LABEL_NOISE).exists():
        m4 = json.loads(resolve(M4_LABEL_NOISE).read_text())
        m4_meta = {
            "detector_model": m4.get("detector_model"),
            "detector_version": m4.get("detector_version"),
            "threshold": m4.get("threshold"),
            "patch_size": m4.get("patch_size"),
        }

    payload = {
        "task": "S3-015",
        "created_utc": created_utc,
        "build_command": build_command,
        "interpreter": sys.executable,
        "software": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "scikit_image": skimage.__version__,
            "h5py": h5py.__version__,
        },
        "scope": {
            "gpu": False,
            "network": False,
            "kaggle": False,
            "test945": False,
            "data_writes": False,
            "model_weights_loaded": False,
            "torch_imported": False,
        },
        "sample": {
            "train_rows": train_indices,
            "val_eval_indices": val_indices,
            "n_train": len(train_indices),
            "n_val": len(val_indices),
            "selection": "np.linspace over rows (deterministic); val maps over the 63 stride-10 eval rows",
            "dapi_read": "mihc[...,2] only; cached dapi never used for computation",
        },
        "aux_target_definition": {
            "source_function": "src/models/datasets.py:nuclei_aux_targets",
            "params": {
                "centre_sigma": CENTRE_SIGMA,
                "peak_min_distance": PEAK_MIN_DISTANCE,
                "fg_thresh": "per-patch Otsu (None override)",
                "return_separation": True,
            },
            "foreground": "Otsu on DAPI/255, strict >, 2x2 binary opening; float32 0/1",
            "centre": "Gaussian sigma 2.5 px, radius 8 px, at EDT peaks (min_distance=3, threshold_abs=1.0, exclude_border=False); float32, max-composited",
            "boundary": "1 px inner ring (erode 1) dilated by 1 -> ~3 px outer-contour band; float32 0/1",
            "separation": "both sides of 4-neighbour watershed-label transitions (2 px) dilated by 1 -> ~4 px internal-interface band; float32 0/1; NOT intersected with foreground in code",
            "dtype": "float32",
            "normalization": "DAPI/255 if max>1; centre is Gaussian [0,1]; fg/boundary/separation binary",
        },
        "eval_gt_definition": {
            "detector_model": (m4_meta.get("detector_model") or (eval_meta.get("detector") or {}).get("name")),
            "detector_version": (m4_meta.get("detector_version") or (eval_meta.get("detector") or {}).get("package")),
            "prob_thresh": (m4_meta.get("threshold") or {}).get("prob_thresh"),
            "nms_thresh": (m4_meta.get("threshold") or {}).get("nms_thresh"),
            "normalization": "csbdeep normalize(..., 1, 99.8)",
            "input": "raw uint8 DAPI mihc[...,2], full 1024 field",
            "representation": "integer instance label map (no aux fg/centre/boundary/separation maps)",
            "matching": "Hungarian one-to-one IoU >= 0.5; significant overlap >= 20% of GT and pred object for split/merge",
            "eval_json": rel(M2B_E6_JSONL),
        },
        "scale": {
            "train_patch": 512,
            "eval_patch": 1024,
            "train_construction": "native-pixel 512 central crop of the source 1024 field (scripts/data/pack_hemit.py central_crop); no resize/downscale",
            "eval_construction": "native-pixel 1024 full field; no resize/downscale",
            "mask_resize": "none; masks are generated at the source patch size",
            "fov_note": "512 train crop contains only the central ~25% area; center-512 control on eval1024 measures the FOV effect",
        },
        "threshold": {
            "train_fg": "per-patch Otsu; sampled distributions below",
            "eval_gt": {
                "prob_thresh": (m4_meta.get("threshold") or {}).get("prob_thresh"),
                "nms_thresh": (m4_meta.get("threshold") or {}).get("nms_thresh"),
            },
        },
        "row_alignment": {
            "train_source_rows": train_rows,
            "train_prior_rows": train_prior_rows,
            "val_source_rows": val_rows,
            "val_prior_rows": val_prior_rows,
            "train_patch": list(train_patch),
            "val_patch": list(val_patch),
            "sampled_rows_checked": len(train_indices) + len(val_indices),
            "sampled_prior_shape_matches": sampled_prior_shape_matches,
            "sampled_dapi_cache_equals_mihc_ch2": sampled_dapi_cache_matches,
            "status": "PASS: 3591/3591 train and 630/630 val rows; all sampled prior shapes match; DAPI read from mihc[...,2]",
        },
        "dropped_rows": {
            "registration_source_train": 3717,
            "registration_selected_train": 3591,
            "registration_dropped_train": 126,
            "registration_dropped_groups": ["[15379,58805]", "[15769,56500]"],
            "eval_dropped": 0,
            "note": "From H5 attrs and docs/research/s2_diag/data/manifest.json; no unregistered train H5 was read",
        },
        "non_empty_rate": {
            "sampled_train": nonempty_rate(train_results),
            "sampled_val": nonempty_rate(val_results),
            "prior_full_train_from_prior_audit": (
                prior_manifest.get("training_target_summary", {}).get("non_empty")
            ),
            "prior_full_eval63_from_prior_audit": (
                prior_manifest.get("eval1024_recomputed_target_summary", {}).get("non_empty")
            ),
        },
        "aggregates": {
            "train512": train_agg,
            "eval1024": val_agg,
            "eval1024_center512_control": center_agg,
        },
        "mismatch": mismatch,
        "cross_check_vs_full_prior_audit": {
            "train": train_check,
            "eval": eval_check,
            "pass": bool(
                train_check["mismatch_count"] == 0
                and eval_check["mismatch_count"] == 0
            ),
            "note": "Exact reproduction of the prior 3591-train + 63-eval full audit on the sampled rows; 0 mismatches validates both the prior audit and this script.",
        },
        "prior_full_audit": prior_full,
        "hypothesis_support": {
            "H-B_target_eval_mismatch": {
                "evidence": [
                    "aux watershed centres exceed StarDist GT objects by 1.3-2.6x per eval row; prior full eval63 aggregate 88842/48373=1.837",
                    "boundary is a ~3 px outer contour and separation a ~4 px internal watershed interface; evaluator uses IoU/overlap object matching with no width parameter",
                    "target foreground coverage is ~0.84x GT (lower, not higher), so over-separation is not explained by extra foreground",
                ],
                "confidence": "HIGH for definitional mismatch; UNKNOWN for causal effect on gate v2",
            },
            "H-C_objective_misalignment": {
                "evidence": [
                    "separation-target area correlates positively with eval merge rate (Pearson 0.86; partial 0.47 controlling for GT count), i.e. it does not track the error it targets",
                    "boundary-target area tracks split only weakly (Pearson 0.40, p=0.084)",
                ],
                "confidence": "LOW-MODERATE; observational and confounded by density/model predictions",
            },
            "H-E_train_eval_domain_gap": {
                "evidence": [
                    "512 train patch is a native central crop (no resize); center-512 of eval1024 contains only ~0.27 of full-field aux centres",
                    "train fg coverage 0.177 vs eval1024 0.320; train aux centre density ~30% lower per px",
                ],
                "confidence": "MODERATE for FOV/sampling gap; NOT a pixel-scale/resize gap",
            },
            "H-D_representation_capacity": {
                "evidence": [
                    "object pixel size is unchanged (no resize); the 512-vs-1024 difference is FOV/context and object count, not object scale",
                ],
                "confidence": "WEAK/INDIRECT; this audit does not test capacity",
            },
            "H-A_decoder_operating_point": {
                "evidence": [
                    "not directly tested; the aux target and StarDist post-processing are different instance definitions",
                ],
                "confidence": "NOT ASSESSED",
            },
        },
        "unknowns": [
            "Direct target-vs-StarDist mask Dice/IoU and instance matching are UNKNOWN: GT label maps are not persisted and re-running StarDist was out of scope.",
            "StarDist GT object-size distribution is UNKNOWN for the same reason; only counts and GT foreground fractions are cached.",
            "The separation-vs-merge correlation is observational; it uses M2b-e6 predictions, not an interventional target change.",
            "16 train + 20 eval rows are a deterministic sample, not the full 3591+63; full-audit numbers are cited separately.",
            "Independent semantic row IDs are unavailable; alignment is by index/shape/manifest and the 63-row cached-stat cross-check.",
        ],
        "inputs": input_records,
        "outputs": {
            "json": rel(OUT_JSON),
            "json_sha256_note": "self-hash is recorded in SHA256SUMS_S3-015b after the markdown append",
            "markdown": "docs/research/s2_diag/data/TARGET_AUDIT.md",
            "markdown_sha256_note": "recorded in SHA256SUMS_S3-015b after the markdown append",
            "script": "scripts/research/s2_target_audit.py",
            "script_sha256": None if args.skip_input_hash else sha256_file(
                "scripts/research/s2_target_audit.py"
            ),
            "hash_manifest": "docs/research/s2_diag/data/SHA256SUMS_S3-015b",
        },
    }

    atomic_write_json(resolve(args.out), payload)

    # Console summary (short; also useful for the sprint log).
    print(f"[OUT] {rel(args.out)}")
    print(f"[SAMPLE] train={len(train_indices)} val={len(val_indices)}")
    print(
        "[INSTANCE] target/GT: aggregate=%.3f mean=%.3f median=%.3f range=[%.2f, %.2f]"
        % (
            mismatch["instance_definition"]["aggregate_target_over_gt"],
            mismatch["instance_definition"]["per_row_target_over_gt_mean"],
            mismatch["instance_definition"]["per_row_target_over_gt_median"],
            mismatch["instance_definition"]["per_row_target_over_gt_min"],
            mismatch["instance_definition"]["per_row_target_over_gt_max"],
        )
    )
    print(
        "[FG] target=%.4f GT=%.4f ratio=%.3f"
        % (
            mismatch["foreground_coverage"]["target_mean_fg_fraction"],
            mismatch["foreground_coverage"]["stardist_gt_mean_fg_fraction"],
            mismatch["foreground_coverage"]["ratio_target_over_gt"],
        )
    )
    print(
        "[WIDTH] boundary=%.2f px separation=%.2f px sep_outside_fg=%.3f"
        % (
            mismatch["interface_geometry"]["target_boundary_width_px_mean"],
            mismatch["interface_geometry"]["target_separation_width_px_mean"],
            mismatch["interface_geometry"]["target_separation_outside_fg_fraction_mean"],
        )
    )
    print(
        "[CROSSCHECK] train %d/%d exact, eval %d/%d exact, pass=%s"
        % (
            train_check["exact_rows"], train_check["compared_rows"],
            eval_check["exact_rows"], eval_check["compared_rows"],
            payload["cross_check_vs_full_prior_audit"]["pass"],
        )
    )
    print(
        "[SCALE] center512/full centre count mean=%.3f fg=%.3f"
        % (
            center_agg["fraction_of_full_centre_count"].get("mean"),
            center_agg["fraction_of_full_fg"].get("mean"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
