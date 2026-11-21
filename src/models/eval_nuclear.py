"""M2 object-level nuclear-utility proxy and blinded ground-truth review pack.

DeepSeek modification 2026-11-02: M2 pixel metrics finished but TRACKER/progress
still described a running job, and no object-level biological utility or blinded
ground-truth review artifact existed. This module adds a reproducible val-only
proxy so the next gate can be launched without touching test945 or retraining.

The detector is a frozen classical Otsu + watershed proxy, not a validated
pathology nuclei detector. It is applied identically to ground-truth and
predicted DAPI; results are screening evidence only, not clinical validation.
"""
import argparse
import gc
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
from skimage.feature import peak_local_max
from skimage.filters import gaussian, threshold_otsu
from skimage.measure import label as connected_components
from skimage.morphology import disk
from skimage.segmentation import watershed

from src.models.eval_offline import (
    _cluster_bootstrap,
    _git_revision,
    _load_generator,
    _load_provenance,
    _manifest_identity,
    _sha256,
    _validate_h5,
)

DETECTOR = {
    "name": "otsu_watershed_proxy_v1",
    "status": "PROXY_ONLY_NOT_A_VALIDATED_PATHOLOGY_DETECTOR",
    "parameters": {
        "sigma": 1.0,
        "threshold": "global Otsu",
        "closing_disk_radius": 1,
        "min_area_px": 20,
        "peak_min_distance_px": 5,
        "peak_min_distance_transform_px": 2.0,
    },
    "matching": "one-to-one Hungarian assignment, IoU >= 0.5",
    "input": "raw uint8 DAPI (mihc[...,2]); identical detector on GT and prediction",
    "limitations": (
        "Classical segmentation can split dense nuclei or merge touching nuclei. "
        "Scores screen whether translated DAPI preserves nuclei, but do not "
        "establish clinical utility or satisfy AR-09 without a validated detector."
    ),
}

STARDIST_DETECTOR = {
    "name": "stardist_2D_versatile_fluo",
    "status": "INDEPENDENT_PRETRAINED_PROXY_MANUAL_REVIEW_PENDING",
    "package": "stardist==0.9.2 / csbdeep==0.8.2 / tensorflow-cpu==2.18.1",
    "parameters": {
        "model": "2D_versatile_fluo",
        "normalization": "csbdeep normalize(..., 1, 99.8)",
        "prob_thresh": "model default (unless overridden)",
        "nms_thresh": "model default (unless overridden)",
        "n_tiles": "(1, 1) for grayscale DAPI",
    },
    "matching": "one-to-one Hungarian assignment, IoU >= 0.5",
    "input": "raw uint8 DAPI (mihc[...,2]); identical detector on GT and prediction",
    "limitations": (
        "Pretrained fluorescence nuclei model. It is independent of the trained "
        "translator, but it is not a pathology-validated detector and does not "
        "satisfy AR-09 until the manual review subset is scored."
    ),
}

STARDIST_HE_DETECTOR = {
    "name": "stardist_2D_versatile_he",
    "status": "INDEPENDENT_PRETRAINED_HE_PROXY_MANUAL_REVIEW_PENDING",
    "package": "stardist==0.9.2 / csbdeep==0.8.2 / tensorflow-cpu==2.18.1",
    "parameters": {
        "model": "2D_versatile_he",
        "normalization": "csbdeep normalize(..., 1, 99.8) per RGB channel",
        "matching": "Hungarian centroid matching, max distance 20 px",
    },
    "input": "RGB H&E or synthetic H&E-like prediction",
    "limitations": (
        "Pretrained H&E nuclei model used only for reverse nuclear-location "
        "preservation screening; it is not a clinical detector."
    ),
}

OBJECT_METRICS = (
    "precision", "recall", "F1", "count_abs_error", "count_error",
    "mean_centroid_error_px", "split_rate", "merge_rate", "location_F1",
)
_STARDIST_CACHE = {}


def detector_metadata(name: str) -> dict:
    if name == "otsu":
        return DETECTOR
    if name == "stardist":
        return STARDIST_DETECTOR
    raise ValueError(f"unknown nuclei detector: {name}")


def _filter_small_labels(labels: np.ndarray, min_area: int) -> np.ndarray:
    labels = np.asarray(labels)
    if labels.size == 0 or labels.max() == 0:
        return labels
    counts = np.bincount(labels.ravel())
    keep = counts >= min_area
    if keep.size:
        keep[0] = False
    return np.where(keep[labels], labels, 0)


def segment_nuclei(dapi: np.ndarray, min_area: int = 20,
                   min_distance: int = 5, sigma: float = 1.0) -> np.ndarray:
    """Frozen proxy segmenter; deliberately has no learned/trained parameters."""
    arr = np.asarray(dapi, dtype=np.float32)
    if arr.ndim != 2:
        raise ValueError(f"DAPI must be HxW, got {arr.shape}")
    arr = np.clip(arr, 0, 255) / 255.0
    if not np.isfinite(arr).all() or float(arr.max()) <= float(arr.min()):
        return np.zeros(arr.shape, dtype=np.int32)
    smooth = gaussian(arr, sigma=sigma, preserve_range=True)
    mask = smooth > threshold_otsu(smooth)
    mask = ndi.binary_closing(mask, structure=disk(1))
    mask = _filter_small_labels(connected_components(mask, connectivity=2), min_area) > 0
    if not mask.any():
        return np.zeros(arr.shape, dtype=np.int32)
    distance = ndi.distance_transform_edt(mask)
    peaks = peak_local_max(
        distance, min_distance=min_distance, labels=mask,
        exclude_border=False, threshold_abs=2.0,
    )
    if not len(peaks):
        return np.zeros(arr.shape, dtype=np.int32)
    markers = np.zeros(mask.shape, dtype=np.int32)
    markers[tuple(peaks.T)] = np.arange(1, len(peaks) + 1)
    labels = watershed(-distance, markers, mask=mask)
    return _filter_small_labels(labels, min_area).astype(np.int32)


def _load_stardist(model_name: str):
    model = _STARDIST_CACHE.get(model_name)
    if model is None:
        from stardist.models import StarDist2D

        model = StarDist2D.from_pretrained(model_name)
        _STARDIST_CACHE[model_name] = model
    return model


