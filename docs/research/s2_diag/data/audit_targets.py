#!/usr/bin/env python3
"""S3-015: read-only training-target versus cached eval-GT audit.

No model/weights are imported or loaded. DAPI is read only as mihc[..., 2].
The current target function is extracted by AST so importing src does not import
PyTorch. Outputs are confined to docs/research/s2_diag/data/.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import sys
import time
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

ROOT = Path(__file__).resolve().parents[4]
OUT_DIR = ROOT / "docs/research/s2_diag/data"
EVAL_INDICES = list(range(0, 630, 10))
TRAIN_H5 = "data/processed/hemit_train_registered_512.h5"
VAL_H5 = "data/processed/hemit_val_registered_1024.h5"
FLUO_DIR = Path("/home/bikash/.keras/models/StarDist2D/2D_versatile_fluo/2D_versatile_fluo")

INPUT_PATHS = [
    TRAIN_H5,
    "data/processed/hemit_train_registered_he_nuclei_512.h5",
    VAL_H5,
    "data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5",
    "docs/research/registration_manifests/hemit_train_registered_512.json",
    "docs/research/registration_manifests/hemit_val_registered_1024.json",
    "docs/research/artifacts/hemit_train_registered_he_nuclei_512.manifest.json",
    "docs/research/artifacts/hemit_val_registered_he_nuclei_1024_eval63.manifest.json",
    "docs/research/m4/label_noise.json",
    "docs/research/m4/_label_noise_cache.json",
    "docs/research/m4/registration_provenance.json",
    "docs/research/m2b/m2b_e6_fullprior_val1024.json",
    "docs/research/m2b/m2b_e6_fullprior_val1024_per_image.jsonl",
    "docs/research/m2c/m2c_e4_fullprior_val1024.json",
    "src/models/datasets.py",
    "src/models/eval_nuclear.py",
    "scripts/data/pack_hemit.py",
    "scripts/data/register_hemit_h5.py",
    "configs/hemit_dapi_softprior_512.yaml",
    "configs/hemit_dapi_m2b_sep_512.yaml",
    "configs/hemit_dapi_m2c_count_512.yaml",
    "docs/research/s2_diag/data/audit_targets.py",
]


def resolve(path: str) -> Path:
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
    with resolve(str(path)).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: str):
    return json.loads(resolve(path).read_text())


def load_jsonl(path: str):
    return [json.loads(line) for line in resolve(path).read_text().splitlines() if line.strip()]


def atomic_json(path: Path, payload) -> None:
    if OUT_DIR not in path.parents:
        raise RuntimeError(f"refusing output outside {OUT_DIR}: {path}")
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n")
    os.replace(tmp, path)


def rss_mb() -> float:
    with open("/proc/self/status") as handle:
        for line in handle:
            if line.startswith("VmRSS:"):
                return float(line.split()[1]) / 1024.0
    return 0.0


class MemoryGuard:
    def __init__(self):
        self.maximum = rss_mb()

    def check(self):
        current = rss_mb()
        self.maximum = max(self.maximum, current)
        # Leave headroom below the requested 768 MB operating ceiling; one row's
        # bounded arrays cannot approach the 1 GB hard-stop threshold.
        if current >= 768.0:
            raise MemoryError(f"RSS {current:.1f} MB reached 768 MB operating ceiling")
        if current >= 1024.0:
            raise MemoryError(f"RSS {current:.1f} MB reached 1 GB hard stop")


def target_function():
    """Extract the exact current function without importing src/PyTorch."""
    path = resolve("src/models/datasets.py")
    tree = ast.parse(path.read_text(), filename=str(path))
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "nuclei_aux_targets"]
    if len(nodes) != 1:
        raise RuntimeError("expected exactly one nuclei_aux_targets definition")
    module = ast.Module(body=nodes, type_ignores=[])
    ast.fix_missing_locations(module)
    namespace = {
        "np": np,
        "ndi": ndi,
        "peak_local_max": peak_local_max,
        "threshold_otsu": threshold_otsu,
        "watershed": watershed,
    }
    exec(compile(module, str(path), "exec"), namespace)
    return namespace["nuclei_aux_targets"]


def threshold_for(arr: np.ndarray) -> float:
    x = arr.astype(np.float32)
    if x.max() > 1.0:
        x = x / 255.0
    try:
        value = float(threshold_otsu(x))
    except Exception:
        value = float(x.mean() + x.std())
    if not np.isfinite(value) or value <= 0:
        value = float(x.mean() + 0.5 * x.std())
    return value


def one_target(dapi: np.ndarray, split: str, index: int, fn, guard: MemoryGuard) -> dict:
    # Authoritative channel: never read the cached dapi dataset.
    arr = np.asarray(dapi)
    if arr.ndim != 2 or arr.dtype != np.uint8:
        raise RuntimeError(f"unexpected DAPI shape/dtype at {split}:{index}: {arr.shape}/{arr.dtype}")
    fg, centre, boundary, separation = fn(
        arr, centre_sigma=2.5, peak_min_distance=3, fg_thresh=None,
        return_separation=True,
    )
    n_px = int(arr.size)
    fg_n = int(np.count_nonzero(fg))
    centre_count = int(np.count_nonzero(centre == 1.0))
    # Exact centre count is the watershed marker/object count in this function.
    cc_count = int(cc_label(fg > 0, connectivity=2).max()) if fg_n else 0
    record = {
        "split": split,
        "index": int(index),
        "height": int(arr.shape[0]),
        "width": int(arr.shape[1]),
        "otsu_threshold_0to1": threshold_for(arr),
        "fg_pixels": fg_n,
        "fg_fraction": fg_n / n_px,
        "centre_count": centre_count,
        "centre_density_per_million_px": centre_count * 1e6 / n_px,
        "centre_support_fraction_ge_0p5": float(np.count_nonzero(centre >= 0.5) / n_px),
        "fg_connected_components_8conn": cc_count,
        "boundary_pixels": int(np.count_nonzero(boundary)),
        "boundary_fraction": float(np.count_nonzero(boundary) / n_px),
        "separation_pixels": int(np.count_nonzero(separation)),
        "separation_fraction": float(np.count_nonzero(separation) / n_px),
    }
    guard.check()
    return record


def read_progress(path: Path) -> dict[tuple[str, int], dict]:
    records = {}
    if not path.exists():
        return records
    with path.open() as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                # Only a final partially written line is resumable-discardable.
                if line.strip():
                    print(f"[RESUME] ignore invalid progress line {line_number}", flush=True)
                continue
            records[(row["split"], int(row["index"]))] = row
    return records


def append_progress(handle, row: dict) -> None:
    handle.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
    handle.flush()


def values(records: list[dict], key: str) -> np.ndarray:
    return np.asarray([float(r[key]) for r in records], dtype=np.float64)


def distribution(records: list[dict], key: str) -> dict:
    x = values(records, key)
    return {
        "mean": float(x.mean()),
        "median": float(np.median(x)),
        "p90": float(np.percentile(x, 90)),
        "min": float(x.min()),
        "max": float(x.max()),
        "sum": float(x.sum()),
    }


def summarize(records: list[dict]) -> dict:
    if not records:
        raise RuntimeError("cannot summarize zero records")
    n = len(records)
    return {
        "n": n,
        "patch_shape": sorted({(r["height"], r["width"]) for r in records}),
        "otsu_threshold_0to1": distribution(records, "otsu_threshold_0to1"),
        "fg_fraction": distribution(records, "fg_fraction"),
        "centre_count": distribution(records, "centre_count"),
        "centre_density_per_million_px": distribution(records, "centre_density_per_million_px"),
        "centre_support_fraction_ge_0p5": distribution(records, "centre_support_fraction_ge_0p5"),
        "fg_connected_components_8conn": distribution(records, "fg_connected_components_8conn"),
        "boundary_fraction": distribution(records, "boundary_fraction"),
        "separation_fraction": distribution(records, "separation_fraction"),
        "non_empty": {
            "fg": int(sum(r["fg_pixels"] > 0 for r in records)),
            "fg_rate": float(sum(r["fg_pixels"] > 0 for r in records) / n),
            "centre": int(sum(r["centre_count"] > 0 for r in records)),
            "centre_rate": float(sum(r["centre_count"] > 0 for r in records) / n),
            "boundary": int(sum(r["boundary_pixels"] > 0 for r in records)),
            "boundary_rate": float(sum(r["boundary_pixels"] > 0 for r in records) / n),
            "separation": int(sum(r["separation_pixels"] > 0 for r in records)),
            "separation_rate": float(sum(r["separation_pixels"] > 0 for r in records) / n),
        },
    }


def paired_eval_summary(records: list[dict], gt_rows: list[dict]) -> dict:
    gt = {int(r["index"]): r for r in gt_rows}
    if sorted(gt) != EVAL_INDICES or sorted(int(r["index"]) for r in records) != EVAL_INDICES:
        raise RuntimeError("eval63 rows are not exactly 0,10,...,620")
    joined = []
    for target in sorted(records, key=lambda r: r["index"]):
        truth = gt[int(target["index"])]
        gt_count = int(truth["gt_count"])
        target_count = int(target["centre_count"])
        joined.append({
            "index": int(target["index"]),
            "gt_count": gt_count,
            "target_centre_count": target_count,
            "count_ratio_target_over_gt": target_count / gt_count if gt_count else None,
            "count_abs_error": abs(target_count - gt_count),
            "count_abs_error_over_gt": abs(target_count - gt_count) / gt_count if gt_count else None,
            "signed_count_error_over_gt": (target_count - gt_count) / gt_count if gt_count else None,
            "gt_fg_fraction": float(truth["gt_fg_fraction"]),
            "target_fg_fraction": float(target["fg_fraction"]),
            "fg_ratio_target_over_gt": float(target["fg_fraction"] / truth["gt_fg_fraction"]) if truth["gt_fg_fraction"] else None,
            "fg_signed_difference": float(target["fg_fraction"] - truth["gt_fg_fraction"]),
            "target_boundary_fraction": float(target["boundary_fraction"]),
            "target_separation_fraction": float(target["separation_fraction"]),
        })
    t = np.asarray([r["target_centre_count"] for r in joined], dtype=float)
    g = np.asarray([r["gt_count"] for r in joined], dtype=float)
    tf = np.asarray([r["target_fg_fraction"] for r in joined], dtype=float)
    gf = np.asarray([r["gt_fg_fraction"] for r in joined], dtype=float)
    count_err = np.abs(t - g) / g
    fg_ratio = tf / gf
    return {
        "n": len(joined),
        "same_dapi_same_1024_scale": True,
        "target_count_total": int(t.sum()),
        "gt_count_total": int(g.sum()),
        "target_count_mean": float(t.mean()),
        "gt_count_mean": float(g.mean()),
        "total_count_ratio_target_over_gt": float(t.sum() / g.sum()),
        "mean_patch_count_ratio_target_over_gt": float(np.mean(t / g)),
        "median_patch_count_ratio_target_over_gt": float(np.median(t / g)),
        "mean_count_abs_error": float(np.mean(np.abs(t - g))),
        "mean_count_abs_error_over_gt": float(count_err.mean()),
        "median_count_abs_error_over_gt": float(np.median(count_err)),
        "max_count_abs_error_over_gt": float(count_err.max()),
        "patches_count_error_over_0p30": int((count_err > 0.30).sum()),
        "patches_count_error_over_0p30_rate": float((count_err > 0.30).mean()),
        "mean_signed_count_error_over_gt": float(np.mean((t - g) / g)),
        "count_pearson": float(stats.pearsonr(t, g).statistic),
        "count_spearman": float(stats.spearmanr(t, g).statistic),
        "target_fg_fraction_mean": float(tf.mean()),
        "gt_fg_fraction_mean": float(gf.mean()),
        "mean_fg_ratio_target_over_gt": float(fg_ratio.mean()),
        "median_fg_ratio_target_over_gt": float(np.median(fg_ratio)),
        "mean_fg_signed_difference": float(np.mean(tf - gf)),
        "mean_abs_fg_difference": float(np.mean(np.abs(tf - gf))),
        "fg_pearson": float(stats.pearsonr(tf, gf).statistic),
        "fg_spearman": float(stats.spearmanr(tf, gf).statistic),
        "target_boundary_fraction_mean": float(np.mean([r["target_boundary_fraction"] for r in joined])),
        "target_separation_fraction_mean": float(np.mean([r["target_separation_fraction"] for r in joined])),
        "direct_mask_dice_iou": "UNKNOWN: cached eval GT persists count/foreground statistics and label hashes, not label maps; model rerun was prohibited",
        "per_patch": joined,
    }


def h5_schema(path: str, dataset: str) -> dict:
    with h5py.File(resolve(path), "r") as handle:
        ds = handle[dataset]
        return {
            "rows": int(ds.shape[0]),
            "shape": list(ds.shape),
            "dtype": str(ds.dtype),
            "dapi_channel_attr": int(handle.attrs["dapi_channel"]) if "dapi_channel" in handle.attrs else None,
            "channel_order_attr": str(handle.attrs.get("channel_order", "UNKNOWN")),
            "patch_size_attr": int(handle.attrs.get("patch_size", handle.attrs.get("patch", -1))),
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="docs/research/s2_diag/data/manifest.json")
    parser.add_argument("--progress", default="docs/research/s2_diag/data/target_stats_progress.jsonl")
    parser.add_argument("--created-utc", required=True)
    args = parser.parse_args()
    out = resolve(args.out)
    progress = resolve(args.progress)
    if OUT_DIR not in out.parents or OUT_DIR not in progress.parents:
        raise RuntimeError("all outputs must be under docs/research/s2_diag/data")

    guard = MemoryGuard()
    fn = target_function()
    records = read_progress(progress)
    print(f"[RESUME] {len(records)} target rows already complete", flush=True)

    with h5py.File(resolve(TRAIN_H5), "r") as train, h5py.File(resolve(VAL_H5), "r") as val, progress.open("a") as sink:
        if train["mihc"].shape[0] != 3591:
            raise RuntimeError(f"registered train must have 3591 rows, got {train['mihc'].shape[0]}")
        for index in range(3591):
            key = ("train512", index)
            if key not in records:
                row = one_target(train["mihc"][index, ..., 2], "train512", index, fn, guard)
                records[key] = row
                append_progress(sink, row)
            if (index + 1) % 250 == 0:
                print(f"[TRAIN] {index + 1}/3591 maxRSS={guard.maximum:.1f}MB", flush=True)
        for index in EVAL_INDICES:
            key = ("eval1024", index)
            if key not in records:
                row = one_target(val["mihc"][index, ..., 2], "eval1024", index, fn, guard)
                records[key] = row
                append_progress(sink, row)
            print(f"[EVAL] index={index} maxRSS={guard.maximum:.1f}MB", flush=True)

    train_records = [records[("train512", i)] for i in range(3591)]
    eval_records = [records[("eval1024", i)] for i in EVAL_INDICES]
    noise = load_json("docs/research/m4/label_noise.json")
    gt_rows = noise["detector_disagreement"]["per_patch"]
    cache = load_json("docs/research/m4/_label_noise_cache.json")
    m2b = load_json("docs/research/m2b/m2b_e6_fullprior_val1024.json")
    m2b_rows = load_jsonl("docs/research/m2b/m2b_e6_fullprior_val1024_per_image.jsonl")
    m2c = load_json("docs/research/m2c/m2c_e4_fullprior_val1024.json")

    gt_by_index = {int(r["index"]): r for r in gt_rows}
    m2b_by_index = {int(r["index"]): r for r in m2b_rows}
    cache_base_consistent = all(
        int(cache["runs"][f"base|{i}"]["count"]) == int(gt_by_index[i]["gt_count"]) == int(m2b_by_index[i]["gt_count"])
        and cache["runs"][f"base|{i}"]["label_sha256"] == cache["runs"][f"base_repeat|{i}"]["label_sha256"]
        for i in EVAL_INDICES
    )
    train_schema = h5_schema(TRAIN_H5, "mihc")
    train_prior_schema = h5_schema("data/processed/hemit_train_registered_he_nuclei_512.h5", "he_nuclei")
    val_schema = h5_schema(VAL_H5, "mihc")
    eval_prior_schema = h5_schema("data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5", "he_nuclei")
    # Prior/mask H5s fail closed unless rows and HxW are aligned 1:1 to source.
    for source_name, source, prior_name, prior in (
        (TRAIN_H5, train_schema, "train_he_nuclei", train_prior_schema),
        (VAL_H5, val_schema, "val_eval63_he_nuclei", eval_prior_schema),
    ):
        if source["rows"] != prior["rows"] or source["shape"][1:3] != prior["shape"][1:3]:
            raise RuntimeError(
                f"row/shape mismatch: {source_name} {source['shape']} versus "
                f"{prior_name} {prior['shape']}"
            )
    if train_schema["dapi_channel_attr"] != 2 or val_schema["dapi_channel_attr"] != 2:
        raise RuntimeError("DAPI channel attribute is not ch2")
    registration = load_json("docs/research/registration_manifests/hemit_train_registered_512.json")
    train_prior_manifest = load_json("docs/research/artifacts/hemit_train_registered_he_nuclei_512.manifest.json")
    eval_prior_manifest = load_json("docs/research/artifacts/hemit_val_registered_he_nuclei_1024_eval63.manifest.json")

    threshold_path = FLUO_DIR / "thresholds.json"
    config_path = FLUO_DIR / "config.json"
    fluo_thresholds = json.loads(threshold_path.read_text())
    fluo_config = json.loads(config_path.read_text())
    external_inputs = {}
    for path in (threshold_path, config_path):
        external_inputs[str(path)] = {"path": str(path), "sha256": sha256_file(path)}
    inputs = {path: {"path": path, "sha256": sha256_file(path)} for path in INPUT_PATHS}
    inputs.update(external_inputs)

    eval_comparison = paired_eval_summary(eval_records, gt_rows)
    payload = {
        "task": "S3-015",
        "hypothesis": "H-B target/eval mismatch",
        "created_utc": args.created_utc,
        "build_command": (
            "/usr/bin/time -v /home/bikash/.venvs/he-dapi-eval/bin/python "
            "docs/research/s2_diag/data/audit_targets.py "
            "--out docs/research/s2_diag/data/manifest.json "
            "--progress docs/research/s2_diag/data/target_stats_progress.jsonl "
            f"--created-utc {args.created_utc}"
        ),
        "write_scope": "docs/research/s2_diag/data only; all H5 and prior results opened read-only",
        "inputs": inputs,
        "software": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "skimage": skimage.__version__,
            "h5py": h5py.__version__,
            "target_function": "src/models/datasets.py:nuclei_aux_targets extracted by AST; PyTorch/model weights not loaded",
        },
        "detector_model": {
            "training_aux": "Otsu foreground + EDT local maxima + watershed (deterministic on-the-fly targets)",
            "eval_gt": "stardist_2D_versatile_fluo",
            "eval_gt_version": "stardist==0.9.2 / csbdeep==0.8.2 / tensorflow-cpu==2.18.1 (cached M4 artifacts)",
            "he_input_prior_not_eval_gt": "stardist_2D_versatile_he",
        },
        "threshold": {
            "training_fg": "per-patch Otsu on uint8/255, strict >, then 2x2 binary opening",
            "training_centre": "EDT peak_local_max(min_distance=3, threshold_abs=1.0, exclude_border=False)",
            "training_centre_gaussian_sigma_px": 2.5,
            "training_centre_gaussian_radius_px": 8,
            "eval_gt_prob_thresh": fluo_thresholds["prob"],
            "eval_gt_nms_thresh": fluo_thresholds["nms"],
            "eval_gt_normalization": "csbdeep normalize(...,1,99.8)",
            "eval_gt_model_config": {"n_rays": fluo_config["n_rays"], "grid": fluo_config["grid"], "n_tiles": [1, 1]},
            "he_input_prior_prob_thresh": 0.05,
        },
        "patch_size": {"training": [512, 512], "eval": [1024, 1024]},
        "scale": {
            "train": "native-pixel 512 centre crop; no image resizing",
            "eval": "native-pixel 1024 full field; no image resizing",
            "registration_measurement_scale_train": 0.5,
            "registration_measurement_scale_eval": 0.25,
            "decisive_control": "training target algorithm recomputed on exactly the same 63 eval DAPI images at 1024, removing crop/scale/domain confound",
        },
        "channels": {
            "source_read": "mihc[row,...,2] for every recomputed row; cached dapi dataset never read",
            "train_schema": train_schema,
            "eval_schema": val_schema,
            "training_aux": ["fg", "centre", "boundary", "separation"],
            "eval_gt": "one integer instance-label map per eval image; no fg/centre/boundary/separation aux channels",
            "boundary": "binary dilation(fg AND NOT binary_erosion(fg,iterations=1),iterations=1); nominal 3 px across a straight outer edge with default 4-connected structure",
            "separation": "4-neighbour adjacent-watershed-label transitions on both sides, then binary dilation(iterations=1); nominal 4 px across a straight internal interface",
            "eval_interface_width": "UNKNOWN: evaluator has no interface-width target/parameter; GT instance label maps were not persisted",
        },
        "row_alignment": {
            "train_source_rows": train_schema["rows"],
            "train_recomputed_rows": len(train_records),
            "train_recomputed_indices_contiguous": True,
            "train_prior_rows": train_prior_schema["rows"],
            "train_prior_spatial_shape_matches_source": train_prior_schema["shape"][1:] == train_schema["shape"][1:3],
            "train_prior_nonempty_rate_from_manifest": train_prior_manifest["non_empty_rate"],
            "val_source_rows": val_schema["rows"],
            "eval_gt_stat_rows": len(gt_rows),
            "eval_indices": EVAL_INDICES,
            "eval_prior_row_space_rows": eval_prior_schema["rows"],
            "eval_prior_populated_rows": eval_prior_manifest["non_empty"],
            "eval_prior_nonempty_rate_all_630": eval_prior_manifest["non_empty_rate"],
            "eval_gt_cache_and_m2b_counts_and_repeat_hashes_match_63": cache_base_consistent,
            "semantic_row_id_check": "UNKNOWN: H5 files carry no independent row IDs; alignment asserted by index, shapes, manifests and 63 cached-stat cross-checks",
            "status": "PASS counts/shapes/index alignment; no unregistered train rows used",
        },
        "dropped_rows": {
            "registration_source_train": registration["n_source"],
            "registration_dropped_train": registration["dropped_patches"],
            "registration_dropped_groups": registration["drop_groups"],
            "registration_selected_train": registration["n_selected"],
            "audit_dropped_train": 0,
            "audit_dropped_eval63": 0,
        },
        "training_target_summary": summarize(train_records),
        "eval1024_recomputed_target_summary": summarize(eval_records),
        "eval63_target_vs_cached_stardist_gt": eval_comparison,
        "model_error_context_not_target_metrics": {
            "m2b_e6": m2b["aggregate"],
            "m2c_e4": m2c["aggregate"],
            "note": "existing read-only results; no checkpoint/model was loaded",
        },
        "unknowns": [
            "Direct target-vs-StarDist mask Dice/IoU and instance matching are UNKNOWN because cached GT label maps are unavailable and model reruns were prohibited.",
            "Historical Kaggle target-tensor byte identity is UNKNOWN; targets are on-the-fly and only the hashed current function was recomputed locally.",
            "Independent semantic row IDs are unavailable in the H5 files.",
        ],
        "resource": {"max_rss_mb_observed_by_guard": guard.maximum, "operating_ceiling_mb": 768, "hard_stop_mb": 1024},
        "outputs": {
            "docs/research/s2_diag/data/manifest.json": "self; SHA-256 recorded in SHA256SUMS",
            "docs/research/s2_diag/data/target_stats_progress.jsonl": {"sha256": sha256_file(progress)},
            "docs/research/s2_diag/data/TARGET_AUDIT.md": "SHA-256 recorded in SHA256SUMS",
            "docs/research/s2_diag/data/audit_targets.py": {"sha256": sha256_file("docs/research/s2_diag/data/audit_targets.py")},
        },
    }
    atomic_json(out, payload)
    print(json.dumps({
        "status": "COMPLETE",
        "train_rows": len(train_records),
        "eval_rows": len(eval_records),
        "max_rss_mb": guard.maximum,
        "target_eval_count_total": eval_comparison["target_count_total"],
        "gt_eval_count_total": eval_comparison["gt_count_total"],
        "count_ratio": eval_comparison["total_count_ratio_target_over_gt"],
        "mean_count_abs_error_over_gt": eval_comparison["mean_count_abs_error_over_gt"],
        "target_fg": eval_comparison["target_fg_fraction_mean"],
        "gt_fg": eval_comparison["gt_fg_fraction_mean"],
        "out": rel(out),
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
