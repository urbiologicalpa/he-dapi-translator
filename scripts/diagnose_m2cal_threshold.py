#!/usr/bin/env python3
"""CPU diagnostic: does a fixed StarDist threshold close M2-CAL count/split?

GT segmentation is fixed at the detector default. Only the generated-DAPI
threshold is swept. This is exploratory; it cannot promote a checkpoint or
change gate v2. Test945 is untouched.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import h5py
import numpy as np

from src.models.eval_nuclear import (
    _load_generator,
    _match_objects,
    _predict,
    safe_segment_nuclei_stardist,
)


def aggregate(rows, combos):
    out = {}
    for t in combos:
        rs = [r[t] for r in rows]
        tp = sum(r["tp"] for r in rs)
        fp = sum(r["fp"] for r in rs)
        fn = sum(r["fn"] for r in rs)
        prec = tp / (tp + fp) if tp + fp else None
        rec = tp / (tp + fn) if tp + fn else None
        f1 = 2 * prec * rec / (prec + rec) if prec and rec else None
        gt = np.array([r["gt_count"] for r in rs], float)
        pred = np.array([r["pred_count"] for r in rs], float)
        out[str(t)] = {
            "micro_f1": f1,
            "micro_precision": prec,
            "micro_recall": rec,
            "mean_count_error": float(np.mean(np.abs(pred - gt) / gt)),
            "mean_pred_count": float(pred.mean()),
            "mean_gt_count": float(gt.mean()),
            "density_r": float(np.corrcoef(gt, pred)[0, 1]) if gt.std() and pred.std() else None,
            "mean_split_rate": float(np.mean([r["split_rate"] for r in rs])),
            "mean_merge_rate": float(np.mean([r["merge_rate"] for r in rs])),
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", action="append", required=True)
    ap.add_argument("--h5", default="data/processed/hemit_val_registered_1024.h5")
    ap.add_argument("--prior-h5", default="data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5")
    ap.add_argument("--num", type=int, default=630)
    ap.add_argument("--stride", type=int, default=10)
    ap.add_argument("--patch-size", type=int, default=1024)
    ap.add_argument("--thresholds", default="0.3,0.5,0.7")
    ap.add_argument("--nms", default="", help="comma-separated NMS values; empty keeps detector default")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    thresholds = [float(t) for t in args.thresholds.split(",") if t.strip()]
    nmss = [float(t) for t in args.nms.split(",") if t.strip()] or [None]
    indices = list(range(0, args.num, args.stride))

    gt_labels = {}
    with h5py.File(args.h5, "r") as h5, h5py.File(args.prior_h5, "r") as ph:
        for i, idx in enumerate(indices):
            dapi = h5["mihc"][idx, ..., 2]
            gt_labels[idx] = safe_segment_nuclei_stardist(dapi)
            if (i + 1) % 10 == 0:
                print(f"[GT] {i+1}/{len(indices)}", flush=True)

    all_results = {}
    for ckpt in args.checkpoint:
        print(f"[CKPT] {ckpt}", flush=True)
        gen, _, _, _ = _load_generator(ckpt, "he2dapi", 64)
        rows = []
        with h5py.File(args.h5, "r") as h5, h5py.File(args.prior_h5, "r") as ph:
            for i, idx in enumerate(indices):
                he = h5["he"][idx]
                dapi = h5["mihc"][idx, ..., 2]
                prior = ph["he_nuclei"][idx]
                pred = _predict(he, dapi, "he2dapi", gen, False, source_extra=[prior])
                rec = {"index": idx}
                for t in thresholds:
                    for n in nmss:
                        key = f"p{t}" if n is None else f"p{t}_n{n}"
                        labels = safe_segment_nuclei_stardist(
                            pred, prob_thresh=t, nms_thresh=n)
                        rec[key] = _match_objects(gt_labels[idx], labels)
                rows.append(rec)
                if (i + 1) % 10 == 0:
                    print(f"[PRED] {i+1}/{len(indices)}", flush=True)
        combos = [f"p{t}" if n is None else f"p{t}_n{n}"
                  for t in thresholds for n in nmss]
        all_results[Path(ckpt).name] = aggregate(rows, combos)
        print(json.dumps(all_results[Path(ckpt).name], indent=2), flush=True)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps({
        "checkpoints": all_results,
        "protocol": {"h5": args.h5, "num": args.num, "stride": args.stride,
                     "patch_size": args.patch_size, "thresholds": thresholds,
                     "nms": nmss, "gt_threshold": "detector default",
                     "note": "exploratory; gate v2 unchanged; test945 untouched"},
    }, indent=2) + "\n")
    print(f"[SAVED] {args.out}")


if __name__ == "__main__":
    main()
