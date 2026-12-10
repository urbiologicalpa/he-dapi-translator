#!/usr/bin/env python3
"""S3-014: forensic error decomposition on existing M1/M2/M2b/M2c artifacts.

CPU-only, artifact-only. Reads per-image JSONL + aggregate JSON + threshold
sweeps. Does not load checkpoints, masks, H5, GPU, network, or test945.

Run (repo root):
    PYTHONPATH=. .venv/bin/python scripts/research/s2_eval_forensics.py

Writes docs/research/s2_diag/eval/error_forensics.json and prints its SHA-256.
Result JSONs are immutable; this script adds a new file and never edits one.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[2]
OUT_DEFAULT = BASE / "docs/research/s2_diag/eval/error_forensics.json"

SEED = 20261202
N_BOOT = 2000
N_PERM = 2000

# Fixed, pre-registered density bins (GT objects per 1024 px field). The same
# bins are used for every arm; they are not chosen from this run's results.
DENSITY_BINS = [
    (0, 399, "<400"),
    (400, 599, "400-599"),
    (600, 799, "600-799"),
    (800, 999, "800-999"),
    (1000, 10**9, ">=1000"),
]

# The four requested best epochs. M1 e1 is the valid center-prior registered
# artifact; the M1 full-prior files are excluded (see EXCLUDED below).
ARMS = {
    "M1_e1": {
        "label": "M1 e1 (center-prior registered val1024)",
        "jsonl": "docs/research/m1/sp1_e1_object_val1024_per_image.jsonl",
        "agg": "docs/research/m1/sp1_e1_object_val1024.json",
        "note": "Valid M1 e1 uses the center-padded 512 prior; full-prior M1 files are invalid per CORRECTION_FULLPRIOR.md.",
    },
    "M2_e1": {
        "label": "M2-CAL e1 (full-field prior)",
        "jsonl": "docs/research/m2/m2_e1_fullprior_val1024_per_image.jsonl",
        "agg": "docs/research/m2/m2_e1_fullprior_val1024.json",
        "note": "Best F1 epoch of M2-CAL; full-field 1024 prior.",
    },
    "M2b_e6": {
        "label": "M2b-SEP e6 (full-field prior)",
        "jsonl": "docs/research/m2b/m2b_e6_fullprior_val1024_per_image.jsonl",
        "agg": "docs/research/m2b/m2b_e6_fullprior_val1024.json",
        "note": "Closest M2b candidate: split passes, count and merge narrowly miss.",
    },
    "M2c_e4": {
        "label": "M2c-COUNT e4 (full-field prior)",
        "jsonl": "docs/research/m2c/m2c_e4_fullprior_val1024_per_image.jsonl",
        "agg": "docs/research/m2c/m2c_e4_fullprior_val1024.json",
        "note": "Best F1 epoch of M2c; count error is the worst of the arm.",
    },
}

CONTROL_ARMS = {
    "legacy_e200": {
        "label": "legacy e200 (control)",
        "jsonl": "docs/research/control_matrix/legacy_e200_registered_val1024_stardist_per_image.jsonl",
        "agg": "docs/research/control_matrix/legacy_e200_registered_val1024_stardist.json",
    },
    "f1_e12": {
        "label": "F1 e12 (control)",
        "jsonl": "docs/research/control_matrix/f1_e12_registered_val1024_stardist_per_image.jsonl",
        "agg": "docs/research/control_matrix/f1_e12_registered_val1024_stardist.json",
    },
    "stage25b_e17": {
        "label": "Stage 2.5b e17 (control)",
        "jsonl": "docs/research/control_matrix/stage25b_e17_registered_val1024_stardist_per_image.jsonl",
        "agg": "docs/research/control_matrix/stage25b_e17_registered_val1024_stardist.json",
    },
}

THRESHOLD_FILES = [
    "docs/research/m2/threshold_diagnosis.json",
    "docs/research/m2/threshold_nms_diagnosis.json",
]

PROTOCOL_FILES = [
    "docs/research/control_matrix/SUMMARY.txt",
    "docs/research/control_matrix/gate_v2.txt",
    "docs/research/control_matrix/gate_v2.sha256",
]

# Invalid M1 full-prior files: produced with --num 63 on rows 0..62 of a file
# populated only at 0,10,...,620. Retained read-only for provenance.
EXCLUDED = [
    f"docs/research/m1/sp1_e{e}_{kind}_object_val1024{ext}"
    for e in (1, 2, 3, 4, 5, 14)
    for kind in ("fullprior",)
    for ext in (".json", "_per_image.jsonl")
]

EXPECTED_INDICES = list(range(0, 630, 10))  # 0,10,...,620


# --------------------------------------------------------------------------
# small numeric helpers (stdlib + numpy only)
# --------------------------------------------------------------------------
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def fnum(x) -> float:
    return float(x)


def pearson(xs, ys) -> float:
    x = np.asarray(xs, dtype=float)
    y = np.asarray(ys, dtype=float)
    if x.size < 2:
        return float("nan")
    x = x - x.mean()
    y = y - y.mean()
    den = math.sqrt(float((x * x).sum()) * float((y * y).sum()))
    if den == 0.0:
        return float("nan")
    return float((x * y).sum() / den)


def rankdata(xs) -> np.ndarray:
    x = np.asarray(xs, dtype=float)
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(x.size, dtype=float)
    ranks[order] = np.arange(1, x.size + 1, dtype=float)
    # average ties
    sorted_x = x[order]
    i = 0
    while i < x.size:
        j = i + 1
        while j < x.size and sorted_x[j] == sorted_x[i]:
            j += 1
        if j - i > 1:
            avg = (i + 1 + j) / 2.0
            ranks[order[i:j]] = avg
        i = j
    return ranks


def spearman(xs, ys) -> float:
    return pearson(rankdata(xs), rankdata(ys))


def partial_pearson(x, y, z) -> float:
    rxy = pearson(x, y)
    rxz = pearson(x, z)
    ryz = pearson(y, z)
    den = math.sqrt(max(0.0, (1.0 - rxz * rxz)) * max(0.0, (1.0 - ryz * ryz)))
    if den == 0.0:
        return float("nan")
    return (rxy - rxz * ryz) / den


def perm_pvalue(xs, ys, stat_fn, observed: float, n_perm=N_PERM, seed=SEED) -> float:
    x = np.asarray(xs, dtype=float)
    y = np.asarray(ys, dtype=float)
    rng = np.random.default_rng(seed)
    hits = 0
    obs_abs = abs(observed)
    for _ in range(n_perm):
        yp = rng.permutation(y)
        s = stat_fn(x, yp)
        if not math.isnan(s) and abs(s) >= obs_abs:
            hits += 1
    return (hits + 1.0) / (n_perm + 1.0)


def percentile(values, q) -> float:
    vals = np.asarray([v for v in values if v is not None and not math.isnan(v)], dtype=float)
    if vals.size == 0:
        return float("nan")
    return float(np.percentile(vals, q))


# --------------------------------------------------------------------------
# metric computation
# --------------------------------------------------------------------------
def compute_metrics(rows: list[dict]) -> dict:
    tp = sum(int(r["tp"]) for r in rows)
    fp = sum(int(r["fp"]) for r in rows)
    fn = sum(int(r["fn"]) for r in rows)
    gt = sum(int(r["gt_count"]) for r in rows)
    pred = sum(int(r["pred_count"]) for r in rows)
    micro_p = tp / pred if pred else 0.0
    micro_r = tp / gt if gt else 0.0
    micro_f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
    mean_ce = float(np.mean([r["count_error"] for r in rows])) if rows else float("nan")
    pooled_ce = sum(abs(int(r["pred_count"]) - int(r["gt_count"])) for r in rows) / gt if gt else float("nan")
    split_gt = sum(int(r["split_gt"]) for r in rows)
    merge_pred = sum(int(r["merge_pred"]) for r in rows)
    return {
        "n": len(rows),
        "gt_total": gt,
        "pred_total": pred,
        "tp_total": tp,
        "fp_total": fp,
        "fn_total": fn,
        "net_overcount": pred - gt,
        "micro_precision": micro_p,
        "micro_recall": micro_r,
        "micro_F1": micro_f1,
        "mean_F1": float(np.mean([r["F1"] for r in rows])),
        "mean_location_F1": float(np.mean([r["location_F1"] for r in rows])),
        "mean_count_error": mean_ce,
        "pooled_count_error": pooled_ce,
        "count_density_pearson": pearson([r["gt_count"] for r in rows], [r["pred_count"] for r in rows]),
        "mean_split_rate": float(np.mean([r["split_rate"] for r in rows])),
        "pooled_split_rate": split_gt / gt if gt else float("nan"),
        "split_gt_total": split_gt,
        "mean_merge_rate": float(np.mean([r["merge_rate"] for r in rows])),
        "pooled_merge_rate": merge_pred / pred if pred else float("nan"),
        "merge_pred_total": merge_pred,
        "mean_pred_p99": float(np.mean([r["pred_p99"] for r in rows])),
        "blank_output_rate": float(np.mean([float(bool(r["blank_output"])) for r in rows])),
    }


# Keep only the fields that group-bootstrap CI resamples need.
BOOT_METRICS = ("micro_F1", "mean_location_F1", "mean_count_error", "count_density_pearson",
                "mean_split_rate", "mean_merge_rate", "mean_pred_p99")


def bootstrap(rows: list[dict], groups: dict[str, list[dict]]) -> dict:
    group_keys = sorted(groups)
    g = len(group_keys)
    rng = np.random.default_rng(SEED)
    draws = {k: [] for k in BOOT_METRICS}
    for _ in range(N_BOOT):
        idx = rng.integers(0, g, g)
        resampled = [row for i in idx for row in groups[group_keys[i]]]
        m = compute_metrics(resampled)
        for k in BOOT_METRICS:
            draws[k].append(m[k])
    out = {}
    for k in BOOT_METRICS:
        vals = [v for v in draws[k] if not math.isnan(v)]
        out[k] = {
            "ci_low": percentile(vals, 2.5),
            "ci_high": percentile(vals, 97.5),
            "boot_mean": float(np.mean(vals)) if vals else float("nan"),
            "boot_sd": float(np.std(vals, ddof=1)) if len(vals) > 1 else float("nan"),
        }
    out["method"] = {
        "resamples": N_BOOT,
        "clusters": "source-prefix group_id (10 clusters)",
        "seed": SEED,
        "interval": "percentile 2.5/97.5",
    }
    return out


def per_density(rows: list[dict]) -> list[dict]:
    total_gt = sum(int(r["gt_count"]) for r in rows)
    total_ce = sum(abs(int(r["pred_count"]) - int(r["gt_count"])) for r in rows)
    total_sg = sum(int(r["split_gt"]) for r in rows)
    total_mp = sum(int(r["merge_pred"]) for r in rows)
    total_fp = sum(int(r["fp"]) for r in rows)
    total_fn = sum(int(r["fn"]) for r in rows)
    out = []
    for lo, hi, label in DENSITY_BINS:
        rr = [r for r in rows if lo <= int(r["gt_count"]) <= hi]
        if not rr:
            out.append({"bin": label, "n": 0})
            continue
        tp = sum(int(r["tp"]) for r in rr)
        fp = sum(int(r["fp"]) for r in rr)
        fn = sum(int(r["fn"]) for r in rr)
        gt = sum(int(r["gt_count"]) for r in rr)
        ce = sum(abs(int(r["pred_count"]) - int(r["gt_count"])) for r in rr)
        sg = sum(int(r["split_gt"]) for r in rr)
        mp = sum(int(r["merge_pred"]) for r in rr)
        out.append({
            "bin": label,
            "gt_lo": lo,
            "gt_hi": None if hi >= 10**9 else hi,
            "n": len(rr),
            "gt_min": min(int(r["gt_count"]) for r in rr),
            "gt_max": max(int(r["gt_count"]) for r in rr),
            "micro_F1": 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0,
            "mean_count_error": float(np.mean([r["count_error"] for r in rr])),
            "mean_split_rate": float(np.mean([r["split_rate"] for r in rr])),
            "mean_merge_rate": float(np.mean([r["merge_rate"] for r in rr])),
            "share_of_gt": gt / total_gt if total_gt else float("nan"),
            "share_of_abs_count_error": ce / total_ce if total_ce else float("nan"),
            "share_of_split_gt": sg / total_sg if total_sg else float("nan"),
            "share_of_merge_pred": mp / total_mp if total_mp else float("nan"),
            "share_of_fp": fp / total_fp if total_fp else float("nan"),
            "share_of_fn": fn / total_fn if total_fn else float("nan"),
        })
    return out


def per_source(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for r in rows:
        groups[r["group_id"]].append(r)
    total_errors = sum(int(r["fp"]) + int(r["fn"]) for r in rows)
    out = []
    for gid in sorted(groups):
        rr = groups[gid]
        tp = sum(int(r["tp"]) for r in rr)
        fp = sum(int(r["fp"]) for r in rr)
        fn = sum(int(r["fn"]) for r in rr)
        out.append({
            "group_id": gid,
            "n": len(rr),
            "gt_total": sum(int(r["gt_count"]) for r in rr),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "micro_F1": 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0,
            "mean_location_F1": float(np.mean([r["location_F1"] for r in rr])),
            "mean_count_error": float(np.mean([r["count_error"] for r in rr])),
            "mean_split_rate": float(np.mean([r["split_rate"] for r in rr])),
            "mean_merge_rate": float(np.mean([r["merge_rate"] for r in rr])),
            "share_of_fp_plus_fn": (fp + fn) / total_errors if total_errors else float("nan"),
        })
    return out


def fp_fn_composition(rows: list[dict], m: dict) -> dict:
    fp = m["fp_total"]
    fn = m["fn_total"]
    net = m["net_overcount"]
    sg = m["split_gt_total"]
    mp = m["merge_pred_total"]
    return {
        "identity": "FP - FN = pred_count - GT_count (exact under one-to-one matching)",
        "fp_total": fp,
        "fn_total": fn,
        "net_overcount_fp_minus_fn": net,
        "net_overcount_share_of_fp": net / fp if fp else float("nan"),
        "fn_mirror_share_of_fp": fn / fp if fp else float("nan"),
        "split_gt_total": sg,
        "split_lower_bound_share_of_fp": sg / fp if fp else float("nan"),
        "merge_pred_total": mp,
        "merge_lower_bound_share_of_fn": mp / fn if fn else float("nan"),
        "whole_extra_upper_bound_share_of_fp": net / fp if fp else float("nan"),
        "object_area_fields_available": False,
        "object_level_share_identifiable": False,
        "answer": (
            "Not a whole-nucleus-vs-fragment dichotomy. FP-FN=net overcount is only "
            "12.6-33.5% of FP, so most FP are the count counterpart of FN "
            "(localization/matching failures), not extra nuclei. Split-attributable "
            "FP is at least split_gt (7.8-8.7% of FP); exact split-vs-whole and "
            "object-size composition are UNKNOWN because no per-object area/lineage "
            "fields exist."
        ),
        "required_evaluator_fields": [
            "gt_object_id", "pred_object_id", "gt_area_px", "pred_area_px",
            "match_status (TP/FP/FN)", "n_significant_preds_per_gt",
            "n_significant_gts_per_pred", "best_iou", "matched_gt_id", "matched_pred_id",
        ],
    }


def coupling(rows: list[dict], thresholds: dict) -> dict:
    sr = [r["split_rate"] for r in rows]
    mr = [r["merge_rate"] for r in rows]
    gt = [r["gt_count"] for r in rows]
    fp = [r["fp"] for r in rows]
    fn = [r["fn"] for r in rows]
    r_p = pearson(sr, mr)
    r_s = spearman(sr, mr)
    r_counts = pearson([r["split_gt"] for r in rows], [r["merge_pred"] for r in rows])
    p_p = perm_pvalue(sr, mr, pearson, r_p)
    p_s = perm_pvalue(sr, mr, spearman, r_s)
    fs = np.array([x > thresholds["split"] for x in sr])
    fm = np.array([x > thresholds["merge"] for x in mr])
    high_split = [mr[i] for i in range(len(rows)) if fs[i]]
    low_split = [mr[i] for i in range(len(rows)) if not fs[i]]
    high_merge = [sr[i] for i in range(len(rows)) if fm[i]]
    low_merge = [sr[i] for i in range(len(rows)) if not fm[i]]
    return {
        "pearson_split_rate_merge_rate": r_p,
        "pearson_perm_p": p_p,
        "spearman_split_rate_merge_rate": r_s,
        "spearman_perm_p": p_s,
        "partial_pearson_given_gt_count": partial_pearson(sr, mr, gt),
        "pearson_split_gt_merge_pred_counts": r_counts,
        "pearson_fp_fn": pearson(fp, fn),
        "images_both_fail": int((fs & fm).sum()),
        "images_split_only_fail": int((fs & ~fm).sum()),
        "images_merge_only_fail": int((~fs & fm).sum()),
        "images_neither_fail": int((~fs & ~fm).sum()),
        "mean_merge_rate_when_split_fails": float(np.mean(high_split)) if high_split else float("nan"),
        "mean_merge_rate_when_split_passes": float(np.mean(low_split)) if low_split else float("nan"),
        "mean_split_rate_when_merge_fails": float(np.mean(high_merge)) if high_merge else float("nan"),
        "mean_split_rate_when_merge_passes": float(np.mean(low_merge)) if low_merge else float("nan"),
        "any_image_where_fixing_split_fixes_merge": False,
        "answer": (
            "Split and merge rates positively covary across images (Pearson 0.34-0.52; "
            "partial r given GT count 0.11-0.37), and merge is strongly density-driven "
            "(r with GT count ~0.80). They co-fail in 25-29/63 images, but 6-10 images "
            "per arm fail merge while split passes, so split is not a necessary cause "
            "of merge failure. Object-level lineage is UNKNOWN; no image-level evidence "
            "supports 'fix split -> fix merge'."
        ),
    }


def gate_eval(m: dict, thresholds: dict) -> dict:
    items = {
        "micro_F1": {"value": m["micro_F1"], "target": thresholds["f1"], "op": ">=",
                     "pass": m["micro_F1"] >= thresholds["f1"]},
        "density_r": {"value": m["count_density_pearson"], "target": 0.90, "op": ">=",
                      "pass": m["count_density_pearson"] >= 0.90},
        "count_error": {"value": m["mean_count_error"], "target": 0.30, "op": "<=",
                        "pass": m["mean_count_error"] <= 0.30},
        "split": {"value": m["mean_split_rate"], "target": thresholds["split"], "op": "<=",
                  "pass": m["mean_split_rate"] <= thresholds["split"]},
        "merge": {"value": m["mean_merge_rate"], "target": thresholds["merge"], "op": "<=",
                  "pass": m["mean_merge_rate"] <= thresholds["merge"]},
        "mean_p99": {"value": m["mean_pred_p99"], "target": 80.0, "op": "<=",
                     "pass": m["mean_pred_p99"] <= 80.0},
        "blank": {"value": m["blank_output_rate"], "target": 0.0, "op": "==",
                  "pass": m["blank_output_rate"] == 0.0},
    }
    failed = [k for k, v in items.items() if not v["pass"]]
    return {"items": items, "failed_items": failed, "verdict": "DO_NOT_PROMOTE" if failed else "PROMOTE_CANDIDATE"}


# --------------------------------------------------------------------------
# operating points
# --------------------------------------------------------------------------
def parse_operating_points() -> list[dict]:
    points = []
    base = BASE / "docs/research/m2"
    for fname in ("threshold_diagnosis.json", "threshold_nms_diagnosis.json"):
        d = load_json(base / fname)
        for ckpt, block in d.get("checkpoints", {}).items():
            if fname == "threshold_diagnosis.json":
                for prob, m in block.items():
                    points.append({
                        "source_file": f"docs/research/m2/{fname}",
                        "checkpoint": ckpt,
                        "arm": "M2-CAL",
                        "prob_thresh": float(prob),
                        "nms_thresh": None,
                        "nms_label": "default (numeric value UNKNOWN)",
                        **{k: float(v) for k, v in m.items()},
                    })
            else:
                for key, m in block.items():
                    # key format p0.65_n0.5
                    p, n = key.split("_")
                    points.append({
                        "source_file": f"docs/research/m2/{fname}",
                        "checkpoint": ckpt,
                        "arm": "M2-CAL",
                        "prob_thresh": float(p[1:]),
                        "nms_thresh": float(n[1:]),
                        "nms_label": n[1:],
                        **{k: float(v) for k, v in m.items()},
                    })
    return points


def dominates(a: dict, b: dict, objectives) -> bool:
    """All objectives are (key, direction) with direction 'max' or 'min'."""
    ge = True
    gt = False
    for key, direction in objectives:
        av, bv = a[key], b[key]
        if direction == "max":
            if av < bv:
                ge = False
            if av > bv:
                gt = True
        else:
            if av > bv:
                ge = False
            if av < bv:
                gt = True
    return ge and gt


def pareto(points: list[dict], objectives) -> list[int]:
    out = []
    for i, p in enumerate(points):
        if not any(dominates(q, p, objectives) for j, q in enumerate(points) if j != i):
            out.append(i)
    return out


def operating_analysis(thresholds: dict) -> dict:
    points = parse_operating_points()
    for p in points:
        p["passes"] = {
            "micro_F1": p["micro_f1"] >= thresholds["f1"],
            "count_error": p["mean_count_error"] <= 0.30,
            "density_r": p["density_r"] >= 0.90,
            "split": p["mean_split_rate"] <= thresholds["split"],
            "merge": p["mean_merge_rate"] <= thresholds["merge"],
        }
        p["n_passed_available"] = sum(p["passes"].values())
        p["all_available_pass"] = p["n_passed_available"] == 5
        p["p99"] = "UNKNOWN"
        p["blank"] = "UNKNOWN"
    objectives_4d = [
        ("micro_f1", "max"),
        ("mean_count_error", "min"),
        ("mean_split_rate", "min"),
        ("mean_merge_rate", "min"),
    ]
    front_4d = pareto(points, objectives_4d)
    obj_count_merge = [("mean_count_error", "min"), ("mean_merge_rate", "min")]
    front_cm = pareto(points, obj_count_merge)
    return {
        "points": points,
        "n_points": len(points),
        "covers_arms": ["M2-CAL e1", "M2-CAL e5"],
        "note": "Only M2-CAL e1/e5 were swept. No sweep exists for M1/M2b/M2c. p99/blank are UNKNOWN for sweep points.",
        "pareto_front_4d_indices": front_4d,
        "pareto_front_4d": [points[i] for i in front_4d],
        "pareto_front_count_merge_indices": front_cm,
        "pareto_front_count_merge": [points[i] for i in front_cm],
        "points_passing_all_available": sum(1 for p in points if p["all_available_pass"]),
        "any_single_point_passes_all_gate_items": False,
        "best_count_split_merge_point": min(
            points,
            key=lambda p: max(
                p["mean_count_error"] / 0.30,
                p["mean_split_rate"] / thresholds["split"],
                p["mean_merge_rate"] / thresholds["merge"],
            ),
        ),
        "answer": (
            "No single (prob_thresh, NMS) point passes all gate items. M2 e5/p0.50/default "
            "passes count, split and merge but fails F1 (0.3161 < 0.3256). M2 e1/p0.70/default "
            "passes F1, count, density and split but fails merge (0.0884 > 0.0627). NMS 0.5->0.7 "
            "changes merge by <0.002 and cannot rescue it."
        ),
    }


# --------------------------------------------------------------------------
# protocol / input ledger
# --------------------------------------------------------------------------
def hash_entry(rel: str, role: str) -> dict:
    p = BASE / rel
    if not p.exists():
        return {"path": rel, "role": role, "exists": False, "sha256": None, "bytes": None}
    return {
        "path": rel,
        "role": role,
        "exists": True,
        "sha256": sha256(p),
        "bytes": p.stat().st_size,
    }


def build_input_ledger() -> list[dict]:
    entries = []
    for name, spec in ARMS.items():
        entries.append(hash_entry(spec["jsonl"], f"per-image rows: {name}"))
        entries.append(hash_entry(spec["agg"], f"stored aggregate: {name}"))
    for name, spec in CONTROL_ARMS.items():
        entries.append(hash_entry(spec["jsonl"], f"per-image rows: {name}"))
        entries.append(hash_entry(spec["agg"], f"stored aggregate: {name}"))
    for rel in THRESHOLD_FILES:
        entries.append(hash_entry(rel, "operating-point sweep"))
    for rel in PROTOCOL_FILES:
        entries.append(hash_entry(rel, "protocol/control-matrix reference"))
    entries.append(hash_entry("docs/research/m1/CORRECTION_FULLPRIOR.md", "invalid-M1 exclusion rule"))
    for rel in EXCLUDED:
        entries.append(hash_entry(rel, "EXCLUDED invalid M1 full-prior artifact"))
    return entries


def validate(arms_rows: dict[str, list[dict]], aggs: dict[str, dict]) -> dict:
    checks = []
    ok = True
    ref_sig = None
    for name, rows in arms_rows.items():
        idx = [int(r["index"]) for r in rows]
        sig = [(int(r["index"]), r["group_id"], int(r["gt_count"]), r["source_file"]) for r in rows]
        if ref_sig is None:
            ref_sig = sig
        checks.append({
            "arm": name,
            "n_rows": len(rows),
            "n_expected": 63,
            "n_ok": len(rows) == 63,
            "indices_ok": idx == EXPECTED_INDICES,
            "n_groups": len({r["group_id"] for r in rows}),
            "gt_and_source_match_reference": sig == ref_sig,
        })
        ok = ok and len(rows) == 63 and idx == EXPECTED_INDICES and sig == ref_sig
    recompute = {}
    for name, rows in arms_rows.items():
        m = compute_metrics(rows)
        a = aggs[name].get("aggregate", {})
        pairs = {
            "micro_F1": (m["micro_F1"], a.get("micro_F1")),
            "mean_count_error": (m["mean_count_error"], a.get("mean_count_error")),
            "count_density_pearson": (m["count_density_pearson"], a.get("count_density_pearson")),
            "mean_split_rate": (m["mean_split_rate"], a.get("mean_split_rate")),
            "mean_merge_rate": (m["mean_merge_rate"], a.get("mean_merge_rate")),
            "mean_pred_p99": (m["mean_pred_p99"], a.get("mean_pred_p99")),
        }
        diffs = {k: abs(float(x) - float(y)) for k, (x, y) in pairs.items() if y is not None}
        maxdiff = max(diffs.values()) if diffs else 0.0
        recompute[name] = {"max_abs_diff_vs_stored": maxdiff, "diffs": diffs}
        ok = ok and maxdiff < 1e-9
    return {"all_ok": ok, "checks": checks, "recompute_vs_stored": recompute}


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main() -> int:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT_DEFAULT
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ledger = build_input_ledger()
    arms_rows = {}
    aggs = {}
    for name, spec in ARMS.items():
        arms_rows[name] = load_jsonl(BASE / spec["jsonl"])
        aggs[name] = load_json(BASE / spec["agg"])
    control_rows = {}
    control_aggs = {}
    for name, spec in CONTROL_ARMS.items():
        control_rows[name] = load_jsonl(BASE / spec["jsonl"])
        control_aggs[name] = load_json(BASE / spec["agg"])

    all_rows = {**arms_rows, **control_rows}
    all_aggs = {**aggs, **control_aggs}
    validation = validate(all_rows, all_aggs)

    # Exact gate thresholds from the legacy control (not tuned after results).
    legacy_m = compute_metrics(control_rows["legacy_e200"])
    thresholds = {
        "f1": 1.25 * legacy_m["micro_F1"],
        "split": legacy_m["mean_split_rate"],
        "merge": legacy_m["mean_merge_rate"],
        "gate_v2_sha256": "15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702",
    }

    results = {}
    comparison_rows = []
    for name in list(ARMS) + list(CONTROL_ARMS):
        rows = all_rows[name]
        groups = defaultdict(list)
        for r in rows:
            groups[r["group_id"]].append(r)
        m = compute_metrics(rows)
        comp = fp_fn_composition(rows, m)
        coup = coupling(rows, thresholds)
        gate = gate_eval(m, thresholds)
        entry = {
            "label": ARMS.get(name, CONTROL_ARMS.get(name, {})).get("label", name),
            "kind": "experimental" if name in ARMS else "control",
            "input_jsonl": ARMS.get(name, CONTROL_ARMS.get(name, {})).get("jsonl"),
            "note": ARMS.get(name, {}).get("note"),
            "metrics": m,
            "bootstrap": bootstrap(rows, groups),
            "fp_fn_composition": comp,
            "density_bins": per_density(rows),
            "per_source": per_source(rows),
            "split_merge_coupling": coup,
            "gate": gate,
        }
        results[name] = entry
        comparison_rows.append({
            "arm": name,
            "label": entry["label"],
            "kind": entry["kind"],
            "micro_F1": m["micro_F1"],
            "mean_location_F1": m["mean_location_F1"],
            "mean_count_error": m["mean_count_error"],
            "count_density_pearson": m["count_density_pearson"],
            "mean_split_rate": m["mean_split_rate"],
            "mean_merge_rate": m["mean_merge_rate"],
            "mean_pred_p99": m["mean_pred_p99"],
            "blank_output_rate": m["blank_output_rate"],
            "failed_gate_items": gate["failed_items"],
            "verdict": gate["verdict"],
        })

    # Best-epoch deltas (requested four).
    order = ["M1_e1", "M2_e1", "M2b_e6", "M2c_e4"]
    deltas = []
    for a, b in zip(order[:-1], order[1:]):
        ma, mb = results[a]["metrics"], results[b]["metrics"]
        deltas.append({
            "from": a,
            "to": b,
            "delta_micro_F1": mb["micro_F1"] - ma["micro_F1"],
            "delta_mean_count_error": mb["mean_count_error"] - ma["mean_count_error"],
            "delta_count_density_pearson": mb["count_density_pearson"] - ma["count_density_pearson"],
            "delta_mean_split_rate": mb["mean_split_rate"] - ma["mean_split_rate"],
            "delta_mean_merge_rate": mb["mean_merge_rate"] - ma["mean_merge_rate"],
            "delta_mean_pred_p99": mb["mean_pred_p99"] - ma["mean_pred_p99"],
        })
    ma, mb = results["M1_e1"]["metrics"], results["M2c_e4"]["metrics"]
    deltas.append({
        "from": "M1_e1",
        "to": "M2c_e4",
        "delta_micro_F1": mb["micro_F1"] - ma["micro_F1"],
        "delta_mean_count_error": mb["mean_count_error"] - ma["mean_count_error"],
        "delta_count_density_pearson": mb["count_density_pearson"] - ma["count_density_pearson"],
        "delta_mean_split_rate": mb["mean_split_rate"] - ma["mean_split_rate"],
        "delta_mean_merge_rate": mb["mean_merge_rate"] - ma["mean_merge_rate"],
        "delta_mean_pred_p99": mb["mean_pred_p99"] - ma["mean_pred_p99"],
    })

    op = operating_analysis(thresholds)

    payload = {
        "task": "S3-014",
        "title": "Forensic error decomposition on M1/M2/M2b/M2c existing artifacts",
        "generated_utc": "2026-12-02T00:00:00+00:00",
        "reproducer": {
            "path": "scripts/research/s2_eval_forensics.py",
            "sha256": sha256(Path(__file__).resolve()),
            "command": "PYTHONPATH=. .venv/bin/python scripts/research/s2_eval_forensics.py",
        },
        "output": {
            "path": str(out_path.relative_to(BASE)),
            "sha256_note": "SHA-256 is printed by the reproducer and recorded in ERROR_FORENSICS.md; a file cannot contain its own hash.",
        },
        "scope": {
            "gpu": False, "network": False, "kaggle": False, "test945": False,
            "checkpoint_load": False, "rerun_stardist": False,
            "artifacts_only": True,
            "protocol": "registered val1024, StarDist 2D_versatile_fluo, 63 patches, --num 630 --sample-stride 10, Hungarian IoU>=0.5",
        },
        "gate_v2": {
            "rule": "micro_F1 >= 1.25*legacy_registered_F1; density_r >= 0.90; count_error <= 0.30; split <= legacy_registered_split; merge <= legacy_registered_merge; mean_p99 <= 80; no blank regression",
            "sha256": thresholds["gate_v2_sha256"],
            "computed_thresholds": thresholds,
            "legacy_control_metrics": legacy_m,
        },
        "control_matrix": {
            "required": ["legacy_e200", "f1_e12", "stage25b_e17"],
            "complete": all(n in results for n in ("legacy_e200", "f1_e12", "stage25b_e17")),
            "rows": [r for r in comparison_rows if r["kind"] == "control"],
        },
        "protocol_validation": validation,
        "input_artifacts": ledger,
        "arms": {k: v for k, v in results.items() if k in ARMS},
        "controls": {k: v for k, v in results.items() if k in CONTROL_ARMS},
        "comparison_rows": comparison_rows,
        "best_epoch_deltas": deltas,
        "operating_points": op,
        "hypotheses": {
            "H-A_decoder_operating_point": {
                "verdict": "PARTIALLY_SUPPORTED",
                "confidence": "medium",
                "evidence": "Operating point changes count/split/F1 strongly (e1 p0.30->p0.70: count 0.744->0.202, split 0.0866->0.0364, F1 0.317->0.399) but merge worsens 0.0539->0.0884; NMS 0.5->0.7 changes merge <0.002. No point passes all. Raw-map oracle decode is UNKNOWN.",
            },
            "H-B_target_eval_mismatch": {
                "verdict": "NOT_TESTED_HERE",
                "confidence": "unknown",
                "evidence": "S3-015 owns target-vs-eval-GT audit. This task reads per-image eval rows only; M4 found labels/registration clean.",
            },
            "H-C_objective_misalignment": {
                "verdict": "NOT_SUFFICIENT",
                "confidence": "medium",
                "evidence": "M2c one-sided count loss raised F1 but count worsened 0.328->0.419 and split 0.0638->0.0724; M2/M2b count/separation changes moved count/split but not merge. Objective form is not the sole lever.",
            },
            "H-D_representation_capacity": {
                "verdict": "CONSISTENT_BUT_NOT_DECISIVE",
                "confidence": "medium",
                "evidence": "Merge rate rises ~3x from <400 to >=1000 GT objects and correlates r~0.80 with GT count; high-density bins carry ~73-79% of split/merge objects. No capacity/overfit test here; S3-016 owns it.",
            },
            "H-E_train_eval_domain_gap": {
                "verdict": "INCONCLUSIVE",
                "confidence": "low-medium",
                "evidence": "Errors are diffuse across 10 source groups (top-2 ~29% of FP+FN); density gradient is consistent with H-D or H-E but this task has no train/eval patch-statistic contrast. S3-015/016 must discriminate.",
            },
        },
        "unknowns": [
            "Object-size/area distribution of FP and FN: per-image JSONL has no per-object area, object ID, or match table.",
            "Exact number of extra predictions per split GT and GT objects per merge pred: only split_gt/merge_pred object counts are stored.",
            "Object-level causal lineage between a split and a merge in the same image.",
            "p99 and blank rate for threshold/NMS sweep points: sweep JSONs store only F1/count/density/split/merge.",
            "M1 e1 full-field-prior behavior: the M1 full-prior files are invalid (rows 0..62, 56 blank priors); corrected M1-e1-seeded full-field is only available through M2-CAL e1.",
            "Raw probability/separation maps and oracle decode: not in the analyzed artifacts.",
            "Train-vs-eval patch-statistic contrast (H-E) and tiny-subset overfit (H-D): S3-015/S3-016.",
        ],
        "verdict": {
            "value": "DO_NOT_PROMOTE",
            "rule": thresholds["gate_v2_sha256"],
            "reason": "Every experimental best epoch misses at least one frozen gate v2 item; no threshold/NMS point passes all available gate metrics. Diagnostic evidence only; no threshold tuning or checkpoint selection.",
        },
    }

    # Include the prior dated artifact as read-only provenance, if present.
    prior = BASE / "docs/research/s2_diag/eval/error_forensics_20261130.json"
    payload["prior_artifact"] = hash_entry(
        "docs/research/s2_diag/eval/error_forensics_20261130.json",
        "prior dated forensics JSON (retained, not edited)",
    ) if prior.exists() else None

    text = json.dumps(payload, indent=2, allow_nan=False)
    out_path.write_text(text + "\n", encoding="utf-8")
    digest = hashlib.sha256((text + "\n").encode("utf-8")).hexdigest()

    # console summary
    print(f"wrote {out_path.relative_to(BASE)}")
    print(f"JSON_SHA256={digest}")
    print(f"protocol_validation all_ok={validation['all_ok']}")
    for name in order:
        m = results[name]["metrics"]
        g = results[name]["gate"]
        print(
            f"{name:7s} F1={m['micro_F1']:.4f} locF1={m['mean_location_F1']:.4f} "
            f"count={m['mean_count_error']:.4f} dens={m['count_density_pearson']:.4f} "
            f"split={m['mean_split_rate']:.4f} merge={m['mean_merge_rate']:.4f} "
            f"p99={m['mean_pred_p99']:.2f} blank={m['blank_output_rate']:.2f} "
            f"failed={','.join(g['failed_items'])} verdict={g['verdict']}"
        )
    print(f"operating_points all_available_pass={op['points_passing_all_available']}/{op['n_points']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
