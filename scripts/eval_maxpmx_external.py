#!/usr/bin/env python3
"""Zero-GPU external OOD screen: HEMIT-trained forward model on maxpmx.

maxpmx/dataset_dapi-he (Apache-2.0) is a second paired H&E/DAPI cohort, but
its filename prefixes do not encode patient/slide for most patches and the
existing H5 split is random. Use this only as an OOD screen, not as a clean
source-disjoint benchmark. The primary gate remains HEMIT val63/1024 StarDist.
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
    _predict,
    segment_nuclei,
)
from src.models.eval_offline import _load_generator


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--h5", default="data/processed/maxpmx_val_512.h5")
    ap.add_argument("--out", required=True)
    ap.add_argument("--num", type=int, default=0, help="0 = all patches")
    ap.add_argument("--ngf", type=int, default=64)
    args = ap.parse_args()

    gen, is_unified, _, _ = _load_generator(args.checkpoint, "he2dapi", args.ngf)
    rows = []
    with h5py.File(args.h5, "r") as f:
        total = int(f["he"].shape[0])
        n = total if args.num <= 0 else min(args.num, total)
        for i in range(n):
            he = f["he"][i]
            gt = f["dapi"][i] if "dapi" in f else f["mihc"][i, ..., 2]
            pred = _predict(he, gt, "he2dapi", gen, is_unified)
            gl = segment_nuclei(gt)
            pl = segment_nuclei(pred)
            m = _match_objects(gl, pl)
            loc = _match_centroids(gl, pl, 10.0)
            count_error = (
                abs(m["pred_count"] - m["gt_count"]) / m["gt_count"]
                if m["gt_count"] else None
            )
            rows.append({
                "index": i,
                "gt_count": int(gl.max()),
                "pred_count": int(pl.max()),
                **m,
                "count_error": count_error,
                "location_F1": loc["location_F1"],
                "p99": float(np.percentile(pred.astype(np.float32), 99)),
                "pred_mean": float(pred.mean()),
                "blank": bool(pred.max() < 2),
            })
            if (i + 1) % 100 == 0:
                print(f"[EXT] {i + 1}/{n}", flush=True)

    tp = sum(r["tp"] for r in rows)
    fp = sum(r["fp"] for r in rows)
    fn = sum(r["fn"] for r in rows)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    result = {
        "dataset": "maxpmx/dataset_dapi-he",
        "license": "apache-2.0",
        "checkpoint": str(args.checkpoint),
        "h5": str(args.h5),
        "n": len(rows),
        "detector": "otsu_watershed_proxy_v1 (external screen only)",
        "gate_status": "OOD_SCREEN_NOT_A_PRIMARY_GATE",
        "aggregate": {
            "micro_F1": (
                2 * precision * recall / (precision + recall)
                if precision and recall else None
            ),
            "micro_precision": precision,
            "micro_recall": recall,
            "mean_location_F1": float(np.mean([
                r["location_F1"] for r in rows if r["location_F1"] is not None
            ])),
            "mean_count_error": float(np.mean([
                r["count_error"] for r in rows if r["count_error"] is not None
            ])),
            "mean_split": float(np.mean([r["split_rate"] for r in rows])),
            "mean_merge": float(np.mean([r["merge_rate"] for r in rows])),
            "mean_pred_p99": float(np.mean([r["p99"] for r in rows])),
            "blank_rate": float(np.mean([r["blank"] for r in rows])),
            "gt_count_mean": float(np.mean([r["gt_count"] for r in rows])),
            "pred_count_mean": float(np.mean([r["pred_count"] for r in rows])),
        },
        "rows": rows,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=2))
    print(json.dumps(result["aggregate"], indent=2))
    print("saved", args.out)


if __name__ == "__main__":
    main()
