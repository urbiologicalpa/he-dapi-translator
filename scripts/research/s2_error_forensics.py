#!/usr/bin/env python3
"""S3-014 error forensics on stored M1/M2/M2b/M2c object-eval artifacts.

Read-only, CPU-only, pure standard library. No torch, no h5py, no GPU, no
network, no test945. Every reported number is recomputed from stored per-image
JSONL; summary JSONs are used only for reconciliation.

Protocol lock (enforced, not assumed):
  h5        data/processed/hemit_val_registered_1024.h5
  h5 sha    2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a
  n/num     63 patches, --num 630 --sample-stride 10
  detector  StarDist 2D_versatile_fluo
  matching  one-to-one Hungarian, IoU >= 0.5

Usage:
  python3 scripts/research/s2_error_forensics.py \
      --out docs/research/s2_diag/eval/error_forensics_20261130.json \
      --tables docs/research/s2_diag/eval/error_forensics_20261130_tables.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

EXPECTED_H5_SHA = (
    "2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a"
)
GATE_V2_SHA = (
    "15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702"
)
BOOTSTRAP_SEED = 20261102
BOOTSTRAP_N = 2000

DENSITY_BINS = [
    (0, 400, "<400"),
    (400, 600, "400-599"),
    (600, 800, "600-799"),
    (800, 1000, "800-999"),
    (1000, None, ">=1000"),
]

# Canonical representatives. Selection is fixed by the published arm results:
# M1 best object F1 e1 (valid center-padded-prior protocol; the separate
# *_fullprior_object_* M1 files are invalid and deliberately excluded); M2 best
# F1 e1 / best count e5; M2b best F1 e4, closest gate e6, best merge e2; M2c
# best F1 e4 and e1. Controls are mandatory.
CANONICAL = [
    ("control", "legacy_e200", "docs/research/control_matrix/legacy_e200_registered_val1024_stardist.json"),
    ("control", "f1_e12", "docs/research/control_matrix/f1_e12_registered_val1024_stardist.json"),
    ("control", "stage25b_e17", "docs/research/control_matrix/stage25b_e17_registered_val1024_stardist.json"),
    ("m1", "sp1_e1", "docs/research/m1/sp1_e1_object_val1024.json"),
    ("m2", "m2_e1", "docs/research/m2/m2_e1_fullprior_val1024.json"),
    ("m2", "m2_e5", "docs/research/m2/m2_e5_fullprior_val1024.json"),
    ("m2b", "m2b_e2", "docs/research/m2b/m2b_e2_fullprior_val1024.json"),
    ("m2b", "m2b_e4", "docs/research/m2b/m2b_e4_fullprior_val1024.json"),
    ("m2b", "m2b_e6", "docs/research/m2b/m2b_e6_fullprior_val1024.json"),
    ("m2c", "m2c_e1", "docs/research/m2c/m2c_e1_fullprior_val1024.json"),
    ("m2c", "m2c_e4", "docs/research/m2c/m2c_e4_fullprior_val1024.json"),
]

# All-epoch trend inputs (aggregate + split/merge coupling only).
TREND = {
    "m1": [(f"sp1_e{e}", f"docs/research/m1/sp1_e{e}_object_val1024.json") for e in range(1, 17)],
    "m2": [(f"m2_e{e}", f"docs/research/m2/m2_e{e}_fullprior_val1024.json") for e in range(1, 9)],
    "m2b": [(f"m2b_e{e}", f"docs/research/m2b/m2b_e{e}_fullprior_val1024.json") for e in range(1, 7)],
    "m2c": [(f"m2c_e{e}", f"docs/research/m2c/m2c_e{e}_fullprior_val1024.json") for e in range(1, 5)],
}

OPERATING_ARTIFACTS = [
    "docs/research/m2/threshold_diagnosis.json",
    "docs/research/m2/threshold_nms_diagnosis.json",
]

# Pre-registered directional rules for this diagnostic (fixed before results).
H_A_RULES = {
    "operating_point_split_merge_spearman_le": -0.5,
    "nms_merge_abs_delta_lt": 0.01,
}
H_E_RULES = {
    "top2_source_error_share_ge": 0.50,
    "source_f1_max_over_min_ge": 2.0,
    "fn_density_monotonic_arms_ge": 3,
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    with path.open() as fh:
        return json.load(fh)


def load_jsonl(path: Path):
    with path.open() as fh:
        return [json.loads(line) for line in fh if line.strip()]


def pearson(xs, ys):
    n = len(xs)
    if n < 2 or len(ys) != n:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0.0 or syy <= 0.0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sxx * syy)


def rankdata(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(xs, ys):
    if len(xs) < 2:
        return None
    return pearson(rankdata(xs), rankdata(ys))


def partial_pearson(x, y, z):
    """Pearson(x, y) after linear residualisation on z."""
    n = len(x)
    if n < 3:
        return None
    mz = sum(z) / n
    szz = sum((v - mz) ** 2 for v in z)
    if szz <= 0.0:
        return None
    mx = sum(x) / n
    my = sum(y) / n
    bx = sum((z[i] - mz) * (x[i] - mx) for i in range(n)) / szz
    by = sum((z[i] - mz) * (y[i] - my) for i in range(n)) / szz
    rx = [x[i] - mx - bx * (z[i] - mz) for i in range(n)]
    ry = [y[i] - my - by * (z[i] - mz) for i in range(n)]
    return pearson(rx, ry)


def percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def aggregate(rows):
    n = len(rows)
    gt = sum(r["gt_count"] for r in rows)
    pred = sum(r["pred_count"] for r in rows)
    tp = sum(r["tp"] for r in rows)
    fp = sum(r["fp"] for r in rows)
    fn = sum(r["fn"] for r in rows)
    micro_p = tp / (tp + fp) if tp + fp else None
    micro_r = tp / (tp + fn) if tp + fn else None
    micro_f1 = (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else None
    return {
        "n": n,
        "total_gt": gt,
        "total_pred": pred,
        "total_tp": tp,
        "total_fp": fp,
        "total_fn": fn,
        "micro_precision": micro_p,
        "micro_recall": micro_r,
        "micro_F1": micro_f1,
        "fn_rate": fn / gt if gt else None,
        "fp_rate": fp / pred if pred else None,
        "mean_precision": sum(r["precision"] for r in rows) / n,
        "mean_recall": sum(r["recall"] for r in rows) / n,
        "mean_F1": sum(r["F1"] for r in rows) / n,
        "mean_location_F1": sum(r["location_F1"] for r in rows) / n,
        "mean_count_error": sum(r["count_error"] for r in rows) / n,
        "mean_count_abs_error": sum(r["count_abs_error"] for r in rows) / n,
        "count_density_pearson": pearson([r["pred_count"] for r in rows], [r["gt_count"] for r in rows]),
        "mean_split_rate": sum(r["split_rate"] for r in rows) / n,
        "mean_merge_rate": sum(r["merge_rate"] for r in rows) / n,
        "total_split_gt": sum(r["split_gt"] for r in rows),
        "total_merge_pred": sum(r["merge_pred"] for r in rows),
        "mean_pred_p99": sum(r["pred_p99"] for r in rows) / n,
        "blank_output_rate": sum(1 for r in rows if r["blank_output"]) / n,
        "mean_gt_count": gt / n,
        "mean_pred_count": pred / n,
    }


def bootstrap(rows):
    groups = {}
    for r in rows:
        groups.setdefault(r["group_id"], []).append(r)
    keys = sorted(groups)
    rng = random.Random(BOOTSTRAP_SEED)
    names = [
        "micro_F1",
        "mean_location_F1",
        "mean_count_error",
        "count_density_pearson",
        "mean_split_rate",
        "mean_merge_rate",
        "mean_pred_p99",
        "blank_output_rate",
    ]
    acc = {k: [] for k in names}
    for _ in range(BOOTSTRAP_N):
        sample = []
        for _ in keys:
            g = keys[rng.randrange(len(keys))]
            sample.extend(groups[g])
        m = aggregate(sample)
        for k in names:
            if m[k] is not None:
                acc[k].append(m[k])
    out = {}
    for k in names:
        vals = sorted(acc[k])
        out[k] = {
            "mean": aggregate(rows)[k],
            "ci95": [percentile(vals, 0.025), percentile(vals, 0.975)],
            "bootstrap_sd": (
                math.sqrt(sum((v - sum(vals) / len(vals)) ** 2 for v in vals) / (len(vals) - 1))
                if len(vals) > 1
                else None
            ),
        }
    return {
        "resamples": BOOTSTRAP_N,
        "seed": BOOTSTRAP_SEED,
        "group": "source_prefix",
        "groups": len(keys),
        "metrics": out,
    }


def per_density(rows):
    total_fp = sum(r["fp"] for r in rows)
    total_fn = sum(r["fn"] for r in rows)
    out = []
    for lo, hi, label in DENSITY_BINS:
        sel = [r for r in rows if r["gt_count"] >= lo and (hi is None or r["gt_count"] < hi)]
        if not sel:
            continue
        a = aggregate(sel)
        a["bin"] = label
        a["gt_min"] = lo
        a["gt_max"] = hi
        a["share_total_fp"] = sum(r["fp"] for r in sel) / total_fp if total_fp else None
        a["share_total_fn"] = sum(r["fn"] for r in sel) / total_fn if total_fn else None
        a["fn_rate"] = a["total_fn"] / a["total_gt"] if a["total_gt"] else None
        a["fp_rate"] = a["total_fp"] / a["total_pred"] if a["total_pred"] else None
        out.append(a)
    return out


def per_source(rows):
    groups = {}
    for r in rows:
        groups.setdefault(r["group_id"], []).append(r)
    total_fp = sum(r["fp"] for r in rows)
    total_fn = sum(r["fn"] for r in rows)
    total_err = total_fp + total_fn
    out = []
    for gid in sorted(groups):
        sel = groups[gid]
        a = aggregate(sel)
        a["group_id"] = gid
        err = a["total_fp"] + a["total_fn"]
        a["share_total_fp"] = a["total_fp"] / total_fp if total_fp else None
        a["share_total_fn"] = a["total_fn"] / total_fn if total_fn else None
        a["share_total_errors"] = err / total_err if total_err else None
        out.append(a)
    return out


def coupling(rows):
    split = [r["split_rate"] for r in rows]
    merge = [r["merge_rate"] for r in rows]
    gt = [r["gt_count"] for r in rows]
    pred = [r["pred_count"] for r in rows]
    ce = [r["count_error"] for r in rows]
    fp = [r["fp"] for r in rows]
    fn = [r["fn"] for r in rows]
    return {
        "pearson_split_merge": pearson(split, merge),
        "spearman_split_merge": spearman(split, merge),
        "partial_pearson_split_merge_given_gt": partial_pearson(split, merge, gt),
        "pearson_split_gt_count": pearson(split, gt),
        "pearson_merge_gt_count": pearson(merge, gt),
        "pearson_split_pred_count": pearson(split, pred),
        "pearson_merge_pred_count": pearson(merge, pred),
        "pearson_split_count_error": pearson(split, ce),
        "pearson_merge_count_error": pearson(merge, ce),
        "pearson_split_fp": pearson(split, fp),
        "pearson_split_fn": pearson(split, fn),
        "pearson_merge_fp": pearson(merge, fp),
        "pearson_merge_fn": pearson(merge, fn),
        "total_split_gt": sum(r["split_gt"] for r in rows),
        "total_merge_pred": sum(r["merge_pred"] for r in rows),
        "split_to_merge_abs_ratio": (
            sum(r["split_gt"] for r in rows) / sum(r["merge_pred"] for r in rows)
            if sum(r["merge_pred"] for r in rows)
            else None
        ),
    }


def gate_eval(a, legacy):
    f1_target = 1.25 * legacy["micro_F1"]
    checks = {
        "micro_F1": {"value": a["micro_F1"], "op": ">=", "threshold": f1_target, "pass": a["micro_F1"] >= f1_target},
        "count_density_pearson": {"value": a["count_density_pearson"], "op": ">=", "threshold": 0.90, "pass": a["count_density_pearson"] >= 0.90},
        "mean_count_error": {"value": a["mean_count_error"], "op": "<=", "threshold": 0.30, "pass": a["mean_count_error"] <= 0.30},
        "mean_split_rate": {"value": a["mean_split_rate"], "op": "<=", "threshold": legacy["mean_split_rate"], "pass": a["mean_split_rate"] <= legacy["mean_split_rate"]},
        "mean_merge_rate": {"value": a["mean_merge_rate"], "op": "<=", "threshold": legacy["mean_merge_rate"], "pass": a["mean_merge_rate"] <= legacy["mean_merge_rate"]},
        "mean_pred_p99": {"value": a["mean_pred_p99"], "op": "<=", "threshold": 80.0, "pass": a["mean_pred_p99"] <= 80.0},
        "blank_output_rate": {"value": a["blank_output_rate"], "op": "==", "threshold": 0.0, "pass": a["blank_output_rate"] == 0.0},
    }
    return {"checks": checks, "all_pass": all(v["pass"] for v in checks.values())}


def validate_protocol(summary, rows, path):
    problems = []
    if summary.get("n") != 63:
        problems.append(f"n={summary.get('n')} != 63")
    if summary.get("requested_num") != 630:
        problems.append(f"requested_num={summary.get('requested_num')} != 630")
    if summary.get("sample_stride") != 10:
        problems.append(f"sample_stride={summary.get('sample_stride')} != 10")
    if summary.get("split") != "val":
        problems.append(f"split={summary.get('split')} != val")
    if summary.get("h5") != "data/processed/hemit_val_registered_1024.h5":
        problems.append(f"h5 mismatch: {summary.get('h5')}")
    if summary.get("h5_sha256") != EXPECTED_H5_SHA:
        problems.append(f"h5_sha256 mismatch: {summary.get('h5_sha256')}")
    det = summary.get("detector", {})
    if det.get("name") != "stardist_2D_versatile_fluo":
        problems.append(f"detector mismatch: {det.get('name')}")
    params = det.get("parameters", {})
    if params.get("model") != "2D_versatile_fluo":
        problems.append(f"detector model mismatch: {params.get('model')}")
    if det.get("matching") != "one-to-one Hungarian assignment, IoU >= 0.5":
        problems.append(f"matching mismatch: {det.get('matching')}")
    if len(rows) != 63:
        problems.append(f"per-image rows={len(rows)} != 63")
    expected_idx = list(range(0, 630, 10))
    got_idx = [r["index"] for r in rows]
    if got_idx != expected_idx:
        problems.append("per-image indices are not 0,10,...,620")
    return {"path": path, "ok": not problems, "problems": problems}


def load_arm(name, summary_path):
    sp = REPO / summary_path
    pip = sp.with_name(sp.stem + "_per_image.jsonl")
    summary = load_json(sp)
    rows = load_jsonl(pip)
    val = validate_protocol(summary, rows, summary_path)
    rec = aggregate(rows)
    stored = summary.get("aggregate", {})
    keymap = {
        "micro_F1": "micro_F1",
        "mean_location_F1": "mean_location_F1",
        "mean_count_error": "mean_count_error",
        "count_density_pearson": "count_density_pearson",
        "mean_split_rate": "mean_split_rate",
        "mean_merge_rate": "mean_merge_rate",
        "mean_pred_p99": "mean_pred_p99",
        "blank_output_rate": "blank_output_rate",
    }
    diffs = {}
    for k, sk in keymap.items():
        if sk in stored and rec[k] is not None:
            diffs[k] = abs(rec[k] - stored[sk])
    return {
        "arm": name,
        "summary_path": summary_path,
        "per_image_path": str(pip.relative_to(REPO)),
        "summary_sha256": sha256(sp),
        "per_image_sha256": sha256(pip),
        "checkpoint": summary.get("checkpoint"),
        "stored_aggregate": stored,
        "recomputed": rec,
        "recompute_max_abs_diff": max(diffs.values()) if diffs else None,
        "recompute_diffs": diffs,
        "protocol_validation": val,
        "rows": rows,
        "summary": summary,
    }


def parse_operating_points():
    points = []
    inputs = []
    for rel in OPERATING_ARTIFACTS:
        p = REPO / rel
        d = load_json(p)
        inputs.append({"path": rel, "sha256": sha256(p)})
        for ckpt, entries in d.get("checkpoints", {}).items():
            for key, m in entries.items():
                if "_n" in key and key.startswith("p"):
                    prob_s, nms_s = key.split("_n")
                    prob = float(prob_s[1:])
                    nms = float(nms_s)
                else:
                    prob = float(key)
                    nms = None
                points.append({
                    "source": rel,
                    "checkpoint": ckpt,
                    "prob_thresh": prob,
                    "nms_thresh": nms,
                    "metrics": m,
                })
    return points, inputs


def dominates(a, b):
    am, bm = a["metrics"], b["metrics"]
    ge = (
        am["micro_f1"] >= bm["micro_f1"]
        and am["mean_count_error"] <= bm["mean_count_error"]
        and am["mean_split_rate"] <= bm["mean_split_rate"]
        and am["mean_merge_rate"] <= bm["mean_merge_rate"]
    )
    gt = (
        am["micro_f1"] > bm["micro_f1"]
        or am["mean_count_error"] < bm["mean_count_error"]
        or am["mean_split_rate"] < bm["mean_split_rate"]
        or am["mean_merge_rate"] < bm["mean_merge_rate"]
    )
    return ge and gt


def pareto_front(points, objectives):
    front = []
    for p in points:
        if not any(dominates(q, p) for q in points if q is not p):
            front.append(p)
    return front


def operating_analysis(legacy):
    points, inputs = parse_operating_points()
    front = pareto_front(
        points, ("micro_f1", "mean_count_error", "mean_split_rate", "mean_merge_rate")
    )
    fronts_by_checkpoint = {}
    for ckpt in sorted({p["checkpoint"] for p in points}):
        subset = [p for p in points if p["checkpoint"] == ckpt]
        fronts_by_checkpoint[ckpt] = [
            {k: p[k] for k in ("source", "checkpoint", "prob_thresh", "nms_thresh")}
            | {"metrics": p["metrics"]}
            for p in pareto_front(subset, ())
        ]
    # 2-D projections of interest.
    front_count_merge = []
    for p in points:
        dominated = False
        for q in points:
            if q is p:
                continue
            if (
                q["metrics"]["mean_count_error"] <= p["metrics"]["mean_count_error"]
                and q["metrics"]["mean_merge_rate"] <= p["metrics"]["mean_merge_rate"]
                and (
                    q["metrics"]["mean_count_error"] < p["metrics"]["mean_count_error"]
                    or q["metrics"]["mean_merge_rate"] < p["metrics"]["mean_merge_rate"]
                )
            ):
                dominated = True
                break
        if not dominated:
            front_count_merge.append(p)

    split = [p["metrics"]["mean_split_rate"] for p in points]
    merge = [p["metrics"]["mean_merge_rate"] for p in points]
    f1 = [p["metrics"]["micro_f1"] for p in points]
    ce = [p["metrics"]["mean_count_error"] for p in points]

    # NMS effect at fixed checkpoint/prob.
    nms_pairs = []
    for ckpt in sorted({p["checkpoint"] for p in points}):
        for prob in sorted({p["prob_thresh"] for p in points if p["checkpoint"] == ckpt and p["nms_thresh"] is not None}):
            pair = [p for p in points if p["checkpoint"] == ckpt and p["prob_thresh"] == prob and p["nms_thresh"] is not None]
            if len(pair) == 2:
                pair.sort(key=lambda p: p["nms_thresh"])
                a, b = pair
                nms_pairs.append({
                    "checkpoint": ckpt,
                    "prob_thresh": prob,
                    "nms_low": a["nms_thresh"],
                    "nms_high": b["nms_thresh"],
                    "delta_micro_f1": b["metrics"]["micro_f1"] - a["metrics"]["micro_f1"],
                    "delta_count_error": b["metrics"]["mean_count_error"] - a["metrics"]["mean_count_error"],
                    "delta_split": b["metrics"]["mean_split_rate"] - a["metrics"]["mean_split_rate"],
                    "delta_merge": b["metrics"]["mean_merge_rate"] - a["metrics"]["mean_merge_rate"],
                })

    # Gate comparisons use the exact legacy-derived values, never rounded report
    # values. These are descriptive evaluations of existing exploratory sweeps;
    # no new operating point is selected or promoted.
    split_ceiling = legacy["mean_split_rate"]
    merge_ceiling = legacy["mean_merge_rate"]
    f1_floor = 1.25 * legacy["micro_F1"]
    pass_split = [p for p in points if p["metrics"]["mean_split_rate"] <= split_ceiling]
    pass_merge = [p for p in points if p["metrics"]["mean_merge_rate"] <= merge_ceiling]
    pass_both = [
        p for p in points
        if p["metrics"]["mean_split_rate"] <= split_ceiling
        and p["metrics"]["mean_merge_rate"] <= merge_ceiling
    ]
    pass_triad = [
        p for p in pass_both if p["metrics"]["mean_count_error"] <= 0.30
    ]
    pass_full_gate = [
        p for p in pass_triad
        if p["metrics"]["micro_f1"] >= f1_floor
        and p["metrics"]["density_r"] >= 0.90
    ]

    return {
        "inputs": inputs,
        "points": points,
        "pareto_front_4d": [
            {k: p[k] for k in ("source", "checkpoint", "prob_thresh", "nms_thresh")}
            | {"metrics": p["metrics"]}
            for p in front
        ],
        "pareto_front_count_merge": [
            {k: p[k] for k in ("source", "checkpoint", "prob_thresh", "nms_thresh")}
            | {"metrics": p["metrics"]}
            for p in front_count_merge
        ],
        "pareto_front_4d_by_checkpoint": fronts_by_checkpoint,
        "gate_reference": {
            "micro_F1_min": f1_floor,
            "mean_count_error_max": 0.30,
            "count_density_pearson_min": 0.90,
            "mean_split_rate_max": split_ceiling,
            "mean_merge_rate_max": merge_ceiling,
        },
        "spearman_split_merge_across_points": spearman(split, merge),
        "spearman_f1_count_error_across_points": spearman(f1, ce),
        "nms_effect_pairs": nms_pairs,
        "points_passing_split": len(pass_split),
        "points_passing_merge": len(pass_merge),
        "points_passing_split_and_merge": len(pass_both),
        "points_passing_count_split_merge": len(pass_triad),
        "points_passing_full_available_gate_metrics": len(pass_full_gate),
        "max_abs_nms_delta_merge": max((abs(x["delta_merge"]) for x in nms_pairs), default=None),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tables", default=None)
    args = ap.parse_args()

    out_path = REPO / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)

    arms = {}
    inputs = []
    for group, name, rel in CANONICAL:
        a = load_arm(name, rel)
        a["group"] = group
        a["bootstrap"] = bootstrap(a["rows"])
        a["per_density"] = per_density(a["rows"])
        a["per_source"] = per_source(a["rows"])
        a["split_merge_coupling"] = coupling(a["rows"])
        arms[name] = a
        inputs.append({
            "role": "canonical",
            "group": group,
            "arm": name,
            "summary_path": rel,
            "summary_sha256": a["summary_sha256"],
            "per_image_path": a["per_image_path"],
            "per_image_sha256": a["per_image_sha256"],
        })

    legacy = arms["legacy_e200"]["recomputed"]
    for name, a in arms.items():
        a["gate_v2"] = gate_eval(a["recomputed"], legacy)

    trends = {}
    for group, items in TREND.items():
        seq = []
        for name, rel in items:
            a = load_arm(name, rel)
            seq.append({
                "arm": name,
                "summary_path": rel,
                "summary_sha256": a["summary_sha256"],
                "per_image_sha256": a["per_image_sha256"],
                "protocol_ok": a["protocol_validation"]["ok"],
                "recomputed": a["recomputed"],
                "split_merge_coupling": coupling(a["rows"]),
            })
            inputs.append({
                "role": "trend",
                "group": group,
                "arm": name,
                "summary_path": rel,
                "summary_sha256": a["summary_sha256"],
                "per_image_path": a["per_image_path"],
                "per_image_sha256": a["per_image_sha256"],
            })
        trends[group] = seq

    op = operating_analysis(legacy)

    # Hypothesis discrimination, using only canonical model arms (not controls).
    model_names = [n for g, n, _ in CANONICAL if g != "control"]
    source_top2 = {}
    source_f1_ratio = {}
    fn_monotonic = {}
    for name in model_names:
        ps = arms[name]["per_source"]
        errs = sorted((g["share_total_errors"] for g in ps), reverse=True)
        source_top2[name] = sum(errs[:2])
        f1s = [g["micro_F1"] for g in ps if g["micro_F1"] is not None]
        source_f1_ratio[name] = max(f1s) / min(f1s) if min(f1s) > 0 else None
        fnr = [b["fn_rate"] for b in arms[name]["per_density"]]
        mono = all(fnr[i + 1] >= fnr[i] - 1e-12 for i in range(len(fnr) - 1))
        fn_monotonic[name] = mono

    h_a_conditions = {
        "split_merge_spearman_negative": (
            op["spearman_split_merge_across_points"] is not None
            and op["spearman_split_merge_across_points"] <= H_A_RULES["operating_point_split_merge_spearman_le"]
        ),
        "no_point_passes_split_and_merge": op["points_passing_split_and_merge"] == 0,
        "nms_does_not_fix_merge": (
            op["max_abs_nms_delta_merge"] is not None
            and op["max_abs_nms_delta_merge"] < H_A_RULES["nms_merge_abs_delta_lt"]
        ),
    }
    h_e_conditions = {
        "top2_source_error_share_ge_0.50": (
            sum(1 for v in source_top2.values() if v >= H_E_RULES["top2_source_error_share_ge"])
            >= max(1, len(model_names) // 2)
        ),
        "source_f1_max_over_min_ge_2.0": (
            sum(1 for v in source_f1_ratio.values() if v is not None and v >= H_E_RULES["source_f1_max_over_min_ge"])
            >= max(1, len(model_names) // 2)
        ),
        "fn_density_monotonic_in_ge_3_arms": (
            sum(1 for v in fn_monotonic.values() if v) >= H_E_RULES["fn_density_monotonic_arms_ge"]
        ),
    }

    h_a_score = sum(h_a_conditions.values())
    h_e_score = sum(h_e_conditions.values())
    # These aggregate/per-image artifacts cannot perform H-A's registered oracle
    # decode or H-E's registered train-versus-eval patch-statistic comparison.
    # Do not promote a residual pattern into a mechanism claim.
    h_a_verdict = (
        "PARTIALLY_SUPPORTED_OPERATING_POINT_ONLY" if h_a_score >= 2
        else ("NOT_SUPPORTED_BY_AVAILABLE_OPERATING_POINTS" if h_a_score == 0 else "INCONCLUSIVE")
    )
    h_e_verdict = "INCONCLUSIVE"

    result = {
        "task": "S3-014",
        "title": "Error forensics on stored M1/M2/M2b/M2c object-eval artifacts",
        "generated_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "scope": "read-only diagnostic; no GPU, no Kaggle, no network, no test945; no promotion claim",
        "protocol": {
            "h5": "data/processed/hemit_val_registered_1024.h5",
            "h5_sha256": EXPECTED_H5_SHA,
            "n": 63,
            "requested_num": 630,
            "sample_stride": 10,
            "patch_size": 1024,
            "detector": "StarDist 2D_versatile_fluo",
            "matching": "one-to-one Hungarian, IoU >= 0.5",
            "gate_v2_sha256": GATE_V2_SHA,
        },
        "input_artifacts": inputs,
        "protocol_validation": {
            "all_ok": all(
                arms[n]["protocol_validation"]["ok"] for n in arms
            ) and all(t["protocol_ok"] for seq in trends.values() for t in seq),
            "failures": {
                n: arms[n]["protocol_validation"]["problems"]
                for n in arms if not arms[n]["protocol_validation"]["ok"]
            },
        },
        "canonical_arms": {
            name: {
                "group": a["group"],
                "summary_path": a["summary_path"],
                "per_image_path": a["per_image_path"],
                "summary_sha256": a["summary_sha256"],
                "per_image_sha256": a["per_image_sha256"],
                "checkpoint": a["checkpoint"],
                "recomputed": a["recomputed"],
                "stored_aggregate": a["stored_aggregate"],
                "recompute_max_abs_diff": a["recompute_max_abs_diff"],
                "bootstrap": a["bootstrap"],
                "per_density": a["per_density"],
                "per_source": a["per_source"],
                "split_merge_coupling": a["split_merge_coupling"],
                "gate_v2": a["gate_v2"],
            }
            for name, a in arms.items()
        },
        "epoch_trends": trends,
        "size_stratified_fp_fn": {
            "status": "UNKNOWN",
            "reason": (
                "No object-level match artifact exists. Stored per-image JSONL contains only "
                "aggregate tp/fp/fn, gt_count, pred_count, split_gt, merge_pred; it has no per-object "
                "area, equivalent diameter, or GT/pred object-ID match table. Prediction instance "
                "masks are not stored (only prediction_sha256). Recomputing size-stratified FP/FN would "
                "require re-running the detector on generated DAPI, which is out of scope (no model "
                "loads/GPU) and would change the artifact state. Searched docs/research for "
                "size_bin|area_bin|by_size|object_size|object_id|matched_gt: no matching artifact."
            ),
            "needed_artifact": (
                "per-patch object match table with gt_area_px, pred_area_px, match_status, and "
                "tp/fp/fn label, produced by the same IoU>=0.5 Hungarian evaluator."
            ),
        },
        "operating_points": op,
        "hypothesis_discrimination": {
            "pre_registered_rules": {"H_A": H_A_RULES, "H_E": H_E_RULES},
            "H_A": {
                "claim": "Decoder/operating-point loss: separable nuclei are present but StarDist post-processing discards them.",
                "directional_prediction": (
                    "Across existing prob_thresh/NMS operating points, split and merge trade off "
                    "inversely; no point satisfies the exact legacy-derived split and merge ceilings "
                    "simultaneously; NMS changes merge by <0.01. This can justify the registered "
                    "oracle-decode test, but cannot predict a gate crossing or exclude retraining."
                ),
                "evidence": {
                    "operating_point_spearman_split_merge": op["spearman_split_merge_across_points"],
                    "points_passing_split_and_merge": op["points_passing_split_and_merge"],
                    "points_passing_count_split_merge": op["points_passing_count_split_merge"],
                    "points_passing_full_available_gate_metrics": op["points_passing_full_available_gate_metrics"],
                    "max_abs_nms_delta_merge": op["max_abs_nms_delta_merge"],
                    "oracle_decode": {
                        "status": "UNKNOWN",
                        "reason": "Raw probability/aux separation maps and oracle instance matches are not stored in the analyzed artifacts.",
                    },
                    "conditions": h_a_conditions,
                    "conditions_met": h_a_score,
                },
                "verdict": h_a_verdict,
                "caveat": (
                    "This is not the decisive oracle-decode test (H-A's registered test). It tests only "
                    "whether the StarDist operating point is a binding constraint. Positive evidence is "
                    "necessary but not sufficient for H-A."
                ),
            },
            "H_E": {
                "claim": "Train/eval domain gap: patch sampling/augmentation differs from full-field 1024 eval.",
                "directional_prediction": (
                    "A domain-gap-compatible residual pattern would concentrate errors by source "
                    "and/or change FN rate systematically with density. These observations alone do "
                    "not compare train patches with eval patches and therefore cannot support a "
                    "directional data/augmentation intervention or a predicted gate crossing."
                ),
                "evidence": {
                    "top2_source_error_share": source_top2,
                    "source_f1_max_over_min": source_f1_ratio,
                    "fn_density_monotonic": fn_monotonic,
                    "train_vs_eval_patch_statistics": {
                        "status": "UNKNOWN",
                        "reason": "The per-image model artifacts contain eval counts only; no paired train-patch intensity/count/augmentation statistics are stored in them.",
                    },
                    "conditions": h_e_conditions,
                    "conditions_met": h_e_score,
                },
                "verdict": h_e_verdict,
                "caveat": (
                    "Source prefixes are not verified patient IDs; this is a cluster proxy. M4 already "
                    "found labels/registration/evaluator clean, so H-E is evaluated on residual error "
                    "structure only."
                ),
            },
        },
        "limitations": [
            "StarDist proxy is independent but not pathology-validated; it does not satisfy AR-09.",
            "Source-prefix groups are not verified patient IDs; bootstrap CIs are cluster approximations.",
            "Operating-point sweep artifacts are aggregate-only (no per-image JSONL), so their CIs are UNKNOWN.",
            "Size-stratified FP/FN is UNKNOWN because no object-level match table or prediction masks are stored.",
            "This is a diagnostic; no arm is promoted and gate v2 is unchanged.",
        ],
    }

    with out_path.open("w") as fh:
        json.dump(result, fh, indent=2, sort_keys=False)
        fh.write("\n")

    if args.tables:
        write_tables(result, REPO / args.tables)

    print(f"wrote {out_path}")
    print(f"sha256 {sha256(out_path)}")
    if args.tables:
        print(f"wrote {REPO / args.tables}")


def fmt(v, nd=4):
    if v is None:
        return "UNKNOWN"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def write_tables(res, path):
    arms = res["canonical_arms"]
    order = [n for _, n, _ in CANONICAL]
    lines = []
    lines.append("### Canonical arm aggregates (recomputed from per-image JSONL)\n")
    lines.append("| arm | micro F1 | loc F1 | count err | density r | split | merge | p99 | blank |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for n in order:
        a = arms[n]["recomputed"]
        lines.append(
            f"| {n} | {fmt(a['micro_F1'])} | {fmt(a['mean_location_F1'])} | "
            f"{fmt(a['mean_count_error'])} | {fmt(a['count_density_pearson'])} | "
            f"{fmt(a['mean_split_rate'])} | {fmt(a['mean_merge_rate'])} | "
            f"{fmt(a['mean_pred_p99'],2)} | {fmt(a['blank_output_rate'],3)} |"
        )
    lines.append("\n### Grouped bootstrap 95% CI (source-prefix cluster, 2000 resamples)\n")
    lines.append("| arm | micro F1 CI | loc F1 CI | count err CI | density r CI | split CI | merge CI |")
    lines.append("|---|---|---|---|---|---|---|")
    for n in order:
        b = arms[n]["bootstrap"]["metrics"]
        def ci(k):
            c = b[k]["ci95"]
            return f"[{fmt(c[0])}, {fmt(c[1])}]"
        lines.append(
            f"| {n} | {ci('micro_F1')} | {ci('mean_location_F1')} | {ci('mean_count_error')} | "
            f"{ci('count_density_pearson')} | {ci('mean_split_rate')} | {ci('mean_merge_rate')} |"
        )
    lines.append("\n### Per-density FP/FN decomposition (micro)\n")
    lines.append("| arm | bin | n | micro F1 | FN rate | FP rate | share FP | share FN |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for n in order:
        for b in arms[n]["per_density"]:
            lines.append(
                f"| {n} | {b['bin']} | {b['n']} | {fmt(b['micro_F1'])} | {fmt(b['fn_rate'])} | "
                f"{fmt(b['fp_rate'])} | {fmt(b['share_total_fp'])} | {fmt(b['share_total_fn'])} |"
            )
    lines.append("\n### Per-source-group micro F1 and error share\n")
    lines.append("| arm | group | n | micro F1 | FN rate | share FP | share FN | share errors |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for n in order:
        for g in arms[n]["per_source"]:
            lines.append(
                f"| {n} | {g['group_id']} | {g['n']} | {fmt(g['micro_F1'])} | "
                f"{fmt(g['fn_rate'])} | {fmt(g['share_total_fp'])} | {fmt(g['share_total_fn'])} | "
                f"{fmt(g['share_total_errors'])} |"
            )
    lines.append("\n### Split-vs-merge coupling (per-image Pearson / Spearman)\n")
    lines.append("| arm | Pearson split~merge | Spearman split~merge | partial r given GT | r split~GT | r merge~GT | total split | total merge |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for n in order:
        c = arms[n]["split_merge_coupling"]
        lines.append(
            f"| {n} | {fmt(c['pearson_split_merge'])} | {fmt(c['spearman_split_merge'])} | "
            f"{fmt(c['partial_pearson_split_merge_given_gt'])} | {fmt(c['pearson_split_gt_count'])} | "
            f"{fmt(c['pearson_merge_gt_count'])} | {c['total_split_gt']} | {c['total_merge_pred']} |"
        )
    op = res["operating_points"]
    lines.append("\n### Operating points and Pareto front\n")
    lines.append("| ckpt | prob | NMS | micro F1 | count err | split | merge | density r | Pareto 4D |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    front_ids = {
        (p["source"], p["checkpoint"], p["prob_thresh"], p["nms_thresh"])
        for p in op["pareto_front_4d"]
    }
    for p in op["points"]:
        m = p["metrics"]
        nms = "default" if p["nms_thresh"] is None else f"{p['nms_thresh']}"
        pid = (p["source"], p["checkpoint"], p["prob_thresh"], p["nms_thresh"])
        lines.append(
            f"| {p['checkpoint']} | {p['prob_thresh']} | {nms} | {fmt(m['micro_f1'])} | "
            f"{fmt(m['mean_count_error'])} | {fmt(m['mean_split_rate'])} | "
            f"{fmt(m['mean_merge_rate'])} | {fmt(m['density_r'])} | "
            f"{'YES' if pid in front_ids else ''} |"
        )
    lines.append("\n### Epoch trends: split/merge coupling and gate margins\n")
    lines.append("| arm | micro F1 | count err | split | merge | Pearson split~merge |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for group, seq in res["epoch_trends"].items():
        for t in seq:
            a = t["recomputed"]
            c = t["split_merge_coupling"]
            lines.append(
                f"| {t['arm']} | {fmt(a['micro_F1'])} | {fmt(a['mean_count_error'])} | "
                f"{fmt(a['mean_split_rate'])} | {fmt(a['mean_merge_rate'])} | "
                f"{fmt(c['pearson_split_merge'])} |"
            )
    path.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