def segment_nuclei_stardist(dapi: np.ndarray,
                            prob_thresh: float | None = None,
                            nms_thresh: float | None = None) -> np.ndarray:
    """Independent pretrained StarDist nuclei segmentation (lazy TensorFlow import)."""
    from csbdeep.utils import normalize

    arr = np.asarray(dapi)
    if arr.ndim not in (2, 3):
        raise ValueError(f"DAPI must be HxW or HxWxC, got {arr.shape}")
    model = _load_stardist("2D_versatile_fluo")
    n_tiles = (1, 1) if arr.ndim == 2 else (1, 1, 1)
    kwargs = {}
    if prob_thresh is not None:
        kwargs["prob_thresh"] = float(prob_thresh)
    if nms_thresh is not None:
        kwargs["nms_thresh"] = float(nms_thresh)
    labels, _ = model.predict_instances(
        normalize(arr.astype(np.float32), 1, 99.8),
        n_tiles=n_tiles,
        **kwargs,
    )
    return labels.astype(np.int32)


def safe_segment_nuclei_he(he: np.ndarray,
                           prob_thresh: float | None = None,
                           nms_thresh: float | None = None) -> np.ndarray:
    """StarDist HE segmentation that cannot abort on degenerate flat outputs.

    StarDist's polygon clipper aborts the process (C++ ``ClipperLib`` exception)
    on near-uniform or fully saturated images. A blank/degenerate prediction has
    no nuclei, so return an empty label map instead of calling the detector.
    """
    arr = np.asarray(he)
    if arr.size == 0:
        return np.zeros(arr.shape[:2], dtype=np.int32)
    stats = _he_foreground_stats(arr)
    if stats["std"] < 2.0 or stats["saturated_fraction"] > 0.95:
        return np.zeros(arr.shape[:2], dtype=np.int32)
    return segment_nuclei_he(arr, prob_thresh=prob_thresh, nms_thresh=nms_thresh)


def safe_segment_nuclei_stardist(dapi: np.ndarray,
                                 prob_thresh: float | None = None,
                                 nms_thresh: float | None = None) -> np.ndarray:
    """StarDist DAPI segmentation that cannot abort on a degenerate flat output.

    A collapsed generator can emit a near-uniform field; StarDist's polygon
    clipper then aborts the process instead of raising a catchable exception.
    Such a field has no nuclei, so return an empty label map.
    """
    arr = np.asarray(dapi)
    if arr.size == 0:
        return np.zeros(arr.shape[:2], dtype=np.int32)
    if float(np.nanstd(arr.astype(np.float32))) < 1.0:
        return np.zeros(arr.shape[:2], dtype=np.int32)
    return segment_nuclei_stardist(arr, prob_thresh=prob_thresh,
                                   nms_thresh=nms_thresh)


def segment_nuclei_he(he: np.ndarray,
                      prob_thresh: float | None = None,
                      nms_thresh: float | None = None) -> np.ndarray:
    """Independent pretrained StarDist H&E nuclei segmentation."""
    arr = np.asarray(he)
    if arr.ndim != 3 or arr.shape[2] < 3:
        raise ValueError(f"H&E must be HxWx3, got {arr.shape}")
    flat = np.nan_to_num(
        arr[..., :3].astype(np.float32), nan=0.0, posinf=255.0, neginf=0.0
    )
    lo = float(np.percentile(flat, 1))
    hi = float(np.percentile(flat, 99.8))
    if not np.isfinite(lo) or not np.isfinite(hi) or (hi - lo) < 1.0:
        return np.zeros(arr.shape[:2], dtype=np.int32)

    from csbdeep.utils import normalize

    model = _load_stardist("2D_versatile_he")
    kwargs = {}
    if prob_thresh is not None:
        kwargs["prob_thresh"] = float(prob_thresh)
    if nms_thresh is not None:
        kwargs["nms_thresh"] = float(nms_thresh)
    labels, _ = model.predict_instances(
        np.clip(normalize(flat, 1, 99.8), 0.0, 1.0),
        n_tiles=(1, 1, 1),
        **kwargs,
    )
    return labels.astype(np.int32)


def _label_stats(labels: np.ndarray, count: int) -> tuple[np.ndarray, np.ndarray]:
    labels = np.asarray(labels)
    if count <= 0:
        return np.zeros((0, 2), dtype=np.float64), np.zeros((0,), dtype=np.float64)
    yy, xx = np.indices(labels.shape, dtype=np.float64)
    area = np.bincount(labels.ravel(), minlength=count + 1)[1:]
    safe = np.maximum(area, 1.0)
    cy = np.bincount(labels.ravel(), weights=yy.ravel(), minlength=count + 1)[1:] / safe
    cx = np.bincount(labels.ravel(), weights=xx.ravel(), minlength=count + 1)[1:] / safe
    return np.column_stack([cy, cx]), area


