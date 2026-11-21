#!/usr/bin/env python3
"""Diagnose whether post-hoc suppression of spurious nuclei fixes the gate.

The Tranche A failure is concentrated in relatively lower-density val patches:
count ratio ~1.29, count error ~0.41, while high-density patches are near
calibrated (ratio ~0.99, count error ~0.12).  This script tests pred-only
filters (small-object removal, low-intensity removal, light Gaussian blur)
without changing GT or retraining.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import h5py
import numpy as np
from skimage.filters import gaussian

from src.models.eval_nuclear import (
    _filter_small_labels,
    _load_generator,
    _match_centroids,
    _match_objects,
    _predict,
    segment_nuclei_stardist,
)

ROOT = Path("/home/bikash/kaggle_out_tranche_a/checkpoints")


def _intensity_filter(labels: np.ndarray, image: np.ndarray,
                      min_mean: float) -> np.ndarray:
    if min_mean <= 0 or labels.max() == 0:
        return labels
    counts = np.bincount(labels.ravel())
    sums = np.bincount(labels.ravel(), weights=image.astype(np.float64).ravel())
    mean = np.divide(sums, counts, out=np.zeros_like(sums), where=counts > 0)
    keep = mean >= min_mean
    keep[0] = False
    return np.where(keep[labels], labels, 0)


def _metrics(rows: list[dict]) -> dict:
    total_gt = sum(r["gt_count"] for r in rows)
    total_pred = sum(r["pred_count"] for r in rows)
    total_tp = sum(r["tp"] for r in rows)
    total_fp = sum(r["fp"] for r in rows)
    total_fn = sum(r["fn"] for r in rows)
    p = total_tp / (total_tp + total_fp) if total_tp + total_fp else None
    r = total_tp / (total_tp + total_fn) if total_tp + total_fn else None
    f1 = 2 * p * r / (p + r) if p is not None and r is not None and p + r else None
    gt = np.array([x["gt_count"] for x in rows], dtype=float)
    pr = np.array([x["pred_count"] for x in rows], dtype=float)
    dr = float(np.corrcoef(gt, pr)[0, 1]) if gt.std() > 0 and pr.std() > 0 else None
    return {
        "micro_F1": f1,
        "precision": p,
        "recall": r,
        "mean_count_error": float(np.mean([x["count_error"] for x in rows])),
        "count_ratio": float(np.mean([x["count_ratio"] for x in rows])),
        "count_density_r": dr,
        "mean_location_F1": float(np.mean([x["location_F1"] for x in rows])),
        "n": len(rows),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="docs/tranche_a/filter_sweep.json")
    ap.add_argument("--h5", default="data/processed/hemit_val_1024.h5")
    ap.add_argument("--num", type=int, default=630)
    ap.add_argument("--sample-stride", type=int, default=20)
    ap.add_argument("--ngf", type=int, default=64)
    args = ap.parse_args()

    candidates = {
        "legacy": ROOT / "legacy/generator_last.pt",
        "control_best": ROOT / "he2dapi_control_512/generator_best.pt",
        "instance_best": ROOT / "he2dapi_instance_512/generator_best.pt",
    }
    candidates = {
        "legacy": candidates["legacy"],
        "instance_best": candidates["instance_best"],
    }
    # fall back to the local legacy seed path used by earlier evals
    if not candidates["legacy"].exists():
        candidates["legacy"] = Path(
            "resources/models/checkpoints/he2dapi/generator_last.pt"
        )
    blur_sigmas = [0.0, 0.8]
    min_areas = [0, 20, 50]
    min_intensities = [0, 20]
    indices = list(range(0, args.num, args.sample_stride))

    results: dict[str, dict] = {}
    for name, ckpt in candidates.items():
        if not ckpt.exists():
            print(f"[SKIP] {name}: missing {ckpt}")
            continue
        print(f"[LOAD] {name} {ckpt}", flush=True)
        generator, is_unified, _, _ = _load_generator(str(ckpt), "he2dapi", args.ngf)
        # (blur, area, intensity) -> rows
        buckets: dict[tuple[float, int, int], list[dict]] = {}
        for pos, index in enumerate(indices):
            with h5py.File(args.h5, "r") as handle:
                he = handle["he"][index]
                dapi = handle["mihc"][index, ..., 2]
            pred = _predict(he, dapi, "he2dapi", generator, is_unified)
            gt_labels = segment_nuclei_stardist(dapi)
            for sigma in blur_sigmas:
                pred_in = pred
                if sigma > 0:
                    pred_in = np.clip(
                        gaussian(pred.astype(np.float32), sigma=sigma,
                                 preserve_range=True), 0, 255
                    ).astype(np.uint8)
                pred_labels = segment_nuclei_stardist(pred_in)
                for area in min_areas:
                    area_labels = _filter_small_labels(pred_labels, area)
                    for min_int in min_intensities:
                        labels = _intensity_filter(area_labels, pred, min_int)
                        matched = _match_objects(gt_labels, labels)
                        location = _match_centroids(gt_labels, labels, 10.0)
                        gt_count = matched["gt_count"]
                        buckets.setdefault((sigma, area, min_int), []).append({
                            **matched,
                            "location_F1": location["location_F1"],
                            "count_error": (
                                abs(matched["pred_count"] - gt_count) / gt_count
                                if gt_count else None
                            ),
                            "count_ratio": (
                                matched["pred_count"] / gt_count if gt_count else None
                            ),
                        })
            if (pos + 1) % 10 == 0:
                print(f"[{name}] {pos + 1}/{len(indices)}", flush=True)

        rows_out = []
        for key, rows in sorted(buckets.items()):
            sigma, area, min_int = key
            rows_out.append({
                "blur_sigma": sigma,
                "min_area": area,
                "min_mean_intensity": min_int,
                **_metrics(rows),
            })
        rows_out.sort(key=lambda x: (x["micro_F1"] or -1), reverse=True)
        results[name] = {
            "checkpoint": str(ckpt),
            "grid": rows_out,
            "best": rows_out[0] if rows_out else None,
        }
        print(f"[BEST] {name} {rows_out[0] if rows_out else None}", flush=True)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2))
    print(f"[OK] wrote {out}", flush=True)


if __name__ == "__main__":
    main()
