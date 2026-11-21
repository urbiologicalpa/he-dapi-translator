#!/usr/bin/env python3
"""Test H&E-nuclei gating as a zero-GPU fix for DAPI hallucinations.

The forward model over-predicts nuclei in relatively lower-density patches even
after small-object / low-intensity filtering.  H&E already contains the nuclei;
this script asks whether gating the generated DAPI by an independent H&E nuclei
detector suppresses false positives without destroying recall.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import h5py
import numpy as np
from scipy import ndimage as ndi
from skimage.filters import gaussian

from src.models.eval_nuclear import (
    _load_generator,
    _match_centroids,
    _match_objects,
    _predict,
    segment_nuclei_he,
    segment_nuclei_stardist,
)

ROOT = Path("/home/bikash/kaggle_out_tranche_a/checkpoints")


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


def _score(gt_labels: np.ndarray, pred_labels: np.ndarray) -> dict:
    matched = _match_objects(gt_labels, pred_labels)
    location = _match_centroids(gt_labels, pred_labels, 10.0)
    gt_count = matched["gt_count"]
    return {
        **matched,
        "location_F1": location["location_F1"],
        "count_error": (
            abs(matched["pred_count"] - gt_count) / gt_count if gt_count else None
        ),
        "count_ratio": matched["pred_count"] / gt_count if gt_count else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="docs/tranche_a/he_gate.json")
    ap.add_argument("--h5", default="data/processed/hemit_val_1024.h5")
    ap.add_argument("--num", type=int, default=630)
    ap.add_argument("--sample-stride", type=int, default=20)
    ap.add_argument("--ngf", type=int, default=64)
    ap.add_argument("--he-prob-thresh", type=float, default=0.20)
    args = ap.parse_args()

    candidates = {
        "legacy": ROOT / "legacy/generator_last.pt",
        "control_best": ROOT / "he2dapi_control_512/generator_best.pt",
        "instance_best": ROOT / "he2dapi_instance_512/generator_best.pt",
    }
    if not candidates["legacy"].exists():
        candidates["legacy"] = Path(
            "resources/models/checkpoints/he2dapi/generator_last.pt"
        )
    candidates = {
        "legacy": candidates["legacy"],
        "instance_best": candidates["instance_best"],
    }
    indices = list(range(0, args.num, args.sample_stride))
    dilations = [0, 5, 10, 20, 30]

    results: dict[str, dict] = {}
    for name, ckpt in candidates.items():
        if not ckpt.exists():
            print(f"[SKIP] {name}: missing {ckpt}")
            continue
        print(f"[LOAD] {name} {ckpt}", flush=True)
        generator, is_unified, _, _ = _load_generator(str(ckpt), "he2dapi", args.ngf)
        buckets: dict[str, list[dict]] = {
            "raw": [],
            "he_labels": [],
            **{f"gate_dilate_{d}": [] for d in dilations},
            "gate_soft_sigma5": [],
        }
        for pos, index in enumerate(indices):
            with h5py.File(args.h5, "r") as handle:
                he = handle["he"][index]
                dapi = handle["mihc"][index, ..., 2]
            pred = _predict(he, dapi, "he2dapi", generator, is_unified)
            gt_labels = segment_nuclei_stardist(dapi)
            he_labels = segment_nuclei_he(he, prob_thresh=args.he_prob_thresh)
            buckets["raw"].append(_score(gt_labels, segment_nuclei_stardist(pred)))
            buckets["he_labels"].append(_score(gt_labels, he_labels))
            he_mask = he_labels > 0
            for d in dilations:
                mask = ndi.binary_dilation(he_mask, iterations=d) if d else he_mask
                gated = pred.copy()
                gated[~mask] = 0
                buckets[f"gate_dilate_{d}"].append(
                    _score(gt_labels, segment_nuclei_stardist(gated))
                )
            soft = gaussian(he_mask.astype(np.float32), sigma=5.0,
                            preserve_range=True)
            soft = np.clip(soft, 0, 1)
            gated_soft = np.clip(pred.astype(np.float32) * soft, 0, 255).astype(np.uint8)
            buckets["gate_soft_sigma5"].append(
                _score(gt_labels, segment_nuclei_stardist(gated_soft))
            )
            if (pos + 1) % 10 == 0:
                print(f"[{name}] {pos + 1}/{len(indices)}", flush=True)

        result = {}
        for key, rows in buckets.items():
            result[key] = _metrics(rows)
        results[name] = {"checkpoint": str(ckpt), "variants": result}
        best = max(result.items(), key=lambda kv: kv[1]["micro_F1"] or -1)
        print(f"[BEST] {name} {best}", flush=True)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2))
    print(f"[OK] wrote {out}", flush=True)


if __name__ == "__main__":
    main()