def _match_objects(gt_labels: np.ndarray, pred_labels: np.ndarray,
                   iou_threshold: float = 0.5,
                   overlap_fraction: float = 0.2) -> dict:
    gt_labels = np.asarray(gt_labels)
    pred_labels = np.asarray(pred_labels)
    if gt_labels.shape != pred_labels.shape:
        raise ValueError("ground-truth and prediction label shapes differ")
    gt_count = int(gt_labels.max()) if gt_labels.size else 0
    pred_count = int(pred_labels.max()) if pred_labels.size else 0
    tp = fp = fn = 0
    split_gt = merge_pred = 0
    centroid_errors = []
    centroid_offsets = []
    matched_iou = []
    if gt_count and pred_count:
        stride = pred_count + 1
        gt_area = np.bincount(gt_labels.ravel(), minlength=gt_count + 1)
        pred_area = np.bincount(pred_labels.ravel(), minlength=pred_count + 1)
        pairs = (
            gt_labels.ravel().astype(np.int64) * stride
            + pred_labels.ravel().astype(np.int64)
        )
        overlap = np.bincount(
            pairs, minlength=(gt_count + 1) * stride
        ).reshape(gt_count + 1, stride)[1:, 1:]
        intersection = overlap.astype(np.float64)
        union = (
            gt_area[1:, None].astype(np.float64)
            + pred_area[None, 1:].astype(np.float64)
            - intersection
        )
        iou = np.divide(
            intersection, union, out=np.zeros_like(intersection), where=union > 0
        )
        gt_idx, pred_idx = linear_sum_assignment(-iou)
        matched = iou[gt_idx, pred_idx] >= iou_threshold
        tp = int(matched.sum())
        fp = pred_count - tp
        fn = gt_count - tp
        gt_centroids, _ = _label_stats(gt_labels, gt_count)
        pred_centroids, _ = _label_stats(pred_labels, pred_count)
        for g, p in zip(gt_idx[matched], pred_idx[matched]):
            offset = pred_centroids[p] - gt_centroids[g]
            centroid_offsets.append(offset)
            centroid_errors.append(float(np.hypot(*offset)))
            matched_iou.append(float(iou[g, p]))
        significant = (
            (intersection >= overlap_fraction * gt_area[1:, None])
            & (intersection >= overlap_fraction * pred_area[None, 1:])
        )
        split_gt = int((significant.sum(axis=1) > 1).sum())
        merge_pred = int((significant.sum(axis=0) > 1).sum())
    else:
        fp = pred_count
        fn = gt_count
    precision = tp / pred_count if pred_count else (1.0 if gt_count == 0 else 0.0)
    recall = tp / gt_count if gt_count else (1.0 if pred_count == 0 else 0.0)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    offsets = np.asarray(centroid_offsets, dtype=np.float64).reshape(-1, 2)
    return {
        "gt_count": gt_count,
        "pred_count": pred_count,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "F1": f1,
        "split_gt": split_gt,
        "merge_pred": merge_pred,
        "split_rate": split_gt / gt_count if gt_count else 0.0,
        "merge_rate": merge_pred / pred_count if pred_count else 0.0,
        "mean_centroid_error_px": _mean(centroid_errors),
        "median_centroid_error_px": (
            float(np.median(centroid_errors)) if centroid_errors else None
        ),
        "p95_centroid_error_px": (
            float(np.percentile(centroid_errors, 95)) if centroid_errors else None
        ),
        "median_centroid_dy_px": float(np.median(offsets[:, 0])) if len(offsets) else None,
        "median_centroid_dx_px": float(np.median(offsets[:, 1])) if len(offsets) else None,
        "median_centroid_shift_px": (
            float(np.hypot(np.median(offsets[:, 0]), np.median(offsets[:, 1])))
            if len(offsets) else None
        ),
        "mean_matched_iou": _mean(matched_iou),
    }


def _predict(he: np.ndarray, dapi: np.ndarray, direction: str,
             generator, is_unified: bool,
             source_extra: list[np.ndarray] | None = None) -> np.ndarray:
    import torch

    if direction == "he2dapi":
        src = torch.from_numpy(he).permute(2, 0, 1).float().unsqueeze(0) / 127.5 - 1
        if source_extra:
            prior = np.asarray(source_extra[0], dtype=np.float32)
            if prior.shape != he.shape[:2]:
                h, w = he.shape[:2]
                ph, pw = prior.shape
                canvas = np.zeros((h, w), dtype=np.float32)
                y0, x0 = (h - ph) // 2, (w - pw) // 2
                src_y0, src_x0 = max(0, -y0), max(0, -x0)
                dst_y0, dst_x0 = max(0, y0), max(0, x0)
                copy_h = min(ph - src_y0, h - dst_y0)
                copy_w = min(pw - src_x0, w - dst_x0)
                canvas[dst_y0:dst_y0 + copy_h, dst_x0:dst_x0 + copy_w] = (
                    prior[src_y0:src_y0 + copy_h, src_x0:src_x0 + copy_w]
                )
                prior = canvas
            if prior.max() > 1.0:
                prior = prior / 255.0
            prior_t = torch.from_numpy(np.ascontiguousarray(prior))
            prior_t = (prior_t.float().unsqueeze(0).unsqueeze(0) * 2.0 - 1.0)
            src = torch.cat([src, prior_t], dim=1)
        with torch.no_grad():
            out = generator(src, direction) if is_unified else generator(src)
        arr = (out[0, 0].cpu().numpy() * 255).clip(0, 255)
        return arr.astype(np.uint8)
    if source_extra:
        src_arr = np.stack([dapi, *source_extra], axis=0)
    else:
        src_arr = dapi
    src_t = torch.from_numpy(np.ascontiguousarray(src_arr)).float()
    if src_t.ndim == 2:
        src_t = src_t.unsqueeze(0)
    src = src_t.unsqueeze(0) / 127.5 - 1
    with torch.no_grad():
        out = generator(src, direction) if is_unified else generator(src)
    arr = (out[0].permute(1, 2, 0).cpu().numpy() * 255).clip(0, 255)
    return arr.astype(np.uint8)


def _mean(values) -> float | None:
    finite = [float(v) for v in values if v is not None and np.isfinite(v)]
    return float(np.mean(finite)) if finite else None


