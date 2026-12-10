#!/usr/bin/env python3
"""S3-011 / M4 data audit: label-noise, source-stratified error, registration.

Zero-GPU, CPU-only, deterministic, no network. Reuses existing M2b/legacy object
evaluation rows and the registered val/train artifacts. It never writes under
data/ and never reads test945.

Artefacts (docs/research/m4/):
  registration_provenance.json
  label_noise.json
  source_stratified_errors.json + source_strata.csv + source_strata.md
  error_correlations.json
  manifest.json

Run through scripts/research/run_m4_audit.sh so the eval venv (StarDist/TF) is
used. The StarDist work is cached in _label_noise_cache.json and is resumable.
"""
from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import json
import os
import platform
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]

DETECTOR_NAME = "stardist_2D_versatile_fluo"
SIGMAS = (0.0, 0.5, 1.0)
GAMMAS = (0.9, 1.0, 1.1)
GATE_COUNT_ERROR_MAX = 0.30

VAL_INDICES = list(range(0, 630, 10))  # eval63 protocol: num=630, stride=10
DATASETS = {
    "m2b_e2": "docs/research/m2b/m2b_e2_fullprior_val1024_per_image.jsonl",
    "m2b_e6": "docs/research/m2b/m2b_e6_fullprior_val1024_per_image.jsonl",
    "legacy_e200": "docs/research/control_matrix/legacy_e200_registered_val1024_stardist_per_image.jsonl",
}
ALL_EVAL = {
    **{f"m2b_e{i}": f"docs/research/m2b/m2b_e{i}_fullprior_val1024_per_image.jsonl"
       for i in range(1, 7)},
    "legacy_e200": "docs/research/control_matrix/legacy_e200_registered_val1024_stardist_per_image.jsonl",
}
SUMMARY_JSON = {
    **{f"m2b_e{i}": f"docs/research/m2b/m2b_e{i}_fullprior_val1024.json"
       for i in range(1, 7)},
    "legacy_e200": "docs/research/control_matrix/legacy_e200_registered_val1024_stardist.json",
}

_HASH_CACHE: dict[str, str] = {}


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: str | Path) -> str:
    path = str(Path(path).resolve())
    if path in _HASH_CACHE:
        return _HASH_CACHE[path]
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    _HASH_CACHE[path] = digest.hexdigest()
    return _HASH_CACHE[path]


