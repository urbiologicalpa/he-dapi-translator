#!/usr/bin/env python3
"""Sweep the independent H&E StarDist threshold for DAPI nuclei utility.

The default H&E detector is high-precision but under-detects (~35% of DAPI
count).  This checks whether a lower threshold closes the count gap without
losing the F1 advantage over the generated DAPI.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import h5py
import numpy as np

from src.models.eval_nuclear import (
    _match_centroids,
    _match_objects,
    segment_nuclei_he,
    segment_nuclei_stardist,
)

THRESHOLDS = [0.05, 0.10, 0.15, 0.20, 0.25]


def _score(gt, pred):
    m = _match_objects(gt, pred)
    loc = _match_centroids(gt, pred, 10.0)
    g = m["gt_count"]
    return {
        **m,
        "location_F1": loc["location_F1"],
        "count_error": abs(m["pred_count"] - g) / g if g else None,
        "count_ratio": m["pred_count"] / g if g else None,
    }


def _metrics(rows):
    tgt = sum(r["gt_count"] for r in rows)
    tpr = sum(r["pred_count"] for r in rows)
    tp = sum(r["tp"] for r in rows)
    fp = sum(r["fp"] for r in rows)
    fn = sum(r["fn"] for r in rows)
    p = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    f1 = 2 * p * rec / (p + rec) if p is not None and rec is not None and p + rec else None
    gt = np.array([r["gt_count"] for r in rows], float)
    pr = np.array([r["pred_count"] for r in rows], float)
    dr = float(np.corrcoef(gt, pr)[0, 1]) if gt.std() > 0 and pr.std() > 0 else None
    return {
        "micro_F1": f1, "precision": p, "recall": rec,
        "mean_count_error": float(np.mean([r["count_error"] for r in rows])),
        "count_ratio": float(np.mean([r["count_ratio"] for r in rows])),
        "count_density_r": dr,
        "mean_location_F1": float(np.mean([r["location_F1"] for r in rows])),
        "n": len(rows),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="docs/tranche_a/he_threshold_sweep_low.json")
    ap.add_argument("--h5", default="data/processed/hemit_val_1024.h5")
    ap.add_argument("--num", type=int, default=630)
    ap.add_argument("--sample-stride", type=int, default=20)
    args = ap.parse_args()
    indices = list(range(0, args.num, args.sample_stride))
    buckets = {t: [] for t in THRESHOLDS}
    for pos, index in enumerate(indices):
        with h5py.File(args.h5, "r") as h:
            he = h["he"][index]
            dapi = h["mihc"][index, ..., 2]
        gt = segment_nuclei_stardist(dapi)
        for t in THRESHOLDS:
            pred = segment_nuclei_he(he, prob_thresh=t)
            buckets[t].append(_score(gt, pred))
        if (pos + 1) % 10 == 0:
            print(f"[HE] {pos + 1}/{len(indices)}", flush=True)
    out = {str(t): _metrics(rows) for t, rows in buckets.items()}
    Path(args.out).write_text(json.dumps(out, indent=2))
    for t, r in out.items():
        print(t, {k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()})
    print(f"[OK] wrote {args.out}")


if __name__ == "__main__":
    main()