def evaluate_object_utility(checkpoint: str, manifest: str, h5_path: str,
                            provenance_root: str, num: int = 630,
                            patch_size: int = 512, ngf: int = 64,
                            per_image_out: str | None = None,
                            bootstrap: int = 10000,
                            bootstrap_seed: int = 20261102,
                            detector: str = "otsu",
                            prob_thresh: float | None = None,
                            nms_thresh: float | None = None,
                            segmenter=None,
                            location_max_distance: float = 10.0,
                            sample_stride: int = 1,
                            allow_unmanifested: bool = False,
                            he_nuclei_h5: str | None = None) -> dict:
    _validate_h5(h5_path, num)
    if sample_stride < 1:
        raise ValueError("sample_stride must be >= 1")
    indices = list(range(0, num, sample_stride))
    identity = _manifest_identity(
        manifest, checkpoint, "he2dapi", patch_size, allow_unmanifested
    )
    provenance = _load_provenance(provenance_root, "val", num)
    generator, is_unified, _, _ = _load_generator(checkpoint, "he2dapi", ngf)
    if segmenter is None:
        def segmenter(image):
            if detector == "otsu":
                return segment_nuclei(image)
            if detector == "stardist":
                return safe_segment_nuclei_stardist(
                    image, prob_thresh, nms_thresh)
            raise ValueError(f"unknown nuclei detector: {detector}")
    rows: list[dict] = []
    sink = None
    if per_image_out:
        path = Path(per_image_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        sink = path.open("w")
    prior_handle = None
    try:
        import h5py

        if he_nuclei_h5:
            prior_handle = h5py.File(he_nuclei_h5, "r")
            if "he_nuclei" not in prior_handle:
                raise ValueError(f"{he_nuclei_h5} has no he_nuclei dataset")
        with h5py.File(h5_path, "r") as handle:
            for position, index in enumerate(indices):
                he = handle["he"][index]
                dapi = handle["mihc"][index, ..., 2]
                priors = (
                    [prior_handle["he_nuclei"][index]]
                    if prior_handle is not None else None
                )
                pred_dapi = _predict(
                    he, dapi, "he2dapi", generator, is_unified,
                    source_extra=priors,
                )
                gt_labels = segmenter(dapi)
                pred_labels = segmenter(pred_dapi)
                matched = _match_objects(gt_labels, pred_labels)
                location = _match_centroids(
                    gt_labels, pred_labels, location_max_distance
                )
                count_abs_error = abs(matched["pred_count"] - matched["gt_count"])
                count_error = (
                    count_abs_error / matched["gt_count"]
                    if matched["gt_count"] else None
                )
                pred_float = pred_dapi.astype(np.float32)
                pred_max = float(pred_float.max()) if pred_float.size else 0.0
                registration_flag = bool(
                    matched["median_centroid_shift_px"] is not None
                    and matched["median_centroid_shift_px"] > 8.0
                )
                row = {
                    "index": index,
                    "source_file": provenance[index]["source_file"],
                    "group_id": provenance[index]["group_id"],
                    **matched,
                    "location_precision": location["location_precision"],
                    "location_recall": location["location_recall"],
                    "location_F1": location["location_F1"],
                    "location_median_centroid_distance_px": location[
                        "median_centroid_distance_px"
                    ],
                    "count_abs_error": count_abs_error,
                    "count_error": count_error,
                    "count_ratio": (
                        matched["pred_count"] / matched["gt_count"]
                        if matched["gt_count"] else None
                    ),
                    "pred_mean": float(pred_float.mean()) if pred_float.size else None,
                    "pred_p99": (
                        float(np.percentile(pred_float, 99)) if pred_float.size else None
                    ),
                    "pred_max": pred_max,
                    "blank_output": pred_max < 2.0,
                    "registration_flag": registration_flag,
                    "prediction_sha256": _sha256_bytes(pred_dapi),
                }
                rows.append(row)
                if sink:
                    sink.write(json.dumps(row) + "\n")
                if (position + 1) % 10 == 0:
                    gc.collect()
                    if sink:
                        sink.flush()
                    print(
                        f"[NUCLEI] he2dapi {position + 1}/{len(indices)}",
                        flush=True,
                    )
                del he, dapi, pred_dapi
    finally:
        if sink:
            sink.close()
        if prior_handle is not None:
            prior_handle.close()
    gc.collect()
    if len(rows) != len(indices):
        raise RuntimeError(
            f"object evaluation incomplete: {len(rows)}/{len(indices)}"
        )

    total_gt = sum(row["gt_count"] for row in rows)
    total_pred = sum(row["pred_count"] for row in rows)
    total_tp = sum(row["tp"] for row in rows)
    total_fp = sum(row["fp"] for row in rows)
    total_fn = sum(row["fn"] for row in rows)
    micro_precision = total_tp / (total_tp + total_fp) if total_tp + total_fp else None
    micro_recall = total_tp / (total_tp + total_fn) if total_tp + total_fn else None
    micro_f1 = (
        2 * micro_precision * micro_recall / (micro_precision + micro_recall)
        if micro_precision is not None and micro_recall is not None
        and micro_precision + micro_recall else None
    )
    density_corr = None
    if len(rows) > 1:
        gt_density = np.array([row["gt_count"] for row in rows], dtype=float)
        pred_density = np.array([row["pred_count"] for row in rows], dtype=float)
        if gt_density.std() > 0 and pred_density.std() > 0:
            density_corr = float(np.corrcoef(gt_density, pred_density)[0, 1])

    by_group = []
    for group_id in sorted({row["group_id"] for row in rows}):
        group = [row for row in rows if row["group_id"] == group_id]
        by_group.append({
            "group_id": group_id,
            "n": len(group),
            "mean_gt_count": _mean(row["gt_count"] for row in group),
            "mean_pred_count": _mean(row["pred_count"] for row in group),
            "mean_F1": _mean(row["F1"] for row in group),
            "mean_location_F1": _mean(row["location_F1"] for row in group),
            "mean_split_rate": _mean(row["split_rate"] for row in group),
            "mean_merge_rate": _mean(row["merge_rate"] for row in group),
            "mean_count_abs_error": _mean(row["count_abs_error"] for row in group),
            "blank_output_rate": _mean(row["blank_output"] for row in group),
        })

    result = {
        "gate_status": "PROXY_ONLY_NOT_ACCEPTED_AS_AR-09",
        "direction": "he2dapi",
        "split": "val",
        "n": len(rows),
        "requested_num": num,
        "sample_stride": sample_stride,
        "h5": str(h5_path),
        "h5_sha256": _sha256(h5_path),
        "checkpoint": str(checkpoint),
        "git_revision": _git_revision(),
        "detector": detector_metadata(detector),
        "aggregate": {
            "total_gt_objects": total_gt,
            "total_pred_objects": total_pred,
            "mean_gt_count": _mean(row["gt_count"] for row in rows),
            "mean_pred_count": _mean(row["pred_count"] for row in rows),
            "mean_precision": _mean(row["precision"] for row in rows),
            "mean_recall": _mean(row["recall"] for row in rows),
            "mean_F1": _mean(row["F1"] for row in rows),
            "micro_precision": micro_precision,
            "micro_recall": micro_recall,
            "micro_F1": micro_f1,
            "mean_count_abs_error": _mean(row["count_abs_error"] for row in rows),
            "mean_count_error": _mean(row["count_error"] for row in rows),
            "count_density_pearson": density_corr,
            "mean_split_rate": _mean(row["split_rate"] for row in rows),
            "mean_merge_rate": _mean(row["merge_rate"] for row in rows),
            "mean_location_precision": _mean(
                row["location_precision"] for row in rows
            ),
            "mean_location_recall": _mean(row["location_recall"] for row in rows),
            "mean_location_F1": _mean(row["location_F1"] for row in rows),
            "mean_location_median_centroid_distance_px": _mean(
                row["location_median_centroid_distance_px"] for row in rows
            ),
            "mean_centroid_error_px": _mean(
                row["mean_centroid_error_px"] for row in rows
            ),
            "median_centroid_error_px": _mean(
                row["median_centroid_error_px"] for row in rows
            ),
            "mean_abs_centroid_shift_px": _mean(
                row["median_centroid_shift_px"] for row in rows
            ),
            "blank_output_rate": _mean(row["blank_output"] for row in rows),
            "registration_flag_rate": _mean(
                row["registration_flag"] for row in rows
            ),
            "mean_pred_p99": _mean(row["pred_p99"] for row in rows),
        },
        "by_group": by_group,
        "by_source": by_group,
        "per_image_out": str(per_image_out) if per_image_out else None,
        "evaluated": datetime.now(timezone.utc).isoformat(),
        "interpretation": (
            "Screening proxy: object F1/count agreement between translated and "
            "real DAPI. Not a clinical or release gate; test945 untouched."
        ),
    }
    result.update(identity)
    if bootstrap:
        result["bootstrap"] = _cluster_bootstrap(
            rows, bootstrap, bootstrap_seed, "source", OBJECT_METRICS
        )
    return result


def _sha256_bytes(array: np.ndarray) -> str:
    import hashlib
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def _match_centroids(gt_labels: np.ndarray, pred_labels: np.ndarray,
                     max_distance: float = 20.0) -> dict:
    """Distance-based matching for cross-modality nuclei (DAPI vs H&E-like)."""
    gt_count = int(np.max(gt_labels)) if gt_labels.size else 0
    pred_count = int(np.max(pred_labels)) if pred_labels.size else 0
    distances: list[float] = []
    if gt_count and pred_count:
        gt_centroids, _ = _label_stats(gt_labels, gt_count)
        pred_centroids, _ = _label_stats(pred_labels, pred_count)
        distance = np.linalg.norm(
            gt_centroids[:, None, :] - pred_centroids[None, :, :], axis=2
        )
        gt_idx, pred_idx = linear_sum_assignment(distance)
        accepted = distance[gt_idx, pred_idx] <= max_distance
        distances = [float(v) for v in distance[gt_idx, pred_idx][accepted]]
    tp = len(distances)
    precision = tp / pred_count if pred_count else (1.0 if gt_count == 0 else 0.0)
    recall = tp / gt_count if gt_count else (1.0 if pred_count == 0 else 0.0)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "gt_count": gt_count,
        "pred_count": pred_count,
        "tp": tp,
        "fp": pred_count - tp,
        "fn": gt_count - tp,
        "location_precision": precision,
        "location_recall": recall,
        "location_F1": f1,
        "mean_centroid_distance_px": _mean(distances),
        "median_centroid_distance_px": (
            float(np.median(distances)) if distances else None
        ),
    }