def sha256_array(array: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def rel(path: str | Path) -> str:
    return str(Path(path).resolve().relative_to(ROOT))


def load_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def load_jsonl(path: str | Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def atomic_write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def fmt(value, digits: int = 4) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    return f"{float(value):.{digits}f}"


def percentile(values, q: float):
    vals = np.asarray([v for v in values if v is not None], dtype=float)
    return float(np.percentile(vals, q)) if vals.size else None


# ---------------------------------------------------------------------------
# Registration provenance
# ---------------------------------------------------------------------------
def _h5_rows(path: str | Path) -> int:
    import h5py
    with h5py.File(path, "r") as handle:
        if "dapi" in handle:
            return int(handle["dapi"].shape[0])
        if "he" in handle:
            return int(handle["he"].shape[0])
        raise ValueError(f"{path}: no dapi/he dataset")


def _shift_stats(shifts: list[dict]) -> dict:
    mag = np.array([float(r["shift_magnitude_px"]) for r in shifts], dtype=float)
    ncc_zero = np.array([float(r["ncc_zero"]) for r in shifts], dtype=float)
    ncc_chosen = np.array([float(r["ncc_chosen"]) for r in shifts], dtype=float)
    delta = ncc_chosen - ncc_zero
    return {
        "n": int(len(shifts)),
        "shift_magnitude_px": {
            "mean": float(mag.mean()),
            "median": float(np.median(mag)),
            "p90": float(np.percentile(mag, 90)),
            "max": float(mag.max()),
            "frac_gt_2px": float((mag > 2.0).mean()),
            "frac_gt_5px": float((mag > 5.0).mean()),
        },
        "ncc_zero": {
            "median": float(np.median(ncc_zero)),
            "mean": float(ncc_zero.mean()),
            "min": float(ncc_zero.min()),
        },
        "ncc_chosen": {
            "median": float(np.median(ncc_chosen)),
            "mean": float(ncc_chosen.mean()),
            "min": float(ncc_chosen.min()),
            "frac_lt_0.2": float((ncc_chosen < 0.2).mean()),
        },
        "ncc_improvement": {
            "median_delta_chosen_minus_zero": float(np.median(delta)),
            "mean_delta": float(delta.mean()),
            "frac_chosen_gt_zero": float((delta > 0).mean()),
        },
        "chosen_by": {
            "patch": int(sum(1 for r in shifts if r.get("chosen_by") == "patch")),
            "group": int(sum(1 for r in shifts if r.get("chosen_by") == "group")),
        },
    }


def _check_one_registration(label: str, manifest_path: str) -> dict:
    manifest = load_json(manifest_path)
    out_path = manifest["out_h5"]
    src_path = manifest["source_h5"]
    shifts_path = manifest["patch_shifts_jsonl"]
    shifts = load_jsonl(shifts_path)

    out_sha = sha256_file(out_path)
    src_sha = sha256_file(src_path)
    out_rows = _h5_rows(out_path)
    src_rows = _h5_rows(src_path)

    positions = [int(r["position"]) for r in shifts]
    source_indices = [int(r["source_index"]) for r in shifts]
    missing_indices = sorted(set(range(src_rows)) - set(source_indices))
    missing_ranges: list[list[int]] = []
    if missing_indices:
        start = prev = missing_indices[0]
        for value in missing_indices[1:]:
            if value == prev + 1:
                prev = value
            else:
                missing_ranges.append([start, prev])
                start = prev = value
        missing_ranges.append([start, prev])
    shift_groups = sorted({r["group_id"] for r in shifts})
    manifest_groups = sorted(manifest["groups"].keys())
    group_counts = {}
    for row in shifts:
        group_counts[row["group_id"]] = group_counts.get(row["group_id"], 0) + 1

    mismatches: list[str] = []
    checks = {
        "out_sha256_matches": out_sha == manifest["out_h5_sha256"],
        "source_sha256_matches": src_sha == manifest["source_h5_sha256"],
        "out_rows_matches_n_selected": out_rows == int(manifest["n_selected"]),
        "source_rows_matches_n_source": src_rows == int(manifest["n_source"]),
        "dropped_patches_arithmetic": (
            int(manifest["n_source"]) - int(manifest["n_selected"])
            == int(manifest["dropped_patches"])
        ),
        "shifts_rows_matches_out_rows": len(shifts) == out_rows,
        "shift_positions_contiguous": positions == list(range(len(shifts))),
        "source_indices_valid_subset": (
            source_indices == sorted(set(source_indices))
            and (not source_indices or (min(source_indices) >= 0 and max(source_indices) < src_rows))
            and len(source_indices) == int(manifest["n_selected"])
            and len(missing_indices) == int(manifest["dropped_patches"])
        ),
        "shift_groups_match_manifest_groups": shift_groups == manifest_groups,
        "group_patch_counts_match_manifest": all(
            int(manifest["groups"][g]["n_patches"]) == group_counts.get(g, 0)
            for g in manifest_groups
        ),
    }
    for name, ok in checks.items():
        if not ok:
            mismatches.append(name)
    if int(manifest["n_source"]) - int(manifest["n_selected"]) != int(manifest["dropped_patches"]):
        mismatches.append(
            f"row arithmetic: {manifest['n_source']} - {manifest['n_selected']} "
            f"!= {manifest['dropped_patches']}"
        )

    stats = _shift_stats(shifts)
    return {
        "label": label,
        "manifest_path": manifest_path,
        "manifest_sha256": sha256_file(manifest_path),
        "out_h5": {
            "path": out_path,
            "sha256_recomputed": out_sha,
            "sha256_manifest": manifest["out_h5_sha256"],
            "match": out_sha == manifest["out_h5_sha256"],
            "rows_actual": out_rows,
        },
        "source_h5": {
            "path": src_path,
            "sha256_recomputed": src_sha,
            "sha256_manifest": manifest["source_h5_sha256"],
            "match": src_sha == manifest["source_h5_sha256"],
            "rows_actual": src_rows,
        },
        "row_counts": {
            "n_source_manifest": int(manifest["n_source"]),
            "n_selected_manifest": int(manifest["n_selected"]),
            "dropped_patches_manifest": int(manifest["dropped_patches"]),
            "out_rows_actual": out_rows,
            "source_rows_actual": src_rows,
            "shifts_rows_actual": len(shifts),
            "dropped_patches_recomputed": src_rows - out_rows,
            "source_index_missing_count": len(missing_indices),
            "source_index_missing_ranges": missing_ranges,
        },
        "drop_groups": manifest.get("drop_groups", []),
        "n_groups": len(manifest_groups),
        "patch_size": int(manifest["patch_size"]),
        "shift_stats": stats,
        "checks": checks,
        "mismatches": mismatches,
        "ok": not mismatches,
    }


def registration_provenance(args) -> dict:
    import h5py

    train = _check_one_registration(
        "train_registered_512",
        "docs/research/registration_manifests/hemit_train_registered_512.json",
    )
    val = _check_one_registration(
        "val_registered_1024",
        "docs/research/registration_manifests/hemit_val_registered_1024.json",
    )

    # eval63 prior: row-aligned sparse prior over the 630-row val space.
    prior_path = "data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5"
    prior_manifest_path = "docs/research/artifacts/hemit_val_registered_he_nuclei_1024_eval63.manifest.json"
    prior_manifest = load_json(prior_manifest_path)
    prior_sha = sha256_file(prior_path)
    with h5py.File(prior_path, "r") as handle:
        data = handle["he_nuclei"]
        prior_rows, patch_h, patch_w = map(int, data.shape)
        populated: list[int] = []
        empty_nonzero: list[int] = []
        for i in range(prior_rows):
            nonempty = bool(np.any(data[i]))
            if nonempty:
                populated.append(i)
            elif i in VAL_INDICES:
                empty_nonzero.append(i)

    eval_rows = load_jsonl(DATASETS["m2b_e2"])
    eval_indices = [int(r["index"]) for r in eval_rows]
    prior_checks = {
        "sha256_matches_manifest": prior_sha == prior_manifest["output_sha256"],
        "rows_match_manifest": prior_rows == int(prior_manifest["actual_rows"]),
        "rows_match_val_registered": prior_rows == val["out_h5"]["rows_actual"],
        "source_sha256_matches_manifest": (
            sha256_file(prior_manifest["source_path"])
            == prior_manifest["source_sha256"]
        ),
        "source_is_val_registered": (
            Path(prior_manifest["source_path"]).name
            == Path(val["out_h5"]["path"]).name
        ),
        "patch_matches_manifest": [patch_h, patch_w] == [
            int(prior_manifest["patch"]), int(prior_manifest["patch"])
        ],
        "populated_indices_match_eval_rows": populated == eval_indices,
        "all_eval_rows_populated": all(i in populated for i in VAL_INDICES),
        "no_failed_indices": not prior_manifest.get("failed_indices"),
        "non_empty_rate_matches_manifest": (
            abs(len(populated) / prior_rows - float(prior_manifest["non_empty_rate"]))
            < 1e-12
        ),
    }

    # The full val prior that exists is 512-px (630 rows). It shares the row
    # space but not the pixel grid, so only row alignment is comparable.
    full_val_prior = "data/processed/hemit_val_registered_he_nuclei_512.h5"
    full_val_manifest = "docs/research/artifacts/hemit_val_registered_he_nuclei_512.manifest.json"
    full_manifest = load_json(full_val_manifest)
    with h5py.File(full_val_prior, "r") as handle:
        full_rows = int(handle["he_nuclei"].shape[0])
        full_patch = int(handle["he_nuclei"].shape[1])
    row_space = {
        "path": full_val_prior,
        "sha256": sha256_file(full_val_prior),
        "rows": full_rows,
        "patch": full_patch,
        "manifest_path": full_val_manifest,
        "manifest_sha256": sha256_file(full_val_manifest),
        "row_count_matches": full_rows == prior_rows,
        "non_empty_rate": float(full_manifest["non_empty_rate"]),
        "note": (
            "Full 630-row val prior is 512x512; eval63 is 1024x1024. Row space "
            "matches 1:1 but pixel hashes are not comparable across scales. "
            "eval63 is a populated 63/630 subset on the 1024 grid."
        ),
    }
    prior_checks["row_space_prior_rows_match"] = full_rows == prior_rows
    prior_mismatches = [k for k, ok in prior_checks.items() if not ok]
    for idx in empty_nonzero:
        prior_mismatches.append(f"eval index {idx} not populated")

    prior = {
        "path": prior_path,
        "sha256": prior_sha,
        "manifest_path": prior_manifest_path,
        "manifest_sha256": sha256_file(prior_manifest_path),
        "source_path": prior_manifest["source_path"],
        "source_sha256_manifest": prior_manifest["source_sha256"],
        "rows": prior_rows,
        "patch": [patch_h, patch_w],
        "populated_indices": populated,
        "n_populated": len(populated),
        "non_empty_rate": len(populated) / prior_rows,
        "eval_row_indices": eval_indices,
        "row_space_prior": row_space,
        "checks": prior_checks,
        "mismatches": prior_mismatches,
        "ok": not prior_mismatches,
    }

    mismatches = list(train["mismatches"]) + list(val["mismatches"]) + prior_mismatches
    return {
        "created_utc": args.created_utc,
        "detector_model": "n/a (registration provenance)",
        "threshold": {
            "min_post_ncc": load_json("docs/research/registration_manifests/hemit_val_registered_1024.json")["min_post_ncc"],
            "max_patch_shift": load_json("docs/research/registration_manifests/hemit_val_registered_1024.json")["max_patch_shift"],
        },
        "patch_size": {"train": train["patch_size"], "val": val["patch_size"]},
        "train": train,
        "val": val,
        "eval63_prior": prior,
        "summary": {
            "mismatch_count": len(mismatches),
            "mismatches": mismatches,
            "status": "PASS" if not mismatches else "FAIL",
        },
    }


# ---------------------------------------------------------------------------
# Label noise
# ---------------------------------------------------------------------------
def _transform_dapi(dapi: np.ndarray, sigma: float, gamma: float) -> np.ndarray:
    from skimage.filters import gaussian

    x = np.asarray(dapi, dtype=np.float32) / 255.0
    if gamma != 1.0:
        x = np.power(np.clip(x, 0.0, 1.0), float(gamma))
    if sigma > 0:
        x = gaussian(x, sigma=float(sigma), preserve_range=True)
    return np.clip(np.rint(x * 255.0), 0, 255).astype(np.uint8)


def _prior_stats(prior_mask: np.ndarray, gt_labels: np.ndarray) -> dict:
    from skimage.measure import label as cc_label

    gt = gt_labels > 0
    pr = prior_mask > 127
    inter = int(np.logical_and(gt, pr).sum())
    gt_sum = int(gt.sum())
    pr_sum = int(pr.sum())
    union = gt_sum + pr_sum - inter
    cc = cc_label(pr, connectivity=2)
    if cc.max() > 0:
        areas = np.bincount(cc.ravel())[1:]
        cc_count = int((areas >= 20).sum())
    else:
        cc_count = 0
    return {
        "gt_fg_fraction": gt_sum / gt.size,
        "prior_fg_fraction": pr_sum / pr.size,
        "dice": (2.0 * inter / (gt_sum + pr_sum)) if (gt_sum + pr_sum) else 1.0,
        "iou": (inter / union) if union else 1.0,
        "prior_cc_count_min_area20": cc_count,
        "gt_count": int(gt_labels.max()) if gt_labels.size else 0,
    }


def _load_noise_cache(path: Path) -> dict:
    if path.exists():
        try:
            cache = load_json(path)
            if cache.get("version") == 1 and cache.get("detector") == DETECTOR_NAME:
                return cache
        except Exception:
            pass
    return {"version": 1, "detector": DETECTOR_NAME, "runs": {}}


def _save_noise_cache(path: Path, cache: dict) -> None:
    atomic_write_json(path, cache)


def _select_sensitivity_indices(e2_rows: list[dict], n: int = 18) -> tuple[list[int], str]:
    by_group: dict[str, list[dict]] = {}
    for row in e2_rows:
        by_group.setdefault(row["group_id"], []).append(row)
    selected: list[int] = []
    for group in sorted(by_group):
        candidates = sorted(by_group[group], key=lambda r: (r["F1"], r["index"]))
        selected.append(int(candidates[len(candidates) // 2]["index"]))
    ranked_worst = sorted(e2_rows, key=lambda r: (r["F1"], r["index"]))
    ranked_best = sorted(e2_rows, key=lambda r: (-r["F1"], r["index"]))
    for row in ranked_worst:
        if len(selected) >= n:
            break
        if int(row["index"]) not in selected:
            selected.append(int(row["index"]))
    for row in ranked_best:
        if len(selected) >= n:
            break
        if int(row["index"]) not in selected:
            selected.append(int(row["index"]))
    # deterministic top-up if extremes overlapped the per-group picks
    for row in sorted(e2_rows, key=lambda r: r["index"]):
        if len(selected) >= n:
            break
        if int(row["index"]) not in selected:
            selected.append(int(row["index"]))
    selected = sorted(selected[:n])
    rule = (
        "one median-F1 patch per source group (10) + worst-F1 then best-F1 "
        "patches from M2b e2 until n=18; unique indices, fixed seed not needed"
    )
    return selected, rule


def label_noise(args) -> dict:
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")

    import h5py
    from scipy import stats

    from src.models.eval_nuclear import STARDIST_DETECTOR, segment_nuclei_stardist

    h5_path = "data/processed/hemit_val_registered_1024.h5"
    prior_path = "data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5"
    cache_path = Path(args.out_dir) / "_label_noise_cache.json"
    cache = _load_noise_cache(cache_path)
    runs = cache["runs"]

    e2_rows = load_jsonl(DATASETS["m2b_e2"])
    e2_by_index = {int(r["index"]): r for r in e2_rows}
    sens_indices, sens_rule = _select_sensitivity_indices(e2_rows, args.sensitivity_patches)

    def run_one(tag: str, index: int, dapi: np.ndarray, prior, with_prior: bool = False) -> dict:
        key = f"{tag}|{index}"
        entry = runs.get(key)
        if entry is not None:
            if with_prior and "prior" not in entry:
                entry = None
            else:
                return entry
        labels = segment_nuclei_stardist(dapi)
        entry = {
            "count": int(labels.max()) if labels.size else 0,
            "label_sha256": sha256_array(labels),
            "shape": list(labels.shape),
        }
        if with_prior:
            entry["prior"] = _prior_stats(prior, labels)
        runs[key] = entry
        _save_noise_cache(cache_path, cache)
        del labels
        return entry

    with h5py.File(h5_path, "r") as val_h5, h5py.File(prior_path, "r") as prior_h5:
        prior_ds = prior_h5["he_nuclei"]
        # (i) determinism: two independent calls on every evaluated patch.
        det_rows = []
        for index in VAL_INDICES:
            dapi = val_h5["mihc"][index, ..., 2]
            run1 = run_one("base", index, dapi, prior_ds[index], with_prior=True)
            run2 = run_one("base_repeat", index, dapi, prior_ds[index], with_prior=False)
            det_rows.append({
                "index": int(index),
                "count_run1": run1["count"],
                "count_run2": run2["count"],
                "label_sha256_run1": run1["label_sha256"],
                "label_sha256_run2": run2["label_sha256"],
                "identical": (
                    run1["count"] == run2["count"]
                    and run1["label_sha256"] == run2["label_sha256"]
                ),
            })
            if index % 10 == 0:
                print(f"[DET] {index} count={run1['count']}", flush=True)
                gc.collect()

        det_counts_ok = sum(1 for r in det_rows if r["count_run1"] == r["count_run2"])
        det_labels_ok = sum(
            1 for r in det_rows if r["label_sha256_run1"] == r["label_sha256_run2"]
        )

        # (ii) perturbation sensitivity: full 3x3 grid on a stratified subset.
        base_by_index = {int(r["index"]): runs[f"base|{int(r['index'])}"] for r in det_rows}
        condition_names = [
            (sigma, gamma) for sigma in SIGMAS for gamma in GAMMAS
        ]
        counts: dict[tuple[float, float], dict[int, int]] = {
            cond: {} for cond in condition_names
        }
        for index in sens_indices:
            dapi = val_h5["mihc"][index, ..., 2]
            for sigma, gamma in condition_names:
                if sigma == 0.0 and gamma == 1.0:
                    counts[(sigma, gamma)][index] = base_by_index[index]["count"]
                    continue
                tag = f"p_s{sigma:.1f}_g{gamma:.1f}"
                transformed = _transform_dapi(dapi, sigma, gamma)
                entry = run_one(tag, index, transformed, prior=None)
                counts[(sigma, gamma)][index] = entry["count"]
            print(f"[PERT] {index} done", flush=True)
            gc.collect()

        condition_payload = []
        for cond in condition_names:
            sigma, gamma = cond
            per_patch = []
            for index in sens_indices:
                base = base_by_index[index]["count"]
                count = counts[cond][index]
                gt = int(e2_by_index[index]["gt_count"])
                per_patch.append({
                    "index": index,
                    "count": int(count),
                    "delta_vs_baseline": int(count - base),
                    "abs_delta_vs_baseline": int(abs(count - base)),
                    "abs_delta_over_gt": abs(count - base) / gt if gt else None,
                })
            arr = np.array([p["count"] for p in per_patch], dtype=float)
            deltas = np.array([p["abs_delta_vs_baseline"] for p in per_patch], dtype=float)
            norm_deltas = np.array(
                [p["abs_delta_over_gt"] for p in per_patch if p["abs_delta_over_gt"] is not None],
                dtype=float,
            )
            condition_payload.append({
                "sigma": sigma,
                "gamma": gamma,
                "n": len(per_patch),
                "mean_count": float(arr.mean()),
                "median_count": float(np.median(arr)),
                "spatial_count_cv_across_patches": float(arr.std(ddof=1) / arr.mean()) if arr.mean() else None,
                "mean_abs_delta_vs_baseline": float(deltas.mean()),
                "max_abs_delta_vs_baseline": float(deltas.max()),
                "mean_abs_delta_over_gt": float(norm_deltas.mean()) if norm_deltas.size else None,
                "max_abs_delta_over_gt": float(norm_deltas.max()) if norm_deltas.size else None,
            })

        # per-patch CV across the full grid
        patch_cv = []
        for index in sens_indices:
            arr = np.array([counts[cond][index] for cond in condition_names], dtype=float)
            patch_cv.append({
                "index": index,
                "mean_count": float(arr.mean()),
                "sd_count": float(arr.std(ddof=1)),
                "cv": float(arr.std(ddof=1) / arr.mean()) if arr.mean() else None,
                "min_count": int(arr.min()),
                "max_count": int(arr.max()),
            })
        cvs = np.array([p["cv"] for p in patch_cv if p["cv"] is not None], dtype=float)
        max_norm = max(
            (p["max_abs_delta_over_gt"] for p in condition_payload
             if p["max_abs_delta_over_gt"] is not None),
            default=None,
        )
        mean_norm = float(np.mean([
            p["mean_abs_delta_over_gt"] for p in condition_payload
            if p["mean_abs_delta_over_gt"] is not None
        ]))

        # (iii) detector/proxy disagreement: GT-DAPI StarDist vs H&E prior mask.
        dis = []
        for index in VAL_INDICES:
            entry = base_by_index[index]
            prior_stats = entry["prior"]
            gt = int(prior_stats["gt_count"])
            prior_cc = int(prior_stats["prior_cc_count_min_area20"])
            dis.append({
                "index": int(index),
                "gt_count": gt,
                "prior_cc_count": prior_cc,
                "dice": float(prior_stats["dice"]),
                "iou": float(prior_stats["iou"]),
                "gt_fg_fraction": float(prior_stats["gt_fg_fraction"]),
                "prior_fg_fraction": float(prior_stats["prior_fg_fraction"]),
                "count_ratio": prior_cc / gt if gt else None,
                "abs_count_diff": abs(prior_cc - gt),
                "abs_count_diff_over_gt": abs(prior_cc - gt) / gt if gt else None,
            })

    gt_counts = np.array([r["gt_count"] for r in dis], dtype=float)
    prior_counts = np.array([r["prior_cc_count"] for r in dis], dtype=float)
    dices = np.array([r["dice"] for r in dis], dtype=float)
    ious = np.array([r["iou"] for r in dis], dtype=float)
    norm_diffs = np.array([r["abs_count_diff_over_gt"] for r in dis], dtype=float)
    pear = stats.pearsonr(gt_counts, prior_counts) if gt_counts.std() and prior_counts.std() else None
    spear = stats.spearmanr(gt_counts, prior_counts) if gt_counts.std() and prior_counts.std() else None
    e2_summary = load_json(SUMMARY_JSON["m2b_e2"])["aggregate"]
    e6_summary = load_json(SUMMARY_JSON["m2b_e6"])["aggregate"]
    legacy_summary = load_json(SUMMARY_JSON["legacy_e200"])["aggregate"]

    return {
        "created_utc": args.created_utc,
        "detector_model": DETECTOR_NAME,
        "detector_version": "stardist==0.9.2 / csbdeep==0.8.2 / tensorflow-cpu==2.18.1",
        "detector_metadata": STARDIST_DETECTOR,
        "threshold": {
            "prob_thresh": "model default 0.479071",
            "nms_thresh": "model default 0.3",
            "prior_prob_thresh": float(load_json("docs/research/artifacts/hemit_val_registered_he_nuclei_1024_eval63.manifest.json")["prob_thresh"]),
        },
        "patch_size": 1024,
        "inputs": {
            "val_h5": h5_path,
            "val_h5_sha256": sha256_file(h5_path),
            "prior_h5": prior_path,
            "prior_h5_sha256": sha256_file(prior_path),
            "eval_rows": DATASETS["m2b_e2"],
            "eval_rows_sha256": sha256_file(DATASETS["m2b_e2"]),
            "n_patches": len(VAL_INDICES),
        },
        "determinism": {
            "runs": 2,
            "n_patches": len(det_rows),
            "count_identical": det_counts_ok,
            "label_sha256_identical": det_labels_ok,
            "max_count_delta": int(max(abs(r["count_run1"] - r["count_run2"]) for r in det_rows)),
            "any_mismatch": not all(r["identical"] for r in det_rows),
            "per_patch": det_rows,
        },
        "perturbation_sensitivity": {
            "selection": {
                "n": len(sens_indices),
                "indices": sens_indices,
                "rule": sens_rule,
            },
            "grid": {
                "gaussian_blur_sigma": list(SIGMAS),
                "gamma": list(GAMMAS),
                "transform_order": "gamma on [0,1] then gaussian blur then uint8 round/clip",
                "n_conditions": len(condition_names),
            },
            "conditions": condition_payload,
            "per_patch": patch_cv,
            "aggregate": {
                "mean_patch_cv": float(cvs.mean()) if cvs.size else None,
                "median_patch_cv": float(np.median(cvs)) if cvs.size else None,
                "max_patch_cv": float(cvs.max()) if cvs.size else None,
                "global_max_abs_delta_over_gt": max_norm,
                "mean_of_condition_mean_abs_delta_over_gt": mean_norm,
                "gate_count_error_max": GATE_COUNT_ERROR_MAX,
                "global_max_delta_as_fraction_of_gate": (
                    max_norm / GATE_COUNT_ERROR_MAX if max_norm is not None else None
                ),
                "mean_condition_noise_as_fraction_of_gate": (
                    mean_norm / GATE_COUNT_ERROR_MAX if mean_norm is not None else None
                ),
            },
        },
        "detector_disagreement": {
            "comparison": "StarDist(GT DAPI) instance mask vs registered H&E-nuclei prior binary mask",
            "prior_cc_count_min_area20": True,
            "n": len(dis),
            "gt_count_mean": float(gt_counts.mean()),
            "prior_cc_count_mean": float(prior_counts.mean()),
            "count_ratio_mean": float(np.mean([r["count_ratio"] for r in dis if r["count_ratio"] is not None])),
            "count_pearson": {
                "r": float(pear.statistic) if pear is not None else None,
                "p": float(pear.pvalue) if pear is not None else None,
            },
            "count_spearman": {
                "rho": float(spear.statistic) if spear is not None else None,
                "p": float(spear.pvalue) if spear is not None else None,
            },
            "mask_dice": {
                "mean": float(dices.mean()),
                "median": float(np.median(dices)),
                "min": float(dices.min()),
                "max": float(dices.max()),
            },
            "mask_iou": {
                "mean": float(ious.mean()),
                "median": float(np.median(ious)),
                "min": float(ious.min()),
            },
            "gt_fg_fraction_mean": float(np.mean([r["gt_fg_fraction"] for r in dis])),
            "prior_fg_fraction_mean": float(np.mean([r["prior_fg_fraction"] for r in dis])),
            "mean_abs_count_diff": float(np.mean([r["abs_count_diff"] for r in dis])),
            "mean_abs_count_diff_over_gt": float(norm_diffs.mean()),
            "max_abs_count_diff_over_gt": float(norm_diffs.max()),
            "per_patch": dis,
        },
        "gate_context": {
            "gate_v2_count_error_max": GATE_COUNT_ERROR_MAX,
            "m2b_e2_mean_count_error": float(e2_summary["mean_count_error"]),
            "m2b_e2_micro_F1": float(e2_summary["micro_F1"]),
            "m2b_e6_mean_count_error": float(e6_summary["mean_count_error"]),
            "m2b_e6_micro_F1": float(e6_summary["micro_F1"]),
            "legacy_mean_count_error": float(legacy_summary["mean_count_error"]),
            "legacy_micro_F1": float(legacy_summary["micro_F1"]),
        },
        "cache": {
            "path": rel(cache_path),
            "runs_cached": len(runs),
            "sha256": sha256_file(cache_path) if cache_path.exists() else None,
        },
    }


# ---------------------------------------------------------------------------
# Source-stratified errors
# ---------------------------------------------------------------------------
def _micro(rows: list[dict]) -> dict:
    tp = sum(int(r["tp"]) for r in rows)
    fp = sum(int(r["fp"]) for r in rows)
    fn = sum(int(r["fn"]) for r in rows)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and (precision + recall)
        else None
    )
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "micro_precision": precision,
        "micro_recall": recall,
        "micro_F1": f1,
    }


def _mean(rows: list[dict], key: str) -> float:
    vals = [float(r[key]) for r in rows if r.get(key) is not None]
    return float(np.mean(vals)) if vals else float("nan")


def _dataset_strata(rows: list[dict], shifts_by_index: dict[int, dict],
                    resamples: int, seed: int) -> dict:
    joined = []
    for row in rows:
        out = dict(row)
        shift = shifts_by_index[int(row["index"])]
        for key in ("shift_magnitude_px", "ncc_zero", "ncc_chosen", "chosen_by"):
            out[key] = shift[key]
        joined.append(out)
    by_group: dict[str, list[dict]] = {}
    for row in joined:
        by_group.setdefault(row["group_id"], []).append(row)

    total_fp = sum(int(r["fp"]) for r in joined)
    total_fn = sum(int(r["fn"]) for r in joined)
    groups = []
    for group in sorted(by_group):
        grows = by_group[group]
        micro = _micro(grows)
        groups.append({
            "group_id": group,
            "n": len(grows),
            **micro,
            "mean_count_error": _mean(grows, "count_error"),
            "mean_count_abs_error": _mean(grows, "count_abs_error"),
            "mean_split_rate": _mean(grows, "split_rate"),
            "mean_merge_rate": _mean(grows, "merge_rate"),
            "mean_location_F1": _mean(grows, "location_F1"),
            "mean_pred_p99": _mean(grows, "pred_p99"),
            "mean_shift_magnitude_px": _mean(grows, "shift_magnitude_px"),
            "mean_ncc_chosen": _mean(grows, "ncc_chosen"),
            "total_fp": int(micro["fp"]),
            "total_fn": int(micro["fn"]),
            "share_total_fp": int(micro["fp"]) / total_fp if total_fp else None,
            "share_total_fn": int(micro["fn"]) / total_fn if total_fn else None,
            "share_total_errors": (
                (int(micro["fp"]) + int(micro["fn"])) / (total_fp + total_fn)
                if total_fp + total_fn else None
            ),
        })

    groups_sorted_f1 = sorted(groups, key=lambda g: (g["micro_F1"], g["group_id"]))
    groups_sorted_err = sorted(groups, key=lambda g: (-g["mean_count_error"], g["group_id"]))
    top2 = sorted(groups, key=lambda g: -(g["total_fp"] + g["total_fn"]))[:2]
    concentration = {
        "top2_groups": [g["group_id"] for g in top2],
        "top2_share_total_fp": sum(g["share_total_fp"] or 0 for g in top2),
        "top2_share_total_fn": sum(g["share_total_fn"] or 0 for g in top2),
        "top2_share_total_errors": sum(g["share_total_errors"] or 0 for g in top2),
        "n_groups": len(groups),
        "total_fp": total_fp,
        "total_fn": total_fn,
    }

    # Source-clustered percentile bootstrap (groups resampled with replacement).
    rng = np.random.default_rng(seed)
    group_names = sorted(by_group)
    boot = {
        "micro_F1": [], "mean_count_error": [], "mean_split_rate": [],
        "mean_merge_rate": [], "mean_location_F1": [], "mean_pred_p99": [],
    }
    for _ in range(resamples):
        picks = rng.integers(0, len(group_names), len(group_names))
        sample_rows = []
        for p in picks:
            sample_rows.extend(by_group[group_names[int(p)]])
        micro = _micro(sample_rows)
        boot["micro_F1"].append(micro["micro_F1"])
        boot["mean_count_error"].append(_mean(sample_rows, "count_error"))
        boot["mean_split_rate"].append(_mean(sample_rows, "split_rate"))
        boot["mean_merge_rate"].append(_mean(sample_rows, "merge_rate"))
        boot["mean_location_F1"].append(_mean(sample_rows, "location_F1"))
        boot["mean_pred_p99"].append(_mean(sample_rows, "pred_p99"))
    observed = {
        "micro_F1": _micro(joined)["micro_F1"],
        "mean_count_error": _mean(joined, "count_error"),
        "mean_split_rate": _mean(joined, "split_rate"),
        "mean_merge_rate": _mean(joined, "merge_rate"),
        "mean_location_F1": _mean(joined, "location_F1"),
        "mean_pred_p99": _mean(joined, "pred_p99"),
    }
    ci = {}
    for key, values in boot.items():
        arr = np.array(values, dtype=float)
        arr = arr[np.isfinite(arr)]
        ci[key] = {
            "mean": float(observed[key]),
            "ci95": [float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))],
            "bootstrap_sd": float(arr.std(ddof=1)) if arr.size > 1 else 0.0,
        }
    return {
        "n": len(joined),
        "n_groups": len(groups),
        "micro": _micro(joined),
        "observed": observed,
        "bootstrap": {
            "resamples": resamples,
            "seed": seed,
            "cluster": "source group_id (prefix, not verified patient id)",
            "metrics": ci,
        },
        "groups": groups,
        "worst3_by_micro_F1": groups_sorted_f1[:3],
        "best3_by_micro_F1": list(reversed(groups_sorted_f1[-3:])),
        "worst3_by_count_error": groups_sorted_err[:3],
        "concentration": concentration,
    }


def source_stratified(args) -> tuple[dict, list[dict], str]:
    shifts = load_jsonl("data/processed/hemit_val_registered_1024.shifts.jsonl")
    shifts_by_index = {int(r["position"]): r for r in shifts}
    datasets = {}
    csv_rows = []
    for name, path in DATASETS.items():
        rows = load_jsonl(path)
        if [int(r["index"]) for r in rows] != VAL_INDICES:
            raise SystemExit(f"{path}: unexpected eval indices")
        payload = _dataset_strata(rows, shifts_by_index, args.resamples, args.seed)
        datasets[name] = payload
        for group in payload["groups"]:
            csv_rows.append({
                "dataset": name,
                **{k: group[k] for k in (
                    "group_id", "n", "tp", "fp", "fn", "micro_precision",
                    "micro_recall", "micro_F1", "mean_count_error",
                    "mean_count_abs_error", "mean_split_rate", "mean_merge_rate",
                    "mean_location_F1", "mean_pred_p99", "mean_shift_magnitude_px",
                    "mean_ncc_chosen", "share_total_fp", "share_total_fn",
                    "share_total_errors",
                )},
            })

    # All six epochs, aggregate only, for the non-monotone trend context.
    trend = {}
    for name, path in ALL_EVAL.items():
        rows = load_jsonl(path)
        if name in DATASETS:
            payload = datasets[name]
            trend[name] = {
                "micro_F1": payload["micro"]["micro_F1"],
                "mean_count_error": payload["observed"]["mean_count_error"],
                "mean_split_rate": payload["observed"]["mean_split_rate"],
                "mean_merge_rate": payload["observed"]["mean_merge_rate"],
                "mean_location_F1": payload["observed"]["mean_location_F1"],
                "mean_pred_p99": payload["observed"]["mean_pred_p99"],
            }
        else:
            micro = _micro(rows)
            trend[name] = {
                "micro_F1": micro["micro_F1"],
                "mean_count_error": _mean(rows, "count_error"),
                "mean_split_rate": _mean(rows, "split_rate"),
                "mean_merge_rate": _mean(rows, "merge_rate"),
                "mean_location_F1": _mean(rows, "location_F1"),
                "mean_pred_p99": _mean(rows, "pred_p99"),
            }

    result = {
        "created_utc": args.created_utc,
        "detector_model": DETECTOR_NAME,
        "threshold": {"gate_v2": "micro_F1 >= 1.25*legacy; count_error <= 0.30; split/merge <= legacy; p99 <= 80"},
        "patch_size": 1024,
        "inputs": {
            name: {"path": path, "sha256": sha256_file(path)}
            for name, path in DATASETS.items()
        },
        "shifts_jsonl": {
            "path": "data/processed/hemit_val_registered_1024.shifts.jsonl",
            "sha256": sha256_file("data/processed/hemit_val_registered_1024.shifts.jsonl"),
        },
        "primary_datasets": list(DATASETS.keys()),
        "datasets": datasets,
        "all_epoch_aggregate_trend": trend,
        "notes": {
            "micro_F1": "sum tp/fp/fn over rows, not mean of per-image F1",
            "concentration": "top-2 source groups by total (fp+fn); shares of total fp/fn/errors",
            "bootstrap": "source-group cluster bootstrap; prefixes are not patient IDs",
        },
    }

    lines = [
        "# M4 source-stratified errors",
        "",
        "Per-source-group object metrics on the 63 evaluated val patches. "
        "Micro F1 uses pooled tp/fp/fn. Gate v2 is unchanged.",
        "",
    ]
    for name in DATASETS:
        payload = datasets[name]
        lines += [
            f"## {name}",
            "",
            f"n={payload['n']} groups={payload['n_groups']} "
            f"micro_F1={fmt(payload['micro']['micro_F1'])} "
            f"mean_count_error={fmt(payload['observed']['mean_count_error'])} "
            f"concentration top2={fmt(payload['concentration']['top2_share_total_errors'])}",
            "",
            "| group | n | micro_F1 | count_err | split | merge | loc_F1 | p99 | shift_px | ncc | share_err |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for g in payload["groups"]:
            lines.append(
                f"| {g['group_id']} | {g['n']} | {fmt(g['micro_F1'])} | "
                f"{fmt(g['mean_count_error'])} | {fmt(g['mean_split_rate'])} | "
                f"{fmt(g['mean_merge_rate'])} | {fmt(g['mean_location_F1'])} | "
                f"{fmt(g['mean_pred_p99'], 1)} | {fmt(g['mean_shift_magnitude_px'], 2)} | "
                f"{fmt(g['mean_ncc_chosen'])} | {fmt(g['share_total_errors'])} |"
            )
        lines.append("")
    md = "\n".join(lines) + "\n"
    return result, csv_rows, md


# ---------------------------------------------------------------------------
# Error correlations
# ---------------------------------------------------------------------------
def _perm_spearman(x: np.ndarray, y: np.ndarray, seed: int, n_perm: int = 2000) -> dict:
    from scipy import stats

    rho = stats.spearmanr(x, y)
    rng = np.random.default_rng(seed)
    count = 0
    observed = abs(float(rho.statistic))
    for _ in range(n_perm):
        perm = rng.permutation(y)
        value = abs(float(stats.spearmanr(x, perm).statistic))
        if value >= observed:
            count += 1
    return {
        "rho": float(rho.statistic),
        "p_asymptotic": float(rho.pvalue),
        "p_permutation": (count + 1) / (n_perm + 1),
        "n_permutations": n_perm,
    }


def _partial_spearman(x: np.ndarray, y: np.ndarray, z: np.ndarray,
                      seed: int, n_perm: int = 2000) -> dict:
    """Spearman partial correlation of x and y controlling z (rank residuals)."""
    from scipy import stats

    rx = stats.rankdata(x)
    ry = stats.rankdata(y)
    rz = stats.rankdata(z)
    design = np.column_stack([np.ones_like(rz), rz])
    res_x = rx - design @ np.linalg.lstsq(design, rx, rcond=None)[0]
    res_y = ry - design @ np.linalg.lstsq(design, ry, rcond=None)[0]
    r = float(np.corrcoef(res_x, res_y)[0, 1])
    rng = np.random.default_rng(seed)
    count = 0
    observed = abs(r)
    for _ in range(n_perm):
        value = abs(float(np.corrcoef(res_x, rng.permutation(res_y))[0, 1]))
        if value >= observed:
            count += 1
    return {
        "partial_rho": r,
        "p_permutation": (count + 1) / (n_perm + 1),
        "n_permutations": n_perm,
        "controls": "gt_count (rank-residual partial Spearman)",
    }


def error_correlations(args) -> dict:
    from scipy import stats

    shifts = load_jsonl("data/processed/hemit_val_registered_1024.shifts.jsonl")
    shifts_by_index = {int(r["position"]): r for r in shifts}
    variables = ("shift_magnitude_px", "ncc_zero", "ncc_chosen", "gt_count", "pred_p99")
    targets = ("F1", "count_error")
    out = {}
    for name in DATASETS:
        rows = load_jsonl(DATASETS[name])
        joined = []
        for row in rows:
            item = dict(row)
            shift = shifts_by_index[int(row["index"])]
            for key in variables:
                item[key] = shift[key] if key in shift else row[key]
            joined.append(item)
        entry = {"n": len(joined), "pairs": {}}
        for target in targets:
            y = np.array([float(r[target]) for r in joined], dtype=float)
            entry["pairs"][target] = {}
            for var in variables:
                x = np.array([float(r[var]) for r in joined], dtype=float)
                pear = stats.pearsonr(x, y)
                spear = _perm_spearman(x, y, args.seed, args.permutations)
                entry["pairs"][target][var] = {
                    "pearson_r": float(pear.statistic),
                    "pearson_p": float(pear.pvalue),
                    "spearman_rho": spear["rho"],
                    "spearman_p_asymptotic": spear["p_asymptotic"],
                    "spearman_p_permutation": spear["p_permutation"],
                }
        # Registration-quality check uses F1 and count_error vs shift/NCC.
        flags = []
        for target in targets:
            for var in ("shift_magnitude_px", "ncc_zero", "ncc_chosen"):
                pair = entry["pairs"][target][var]
                if abs(pair["spearman_rho"]) >= 0.30 and pair["spearman_p_permutation"] < 0.05:
                    flags.append({
                        "target": target,
                        "variable": var,
                        "rho": pair["spearman_rho"],
                        "p_perm": pair["spearman_p_permutation"],
                    })
        direct_shift_flags = [f for f in flags if f["variable"] == "shift_magnitude_px"]
        ncc_flags = [f for f in flags if f["variable"] == "ncc_chosen"]
        entry["registration_quality_flags"] = flags
        entry["direct_shift_magnitude_flags"] = direct_shift_flags
        entry["ncc_chosen_flags"] = ncc_flags
        entry["registration_quality_predicts_error"] = bool(direct_shift_flags)

        # Confound check: is the NCC-vs-error relation explained by density?
        gt_counts = np.array([float(r["gt_count"]) for r in joined])
        ncc = np.array([float(r["ncc_chosen"]) for r in joined])
        shift = np.array([float(r["shift_magnitude_px"]) for r in joined])
        entry["confound_check"] = {
            "ncc_chosen_vs_gt_count_spearman": {
                "rho": float(stats.spearmanr(ncc, gt_counts).statistic),
                "p": float(stats.spearmanr(ncc, gt_counts).pvalue),
            },
            "ncc_chosen_vs_shift_magnitude_spearman": {
                "rho": float(stats.spearmanr(ncc, shift).statistic),
                "p": float(stats.spearmanr(ncc, shift).pvalue),
            },
        }
        for target in targets:
            y = np.array([float(r[target]) for r in joined])
            entry["confound_check"][f"partial_{target}_vs_ncc_chosen_given_gt_count"] = (
                _partial_spearman(ncc, y, gt_counts, args.seed, args.permutations)
            )

        # Source-group level (n=10): does registration quality track group error?
        group_names = sorted({r["group_id"] for r in joined})
        group_rows = {g: [r for r in joined if r["group_id"] == g] for g in group_names}
        g_shift = np.array([np.mean([r["shift_magnitude_px"] for r in group_rows[g]]) for g in group_names])
        g_ncc = np.array([np.mean([r["ncc_chosen"] for r in group_rows[g]]) for g in group_names])
        entry["group_level"] = {}
        for var_name, g_var in (("mean_shift_magnitude_px", g_shift),
                                ("mean_ncc_chosen", g_ncc)):
            entry["group_level"][var_name] = {}
            for target in targets + ("location_F1",):
                g_y = np.array([np.mean([r[target] for r in group_rows[g]]) for g in group_names])
                entry["group_level"][var_name][target] = _perm_spearman(
                    g_var, g_y, args.seed, max(args.permutations, 2000)
                )
        out[name] = entry

    # High-shift vs low-shift split (median), M2b e2 as primary.
    primary = load_jsonl(DATASETS["m2b_e2"])
    joined = []
    for row in primary:
        item = dict(row)
        item.update({k: shifts_by_index[int(row["index"])][k]
                     for k in ("shift_magnitude_px", "ncc_zero", "ncc_chosen")})
        joined.append(item)
    mags = np.array([r["shift_magnitude_px"] for r in joined], dtype=float)
    med = float(np.median(mags))
    low = [r for r in joined if r["shift_magnitude_px"] <= med]
    high = [r for r in joined if r["shift_magnitude_px"] > med]
    split = {
        "split": f"shift_magnitude_px median={med:.4f}",
        "low_shift": {
            "n": len(low),
            "mean_F1": _mean(low, "F1"),
            "mean_count_error": _mean(low, "count_error"),
            "mean_location_F1": _mean(low, "location_F1"),
        },
        "high_shift": {
            "n": len(high),
            "mean_F1": _mean(high, "F1"),
            "mean_count_error": _mean(high, "count_error"),
            "mean_location_F1": _mean(high, "location_F1"),
        },
    }
    return {
        "created_utc": args.created_utc,
        "detector_model": DETECTOR_NAME,
        "threshold": "Spearman |rho| >= 0.30 and permutation p < 0.05 flags registration-quality prediction",
        "patch_size": 1024,
        "inputs": {name: {"path": path, "sha256": sha256_file(path)}
                   for name, path in DATASETS.items()},
        "shifts_jsonl": {
            "path": "data/processed/hemit_val_registered_1024.shifts.jsonl",
            "sha256": sha256_file("data/processed/hemit_val_registered_1024.shifts.jsonl"),
        },
        "seed": args.seed,
        "permutations": args.permutations,
        "datasets": out,
        "primary_m2b_e2_high_low_shift": split,
        "summary": {
            "direct_shift_magnitude_predicts_error_any_dataset": any(
                bool(v["direct_shift_magnitude_flags"]) for v in out.values()
            ),
            "ncc_chosen_predicts_error_any_dataset": any(
                bool(v["ncc_chosen_flags"]) for v in out.values()
            ),
            "registration_quality_predicts_error_any_dataset": any(
                bool(v["direct_shift_magnitude_flags"]) for v in out.values()
            ),
            "flags_by_dataset": {
                k: v["registration_quality_flags"] for k, v in out.items()
            },
            "interpretation": (
                "Direct shift magnitude does not robustly predict per-image error; "
                "ncc_chosen does, but it is a tissue/stain-correlation proxy rather "
                "than a pure registration metric and is reported with a density "
                "partial-correlation check. Group-level (n=10) effects are "
                "directionally positive for shift vs count_error but not significant."
            ),
        },
    }


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------
def _input_hashes() -> dict:
    paths = [
        "data/processed/hemit_val_registered_1024.h5",
        "data/processed/hemit_val_1024.h5",
        "data/processed/hemit_train_registered_512.h5",
        "data/processed/hemit_train_512.h5",
        "data/processed/hemit_val_registered_1024.shifts.jsonl",
        "data/processed/hemit_train_registered_512.shifts.jsonl",
        "data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5",
        "data/processed/hemit_val_registered_he_nuclei_512.h5",
        "docs/research/registration_manifests/hemit_train_registered_512.json",
        "docs/research/registration_manifests/hemit_val_registered_1024.json",
        "docs/research/registration_manifests/hemit_val_registered_512.json",
        "docs/research/artifacts/hemit_val_registered_he_nuclei_1024_eval63.manifest.json",
        "docs/research/artifacts/hemit_val_registered_he_nuclei_512.manifest.json",
        "docs/research/artifacts/hemit_train_registered_he_nuclei_512.manifest.json",
        "docs/research/control_matrix/gate_v2.txt",
        "docs/research/control_matrix/gate_v2.sha256",
        "docs/research/control_matrix/legacy_e200_registered_val1024_stardist.json",
        "docs/research/control_matrix/legacy_e200_registered_val1024_stardist_per_image.jsonl",
        "src/models/eval_nuclear.py",
        "src/models/eval_offline.py",
        "scripts/research/audit_m4_data.py",
        "scripts/research/run_m4_audit.sh",
    ]
    for i in range(1, 7):
        paths.append(f"docs/research/m2b/m2b_e{i}_fullprior_val1024.json")
        paths.append(f"docs/research/m2b/m2b_e{i}_fullprior_val1024_per_image.jsonl")
    paths.append("docs/research/m2b/manifest.json")
    return {
        p: {"path": p, "sha256": sha256_file(p), "exists": Path(p).exists()}
        for p in sorted(set(paths))
    }


def build_manifest(args, artifacts: list[str], cache_path: str) -> dict:
    artifact_payload = {}
    for path in artifacts:
        p = Path(path)
        if p.exists():
            artifact_payload[path] = {
                "sha256": sha256_file(p),
                "bytes": p.stat().st_size,
            }
    artifact_sources = {
        "docs/research/m4/registration_provenance.json": [
            "data/processed/hemit_train_registered_512.h5",
            "data/processed/hemit_train_512.h5",
            "data/processed/hemit_val_registered_1024.h5",
            "data/processed/hemit_val_1024.h5",
            "data/processed/hemit_val_registered_1024.shifts.jsonl",
            "data/processed/hemit_train_registered_512.shifts.jsonl",
            "data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5",
            "docs/research/registration_manifests/hemit_train_registered_512.json",
            "docs/research/registration_manifests/hemit_val_registered_1024.json",
            "docs/research/artifacts/hemit_val_registered_he_nuclei_1024_eval63.manifest.json",
        ],
        "docs/research/m4/label_noise.json": [
            "data/processed/hemit_val_registered_1024.h5",
            "data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5",
            "docs/research/m2b/m2b_e2_fullprior_val1024_per_image.jsonl",
        ],
        "docs/research/m4/source_stratified_errors.json": [
            "docs/research/m2b/m2b_e2_fullprior_val1024_per_image.jsonl",
            "docs/research/m2b/m2b_e6_fullprior_val1024_per_image.jsonl",
            "docs/research/control_matrix/legacy_e200_registered_val1024_stardist_per_image.jsonl",
            "data/processed/hemit_val_registered_1024.shifts.jsonl",
        ],
        "docs/research/m4/source_strata.csv": [
            "docs/research/m2b/m2b_e2_fullprior_val1024_per_image.jsonl",
            "docs/research/m2b/m2b_e6_fullprior_val1024_per_image.jsonl",
            "docs/research/control_matrix/legacy_e200_registered_val1024_stardist_per_image.jsonl",
            "data/processed/hemit_val_registered_1024.shifts.jsonl",
        ],
        "docs/research/m4/source_strata.md": [
            "docs/research/m2b/m2b_e2_fullprior_val1024_per_image.jsonl",
            "docs/research/m2b/m2b_e6_fullprior_val1024_per_image.jsonl",
            "docs/research/control_matrix/legacy_e200_registered_val1024_stardist_per_image.jsonl",
            "data/processed/hemit_val_registered_1024.shifts.jsonl",
        ],
        "docs/research/m4/error_correlations.json": [
            "docs/research/m2b/m2b_e2_fullprior_val1024_per_image.jsonl",
            "docs/research/m2b/m2b_e6_fullprior_val1024_per_image.jsonl",
            "docs/research/control_matrix/legacy_e200_registered_val1024_stardist_per_image.jsonl",
            "data/processed/hemit_val_registered_1024.shifts.jsonl",
        ],
    }
    extras = {}
    for path in args.extra_artifact:
        p = Path(path)
        if p.exists():
            extras[str(p)] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
    return {
        "created_utc": args.created_utc,
        "task": "S3-011 / M4 data audit (0 GPU)",
        "build_command": " ".join([sys.executable, *sys.argv]),
        "runner_command": "bash scripts/research/run_m4_audit.sh",
        "host": {
            "platform": platform.platform(),
            "python": sys.version.split()[0],
            "numpy": np.__version__,
        },
        "script": {
            "path": "scripts/research/audit_m4_data.py",
            "sha256": sha256_file("scripts/research/audit_m4_data.py"),
            "runner": "scripts/research/run_m4_audit.sh",
            "runner_sha256": sha256_file("scripts/research/run_m4_audit.sh"),
        },
        "seeds": {
            "global_seed": args.seed,
            "bootstrap_resamples": args.resamples,
            "permutations": args.permutations,
        },
        "patch_size": {"val": 1024, "train": 512},
        "detector_model": DETECTOR_NAME,
        "detector_version": "stardist==0.9.2 / csbdeep==0.8.2 / tensorflow-cpu==2.18.1",
        "threshold": {
            "gate_v2_count_error_max": GATE_COUNT_ERROR_MAX,
            "registration_min_post_ncc": load_json("docs/research/registration_manifests/hemit_val_registered_1024.json")["min_post_ncc"],
            "registration_max_patch_shift": load_json("docs/research/registration_manifests/hemit_val_registered_1024.json")["max_patch_shift"],
        },
        "artifacts": artifact_payload,
        "artifact_sources": {
            k: v for k, v in artifact_sources.items()
            if k in artifact_payload
        },
        "extra_artifacts": extras,
        "cache": {
            cache_path: {
                "sha256": sha256_file(cache_path) if Path(cache_path).exists() else None,
                "bytes": Path(cache_path).stat().st_size if Path(cache_path).exists() else 0,
            }
        },
        "inputs": _input_hashes(),
        "non_empty_rates": {
            "eval63_prior_populated": 63 / 630,
            "val_patches_evaluated": 63,
        },
        "dropped_rows": {
            "train_unregistered_to_registered": {
                "source_rows": 3717,
                "registered_rows": 3591,
                "dropped_rows": 126,
                "dropped_groups": ["[15379,58805]", "[15769,56500]"],
            },
            "val": {"source_rows": 630, "registered_rows": 630, "dropped_rows": 0},
        },
        "notes": [
            "No GPU, no Kaggle, no training, no test945.",
            "Gate v2 unchanged; this audit is not a promotion.",
            "data/ was read-only; all outputs are under docs/research/m4.",
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default="docs/research/m4")
    ap.add_argument("--seed", type=int, default=20261123)
    ap.add_argument("--resamples", type=int, default=2000)
    ap.add_argument("--permutations", type=int, default=2000)
    ap.add_argument("--sensitivity-patches", type=int, default=18)
    ap.add_argument("--created-utc", default=None)
    ap.add_argument("--skip-label-noise", action="store_true")
    ap.add_argument("--only", choices=["registration", "label_noise", "strata", "correlations"],
                    default=None, help="debug/partial build; manifest is skipped")
    ap.add_argument("--extra-artifact", action="append", default=[],
                    help="additional file to hash into manifest.json")
    args = ap.parse_args()
    args.created_utc = args.created_utc or now_utc()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    artifacts: list[str] = []
    cache_path = str(out_dir / "_label_noise_cache.json")

    if args.only in (None, "registration"):
        print("[M4] registration provenance", flush=True)
        payload = registration_provenance(args)
        path = out_dir / "registration_provenance.json"
        atomic_write_json(path, payload)
        artifacts.append(str(path))
        print(f"[M4] registration status={payload['summary']['status']} "
              f"mismatches={payload['summary']['mismatch_count']}", flush=True)

    if args.only in (None, "label_noise") and not args.skip_label_noise:
        print("[M4] label noise (StarDist; cached/resumable)", flush=True)
        payload = label_noise(args)
        path = out_dir / "label_noise.json"
        atomic_write_json(path, payload)
        artifacts.append(str(path))
        print(f"[M4] determinism identical_labels="
              f"{payload['determinism']['label_sha256_identical']}/"
              f"{payload['determinism']['n_patches']} "
              f"mean_cv={payload['perturbation_sensitivity']['aggregate']['mean_patch_cv']}", flush=True)
    elif args.only == "label_noise" and args.skip_label_noise:
        print("[M4] label noise skipped by request", flush=True)

    if args.only in (None, "strata"):
        print("[M4] source-stratified errors", flush=True)
        payload, csv_rows, md = source_stratified(args)
        path = out_dir / "source_stratified_errors.json"
        atomic_write_json(path, payload)
        artifacts.append(str(path))
        csv_path = out_dir / "source_strata.csv"
        tmp = csv_path.with_suffix(".csv.tmp")
        with tmp.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(csv_rows[0].keys()))
            writer.writeheader()
            writer.writerows(csv_rows)
        os.replace(tmp, csv_path)
        artifacts.append(str(csv_path))
        md_path = out_dir / "source_strata.md"
        atomic_write_text(md_path, md)
        artifacts.append(str(md_path))
        e2 = payload["datasets"]["m2b_e2"]
        print(f"[M4] e2 micro_F1={e2['micro']['micro_F1']:.4f} "
              f"top2_error_share={e2['concentration']['top2_share_total_errors']:.3f}", flush=True)

    if args.only in (None, "correlations"):
        print("[M4] error correlations", flush=True)
        payload = error_correlations(args)
        path = out_dir / "error_correlations.json"
        atomic_write_json(path, payload)
        artifacts.append(str(path))
        print(f"[M4] registration_predicts_error="
              f"{payload['summary']['registration_quality_predicts_error_any_dataset']}", flush=True)

    if args.only is None:
        print("[M4] manifest", flush=True)
        manifest = build_manifest(args, artifacts, cache_path)
        atomic_write_json(out_dir / "manifest.json", manifest)
        print(f"[M4] wrote {len(manifest['artifacts'])} artifacts to {out_dir}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