def _he_foreground_stats(image: np.ndarray) -> dict:
    arr = np.asarray(image)
    values = arr.astype(np.float32)
    return {
        "mean": float(values.mean()) if values.size else None,
        "p99": float(np.percentile(values, 99)) if values.size else None,
        "std": float(values.std()) if values.size else None,
        "saturated_fraction": float(np.mean(arr >= 250)) if arr.size else 0.0,
        "black_fraction": float(np.mean(arr <= 5)) if arr.size else 1.0,
        "blank_output": bool(values.std() < 2.0) if values.size else True,
    }


def evaluate_reverse_utility(checkpoint: str, manifest: str, h5_path: str,
                             provenance_root: str, num: int = 630,
                             patch_size: int = 512, ngf: int = 64,
                             per_image_out: str | None = None,
                             bootstrap: int = 10000,
                             bootstrap_seed: int = 20261102,
                             input_detector: str = "stardist",
                             he_detector: str = "stardist_he",
                             max_distance: float = 20.0,
                             counterfactual_stride: int = 0,
                             sample_stride: int = 1,
                             allow_unmanifested: bool = False,
                             source_extra_channels: list[int] | None = None,
                             source_extra_shift: int = 0) -> dict:
    """Reverse screening: nuclear location, saturation/blank rate, hallucination."""
    _validate_h5(h5_path, num)
    if sample_stride < 1:
        raise ValueError("sample_stride must be >= 1")
    indices = list(range(0, num, sample_stride))
    if input_detector not in {"otsu", "stardist"}:
        raise ValueError(f"unknown reverse input detector: {input_detector}")
    if he_detector != "stardist_he":
        raise ValueError(f"unknown reverse H&E detector: {he_detector}")
    identity = _manifest_identity(
        manifest, checkpoint, "dapi2he", patch_size, allow_unmanifested
    )
    provenance = _load_provenance(provenance_root, "val", num)
    generator, is_unified, _, _ = _load_generator(checkpoint, "dapi2he", ngf)
    rows: list[dict] = []
    sink = None
    if per_image_out:
        path = Path(per_image_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        sink = path.open("w")
    try:
        import h5py

        with h5py.File(h5_path, "r") as handle:
            for position, index in enumerate(indices):
                he = handle["he"][index]
                mihc = handle["mihc"][index]
                dapi = mihc[..., 2]
                if source_extra_channels and source_extra_shift:
                    n_total = handle["mihc"].shape[0]
                    mihc_extra = handle["mihc"][(index + source_extra_shift) % n_total]
                else:
                    mihc_extra = mihc
                extras = (
                    [mihc_extra[..., int(c)] for c in source_extra_channels]
                    if source_extra_channels else None
                )
                pred_he = _predict(
                    he, dapi, "dapi2he", generator, is_unified,
                    source_extra=extras,
                )
                input_labels = (
                    segment_nuclei(dapi) if input_detector == "otsu"
                    else segment_nuclei_stardist(dapi)
                )
                pred_he_labels = safe_segment_nuclei_he(pred_he)
                gt_he_labels = safe_segment_nuclei_he(he)
                location = _match_centroids(
                    input_labels, pred_he_labels, max_distance
                )
                gt_location = _match_centroids(gt_he_labels, pred_he_labels,
                                               max_distance)
                stats = _he_foreground_stats(pred_he)
                row = {
                    "index": index,
                    "source_file": provenance[index]["source_file"],
                    "group_id": provenance[index]["group_id"],
                    **location,
                    "input_nuclei_count": location["gt_count"],
                    "pred_he_nuclei_count": location["pred_count"],
                    "gt_he_nuclei_count": gt_location["gt_count"],
                    "gt_he_location_F1": gt_location["location_F1"],
                    **stats,
                    "counterfactual_tested": False,
                    "counterfactual_pass": None,
                    "prediction_sha256": _sha256_bytes(pred_he),
                }
                if counterfactual_stride and position % counterfactual_stride == 0:
                    blank = np.zeros_like(dapi)
                    blank_extras = (
                        [np.zeros_like(e) for e in extras] if extras else None
                    )
                    blank_he = _predict(
                        he, blank, "dapi2he", generator, is_unified,
                        source_extra=blank_extras,
                    )
                    blank_stats = _he_foreground_stats(blank_he)
                    blank_nuclei = int(np.max(safe_segment_nuclei_he(blank_he)))
                    row.update({
                        "counterfactual_tested": True,
                        "counterfactual_std": blank_stats["std"],
                        "counterfactual_nuclei": blank_nuclei,
                        "counterfactual_pass": bool(
                            blank_nuclei <= 1 and blank_stats["std"] < 10.0
                        ),
                    })
                rows.append(row)
                if sink:
                    sink.write(json.dumps(row) + "\n")
                if (position + 1) % 10 == 0:
                    gc.collect()
                    if sink:
                        sink.flush()
                    print(
                        f"[NUCLEI] dapi2he {position + 1}/{len(indices)}",
                        flush=True,
                    )
                del he, dapi, pred_he
    finally:
        if sink:
            sink.close()
    gc.collect()
    if len(rows) != len(indices):
        raise RuntimeError(
            f"reverse evaluation incomplete: {len(rows)}/{len(indices)}"
        )

    total_input = sum(row["input_nuclei_count"] for row in rows)
    total_pred = sum(row["pred_he_nuclei_count"] for row in rows)
    total_tp = sum(row["tp"] for row in rows)
    micro_precision = total_tp / total_pred if total_pred else None
    micro_recall = total_tp / total_input if total_input else None
    micro_f1 = (
        2 * micro_precision * micro_recall / (micro_precision + micro_recall)
        if micro_precision is not None and micro_recall is not None
        and micro_precision + micro_recall else None
    )
    tested = [row for row in rows if row["counterfactual_tested"]]
    result = {
        "gate_status": "REVERSE_PROXY_ONLY_NOT_ACCEPTED_AS_RELEASE",
        "direction": "dapi2he",
        "split": "val",
        "n": len(rows),
        "requested_num": num,
        "sample_stride": sample_stride,
        "h5": str(h5_path),
        "h5_sha256": _sha256(h5_path),
        "checkpoint": str(checkpoint),
        "git_revision": _git_revision(),
        "input_detector": detector_metadata(input_detector),
        "source_extra_channels": source_extra_channels,
        "source_extra_shift": source_extra_shift,
        "he_detector": STARDIST_HE_DETECTOR,
        "matching": {
            "method": "Hungarian centroid matching",
            "max_distance_px": max_distance,
        },
        "aggregate": {
            "total_input_nuclei": total_input,
            "total_pred_he_nuclei": total_pred,
            "mean_input_nuclei": _mean(row["input_nuclei_count"] for row in rows),
            "mean_pred_he_nuclei": _mean(
                row["pred_he_nuclei_count"] for row in rows
            ),
            "mean_location_precision": _mean(
                row["location_precision"] for row in rows
            ),
            "mean_location_recall": _mean(row["location_recall"] for row in rows),
            "mean_location_F1": _mean(row["location_F1"] for row in rows),
            "micro_location_precision": micro_precision,
            "micro_location_recall": micro_recall,
            "micro_location_F1": micro_f1,
            "mean_median_centroid_distance_px": _mean(
                row["median_centroid_distance_px"] for row in rows
            ),
            "mean_gt_he_location_F1": _mean(
                row["gt_he_location_F1"] for row in rows
            ),
            "mean_p99": _mean(row["p99"] for row in rows),
            "mean_saturated_fraction": _mean(
                row["saturated_fraction"] for row in rows
            ),
            "mean_black_fraction": _mean(row["black_fraction"] for row in rows),
            "blank_output_rate": _mean(row["blank_output"] for row in rows),
            "counterfactual_n": len(tested),
            "counterfactual_pass_rate": _mean(
                row["counterfactual_pass"] for row in tested
            ) if tested else None,
        },
        "by_source": [
            {
                "group_id": group_id,
                "n": len(group),
                "mean_location_F1": _mean(row["location_F1"] for row in group),
                "mean_saturated_fraction": _mean(
                    row["saturated_fraction"] for row in group
                ),
                "blank_output_rate": _mean(
                    row["blank_output"] for row in group
                ),
            }
            for group_id in sorted({row["group_id"] for row in rows})
            for group in [[row for row in rows if row["group_id"] == group_id]]
        ],
        "per_image_out": str(per_image_out) if per_image_out else None,
        "evaluated": datetime.now(timezone.utc).isoformat(),
        "interpretation": (
            "Reverse screening proxy: DAPI-to-H&E-like nuclei location, "
            "saturation/blank rate, and blank-input hallucination control. "
            "Not a clinical or release gate; test945 untouched."
        ),
    }
    result.update(identity)
    if bootstrap:
        result["bootstrap"] = _cluster_bootstrap(
            rows, bootstrap, bootstrap_seed, "source",
            ("location_precision", "location_recall", "location_F1",
             "median_centroid_distance_px", "saturated_fraction"),
        )
    return result


def _review_indices(num: int, count: int) -> list[int]:
    count = max(1, min(count, num))
    return sorted({int(v) for v in np.linspace(0, num - 1, count).round()})


def _blind_pair(seed: int, index: int) -> tuple[bool, list[str]]:
    rng = np.random.default_rng(seed + index)
    gt_first = bool(rng.integers(0, 2))
    return gt_first, (["ground_truth", "prediction"] if gt_first
                      else ["prediction", "ground_truth"])


def _display_dapi(arr: np.ndarray) -> np.ndarray:
    base = np.clip(np.asarray(arr, dtype=np.float32) * 2.0, 0, 255).astype(np.uint8)
    return np.stack([base * 0.30, base * 0.60, base], axis=-1).astype(np.uint8)


def _as_display_rgb(arr: np.ndarray, dapi: bool) -> np.ndarray:
    if dapi:
        return _display_dapi(arr)
    if arr.ndim == 2:
        return np.repeat(arr[..., None], 3, axis=2).astype(np.uint8)
    return np.asarray(arr[..., :3], dtype=np.uint8)


def _tile(rgb: np.ndarray, text: str, size: int) -> Image.Image:
    header = 28
    image = Image.fromarray(rgb).resize((size, size), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (size, size + header), (12, 12, 12))
    canvas.paste(image, (0, header))
    draw = ImageDraw.Draw(canvas)
    draw.text((8, 7), text, fill=(235, 235, 235))
    return canvas


def _row_image(input_rgb: np.ndarray, a_rgb: np.ndarray, b_rgb: np.ndarray,
               case_number: int, size: int,
               titles: tuple[str, str, str] = ("Input", "A", "B")) -> Image.Image:
    tiles = [
        _tile(input_rgb, titles[0], size),
        _tile(a_rgb, titles[1], size),
        _tile(b_rgb, titles[2], size),
    ]
    gutter = 8
    top = 30
    width = sum(t.width for t in tiles) + gutter * (len(tiles) + 1)
    height = tiles[0].height + top + gutter
    canvas = Image.new("RGB", (width, height), (12, 12, 12))
    x = gutter
    for tile in tiles:
        canvas.paste(tile, (x, top))
        x += tile.width + gutter
    draw = ImageDraw.Draw(canvas)
    draw.text((gutter, 8), f"Case {case_number:02d}", fill=(255, 210, 80))
    return canvas


def _contact_sheet(rows: list[Image.Image]) -> Image.Image:
    if not rows:
        raise ValueError("review contact sheet has no cases")
    gutter = 8
    width = max(row.width for row in rows) + gutter * 2
    height = sum(row.height for row in rows) + gutter * (len(rows) + 1) + 34
    sheet = Image.new("RGB", (width, height), (12, 12, 12))
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (gutter, 9),
        "Blinded review: Input | A | B. A/B order is shuffled per case; "
        "the key is separate.",
        fill=(235, 235, 235),
    )
    y = 34
    for row in rows:
        sheet.paste(row, (gutter, y))
        y += row.height + gutter
    return sheet


def build_review_pack(direction: str, checkpoint: str, manifest: str,
                      h5_path: str, provenance_root: str, num: int,
                      out_dir: str, count: int = 16,
                      seed: int = 20261102) -> dict:
    if direction not in {"he2dapi", "dapi2he"}:
        raise ValueError(f"unknown review direction: {direction}")
    _validate_h5(h5_path, num)
    indices = _review_indices(num, count)
    identity = _manifest_identity(manifest, checkpoint, direction, 512)
    provenance = _load_provenance(provenance_root, "val", max(indices) + 1)
    generator, is_unified, _, _ = _load_generator(checkpoint, direction, 64)
    output = Path(out_dir) / direction
    case_dir = output / "cases"
    case_dir.mkdir(parents=True, exist_ok=True)
    key = {
        "direction": direction,
        "seed": seed,
        "warning": (
            "Reviewer must not open this key until scoring is complete. "
            "Ground truth is real HEMIT label; prediction is synthetic."
        ),
        "identity": identity,
        "cases": [],
    }
    rows = []
    import h5py

    with h5py.File(h5_path, "r") as handle:
        for case_number, index in enumerate(indices, start=1):
            he = handle["he"][index]
            dapi = handle["mihc"][index, ..., 2]
            prediction = _predict(he, dapi, direction, generator, is_unified)
            gt_first, roles = _blind_pair(seed, index)
            if direction == "he2dapi":
                input_rgb = _as_display_rgb(he, dapi=False)
                gt_rgb = _as_display_rgb(dapi, dapi=True)
                pred_rgb = _as_display_rgb(prediction, dapi=True)
            else:
                input_rgb = _as_display_rgb(dapi, dapi=True)
                gt_rgb = _as_display_rgb(he, dapi=False)
                pred_rgb = _as_display_rgb(prediction, dapi=False)
            candidates = [gt_rgb, pred_rgb] if gt_first else [pred_rgb, gt_rgb]
            row = _row_image(
                input_rgb, candidates[0], candidates[1], case_number, 512
            )
            row.save(case_dir / f"case_{case_number:02d}.png")
            rows.append(row.resize((row.width // 2, row.height // 2)))
            key["cases"].append({
                "case": case_number,
                "index": index,
                "source_file": provenance[index]["source_file"],
                "group_id": provenance[index]["group_id"],
                "A": roles[0],
                "B": roles[1],
            })
            print(f"[REVIEW] {direction} case {case_number}/{len(indices)}", flush=True)
    _contact_sheet(rows).save(output / "contact_sheet.png")
    (output / "key.json").write_text(json.dumps(key, indent=2) + "\n")
    return {
        "direction": direction,
        "cases": len(indices),
        "indices": indices,
        "output": str(output),
        "contact_sheet": str(output / "contact_sheet.png"),
        "key": str(output / "key.json"),
        "checkpoint_sha256": identity["checkpoint_sha256"],
    }


def _overlay_labels(rgb: np.ndarray, labels: np.ndarray,
                    color: tuple[float, float, float]) -> np.ndarray:
    from skimage.segmentation import mark_boundaries

    marked = mark_boundaries(
        np.asarray(rgb, dtype=np.float32) / 255.0,
        np.asarray(labels),
        color=color,
        mode="thick",
    )
    return (np.clip(marked, 0, 1) * 255).astype(np.uint8)


def build_detector_review(h5_path: str, num: int, out_dir: str,
                          count: int = 16) -> dict:
    """Create a manual-review sheet for StarDist vs Otsu on real HEMIT patches."""
    _validate_h5(h5_path, num)
    indices = _review_indices(num, count)
    output = Path(out_dir)
    case_dir = output / "cases"
    case_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    cases = []
    import h5py

    with h5py.File(h5_path, "r") as handle:
        for case_number, index in enumerate(indices, start=1):
            he = handle["he"][index]
            dapi = handle["mihc"][index, ..., 2]
            dapi_stardist = segment_nuclei_stardist(dapi)
            dapi_otsu = segment_nuclei(dapi)
            he_stardist = segment_nuclei_he(he)
            dapi_rgb = _as_display_rgb(dapi, dapi=True)
            he_rgb = _as_display_rgb(he, dapi=False)
            panels = (
                _overlay_labels(dapi_rgb, dapi_otsu, (0.0, 1.0, 1.0)),
                _overlay_labels(dapi_rgb, dapi_stardist, (1.0, 0.85, 0.0)),
                _overlay_labels(he_rgb, he_stardist, (0.0, 1.0, 0.4)),
            )
            row = _row_image(
                panels[0], panels[1], panels[2], case_number, 512,
                ("DAPI + Otsu", "DAPI + StarDist", "H&E + StarDist-HE"),
            )
            row.save(case_dir / f"case_{case_number:02d}.png")
            rows.append(row.resize((row.width // 2, row.height // 2)))
            cases.append({
                "case": case_number,
                "index": index,
                "dapi_otsu_count": int(dapi_otsu.max()),
                "dapi_stardist_count": int(dapi_stardist.max()),
                "he_stardist_count": int(he_stardist.max()),
            })
            print(
                f"[DETECTOR-REVIEW] case {case_number}/{len(indices)} "
                f"otsu={cases[-1]['dapi_otsu_count']} "
                f"stardist={cases[-1]['dapi_stardist_count']} "
                f"he={cases[-1]['he_stardist_count']}",
                flush=True,
            )
    _contact_sheet(rows).save(output / "contact_sheet.png")
    key = {
        "h5": str(h5_path),
        "h5_sha256": _sha256(h5_path),
        "detectors": {
            "otsu": DETECTOR,
            "stardist_dapi": STARDIST_DETECTOR,
            "stardist_he": STARDIST_HE_DETECTOR,
        },
        "manual_scoring": (
            "Record per-case misses, splits, merges, and false nuclei for each "
            "panel. This sheet validates the evaluator, not the translator."
        ),
        "cases": cases,
    }
    (output / "key.json").write_text(json.dumps(key, indent=2) + "\n")
    return {
        "cases": len(indices),
        "indices": indices,
        "output": str(output),
        "contact_sheet": str(output / "contact_sheet.png"),
        "key": str(output / "key.json"),
        "manual_review_status": "PENDING",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--mode",
        choices=["object", "reverse", "review", "detector-review", "both"],
        default="both",
    )
    ap.add_argument("--manifest", default="resources/models/manifest.json")
    ap.add_argument("--checkpoint",
                    default="resources/models/checkpoints/he2dapi/generator_last.pt")
    ap.add_argument("--reverse-checkpoint",
                    default="resources/models/checkpoints/dapi2he/generator_epoch20.pt")
    ap.add_argument("--h5", default="data/processed/hemit_val_512.h5")
    ap.add_argument("--provenance-root", default="data/raw/hemit/extracted")
    ap.add_argument("--num", type=int, default=630)
    ap.add_argument("--sample-stride", type=int, default=1)
    ap.add_argument("--patch-size", type=int, default=512)
    ap.add_argument("--ngf", type=int, default=64)
    ap.add_argument("--per-image-out",
                    default="docs/m2_he2dapi_nuclear_object_val630_per_image.jsonl")
    ap.add_argument("--out",
                    default="docs/m2_he2dapi_nuclear_object_val630.json")
    ap.add_argument("--bootstrap", type=int, default=10000)
    ap.add_argument("--bootstrap-seed", type=int, default=20261102)
    ap.add_argument("--detector", choices=["otsu", "stardist"], default="otsu")
    ap.add_argument("--prob-thresh", type=float, default=None)
    ap.add_argument("--nms-thresh", type=float, default=None)
    ap.add_argument("--location-max-distance", type=float, default=10.0)
    ap.add_argument("--he-nuclei-h5", default=None,
                    help="H&E nuclei prior H5 aligned 1:1 with --h5; fed as "
                         "a 4th source channel for soft-prior checkpoints")
    ap.add_argument("--reverse-input-detector", choices=["otsu", "stardist"],
                    default="stardist")
    ap.add_argument("--he-detector", choices=["stardist_he"],
                    default="stardist_he")
    ap.add_argument("--max-centroid-distance", type=float, default=20.0)
    ap.add_argument("--counterfactual-stride", type=int, default=0)
    ap.add_argument("--source-extra-channels", type=str, default=None,
                    help="comma-separated H5 mihc channels fed to a dapi2he "
                         "model with extra inputs (e.g. 0 for panCK)")
    ap.add_argument("--source-extra-shift", type=int, default=0,
                    help="read extra channels from index+shift (sham control)")
    ap.add_argument(
        "--allow-unmanifested",
        action="store_true",
        help="evaluate a candidate checkpoint not pinned in the manifest; "
             "records manifest_status and original SHA/patch expectations",
    )
    ap.add_argument("--reverse-per-image-out",
                    default="docs/m2_dapi2he_nuclear_object_val630_per_image.jsonl")
    ap.add_argument("--reverse-out",
                    default="docs/m2_dapi2he_nuclear_object_val630.json")
    ap.add_argument("--review-dir", default="docs/review_m2")
    ap.add_argument("--detector-review-dir", default="docs/review_p0_3_detectors")
    ap.add_argument("--review-n", type=int, default=16)
    ap.add_argument("--review-seed", type=int, default=20261102)
    args = ap.parse_args()

    if args.mode in {"object", "both"}:
        result = evaluate_object_utility(
            args.checkpoint, args.manifest, args.h5, args.provenance_root,
            args.num, args.patch_size, args.ngf, args.per_image_out,
            args.bootstrap, args.bootstrap_seed, detector=args.detector,
            prob_thresh=args.prob_thresh, nms_thresh=args.nms_thresh,
            location_max_distance=args.location_max_distance,
            sample_stride=args.sample_stride,
            allow_unmanifested=args.allow_unmanifested,
            he_nuclei_h5=args.he_nuclei_h5,
        )
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result["aggregate"], indent=2))
        print(f"[SAVED] {out}")
    if args.mode == "detector-review":
        summary = build_detector_review(
            args.h5, args.num, args.detector_review_dir, args.review_n
        )
        print(json.dumps(summary, indent=2))
    if args.mode == "reverse":
        result = evaluate_reverse_utility(
            args.reverse_checkpoint, args.manifest, args.h5,
            args.provenance_root, args.num, args.patch_size, args.ngf,
            args.reverse_per_image_out, args.bootstrap, args.bootstrap_seed,
            args.reverse_input_detector, args.he_detector,
            args.max_centroid_distance, args.counterfactual_stride,
            args.sample_stride, allow_unmanifested=args.allow_unmanifested,
            source_extra_channels=(
                [int(c) for c in args.source_extra_channels.split(",") if c.strip()]
                if args.source_extra_channels else None
            ),
            source_extra_shift=args.source_extra_shift,
        )
        out = Path(args.reverse_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result["aggregate"], indent=2))
        print(f"[SAVED] {out}")
    if args.mode in {"review", "both"}:
        summary = [
            build_review_pack(
                "he2dapi", args.checkpoint, args.manifest, args.h5,
                args.provenance_root, args.num, args.review_dir,
                args.review_n, args.review_seed,
            ),
            build_review_pack(
                "dapi2he", args.reverse_checkpoint, args.manifest, args.h5,
                args.provenance_root, args.num, args.review_dir,
                args.review_n, args.review_seed + 1,
            ),
        ]
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
