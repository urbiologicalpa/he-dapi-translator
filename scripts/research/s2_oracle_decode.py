#!/usr/bin/env python3
"""S3-023 / D-A: one frozen, CPU-only pre-NMS oracle diagnostic.

No threshold, checkpoint, split, detector, or matching option is exposed. Use
--verify-only for input/cache checks without loading either model. Use --execute
once for the complete registered 63-patch diagnostic. Oracle output is not a
gate result and test945 is never read.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import resource
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs/research/s2_diag/eval/da"
DATE = "20261130"
RESULT_PATH = OUT_DIR / f"oracle_decode_{DATE}.json"
PER_IMAGE_PATH = OUT_DIR / f"oracle_decode_{DATE}_per_image.jsonl"
GT_OBJECTS_PATH = OUT_DIR / f"oracle_decode_{DATE}_gt_objects.jsonl"
SUMS_PATH = OUT_DIR / f"oracle_decode_{DATE}.SHA256SUMS"
CACHE_DIR = OUT_DIR / "cache"

CHECKPOINT = Path("/home/bikash/kaggle_m2cal_output/checkpoints/he2dapi_m2cal_512/checkpoint_epoch5.pt")
H5 = ROOT / "data/processed/hemit_val_registered_1024.h5"
PRIOR_H5 = ROOT / "data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5"
THRESHOLD_CONTROL = ROOT / "docs/research/m2/threshold_diagnosis.json"
DEFAULT_CONTROL = ROOT / "docs/research/m2/m2_e5_fullprior_val1024.json"
DEFAULT_PER_IMAGE = ROOT / "docs/research/m2/m2_e5_fullprior_val1024_per_image.jsonl"
EVALUATOR = ROOT / "src/models/eval_nuclear.py"
STARDIST_DIR = Path("/home/bikash/.keras/models/StarDist2D/2D_versatile_fluo/2D_versatile_fluo")
INDICES = tuple(range(0, 630, 10))
IOU_THRESHOLD = 0.5
SUPPORT_F1 = 0.32558310827399956
BOOTSTRAP = 2000
BOOTSTRAP_SEED = 20261102
RSS_TARGET_MIB = 768
RSS_HARD_MIB = 1024

RULE = (
    "S3-017-D-A-v1|fixed_checkpoint=M2-CAL-e5|split=registered-val1024|"
    "rows=0,10,...,620|n=63|GT=StarDist-2D_versatile_fluo-default-frozen|"
    "generated_prob_thresh=0.5|control=default-StarDist-NMS-on-identical-raw-candidates|"
    "one_change=GT-assisted-pre-NMS-oracle-selection|matching=Hungarian-IoU>=0.5|"
    "support=oracle_micro_F1>=0.32558310827399956_AND_default_FN_with_preNMS_match_fraction>=0.5|"
    "budget=0_T4h|RSS_target<=768MiB|RSS_hard_stop=1GiB|"
    "stop=first_complete_result_or_technical_resource_stop|"
    "forbid=threshold_grid,checkpoint_shopping,seed_shopping,test945"
)
RULE_SHA256 = "88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6"
EXPECTED_HASHES = {
    CHECKPOINT: "0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b",
    H5: "2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a",
    PRIOR_H5: "0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb",
    THRESHOLD_CONTROL: "145c11ae2b4075073dc6963b9bfc6dc1fc61d06a3ea406d82a8da70a7fbabe29",
    DEFAULT_CONTROL: "66b40ed26c4fc104055ea0553656960a2259713e702718e2387f76cfc08a0871",
    EVALUATOR: "4314a12f3f1e0d9b598e64691876b6f74200295578ea8538e8f46ddce95e3592",
}


class TechnicalStop(RuntimeError):
    """Fail closed: a technical stop is INCONCLUSIVE, never SCREEN_FAIL."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_array(array) -> str:
    import numpy as np

    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def sha256_arrays(arrays) -> str:
    import numpy as np

    digest = hashlib.sha256()
    for array in arrays:
        arr = np.ascontiguousarray(array)
        digest.update(json.dumps({"shape": arr.shape, "dtype": arr.dtype.str}, sort_keys=True).encode())
        digest.update(arr.tobytes())
    return digest.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text())


def verify_inputs() -> dict:
    if hashlib.sha256(RULE.encode("utf-8")).hexdigest() != RULE_SHA256:
        raise TechnicalStop("D-A rule-line hash mismatch")
    hashes = {}
    for path, expected in EXPECTED_HASHES.items():
        if not path.is_file():
            raise TechnicalStop(f"missing input: {path}")
        actual = sha256_file(path)
        if actual != expected:
            raise TechnicalStop(f"input hash mismatch: {path}: {actual}")
        hashes[str(path)] = actual

    threshold = read_json(THRESHOLD_CONTROL)
    protocol = threshold["protocol"]
    if (protocol["h5"], protocol["num"], protocol["stride"], protocol["patch_size"]) != (
        "data/processed/hemit_val_registered_1024.h5", 630, 10, 1024
    ):
        raise TechnicalStop("threshold-control protocol mismatch")
    expected_control = threshold["checkpoints"]["checkpoint_epoch5.pt"]["0.5"]

    default = read_json(DEFAULT_CONTROL)
    if (default["n"], default["requested_num"], default["sample_stride"]) != (63, 630, 10):
        raise TechnicalStop("default-control sampling mismatch")
    if default["checkpoint"] != str(CHECKPOINT) or default["h5_sha256"] != EXPECTED_HASHES[H5]:
        raise TechnicalStop("default-control identity mismatch")
    if default["detector"]["parameters"]["model"] != "2D_versatile_fluo":
        raise TechnicalStop("default-control detector mismatch")

    expected_rows = {}
    with DEFAULT_PER_IMAGE.open() as handle:
        for line in handle:
            row = json.loads(line)
            expected_rows[row["index"]] = row
    if tuple(sorted(expected_rows)) != INDICES:
        raise TechnicalStop("default per-image control rows are not the registered 63")

    thresholds_path = STARDIST_DIR / "thresholds.json"
    if not thresholds_path.is_file():
        raise TechnicalStop("local StarDist thresholds are unavailable; network fallback forbidden")
    thresholds = read_json(thresholds_path)
    if thresholds != {"prob": 0.479071463157368, "nms": 0.3}:
        raise TechnicalStop(f"frozen GT detector defaults differ: {thresholds}")
    for name in ("config.json", "weights_best.h5", "thresholds.json"):
        path = STARDIST_DIR / name
        if not path.is_file():
            raise TechnicalStop(f"missing local StarDist resource: {path}")
        hashes[str(path)] = sha256_file(path)
    hashes[str(DEFAULT_PER_IMAGE)] = sha256_file(DEFAULT_PER_IMAGE)
    hashes[str(Path(__file__).resolve())] = sha256_file(Path(__file__).resolve())
    return {
        "hashes": hashes,
        "expected_control": expected_control,
        "expected_rows": expected_rows,
        "gt_defaults": thresholds,
        "cache_npz_rows": len(tuple(CACHE_DIR.glob("row_*.npz"))) if CACHE_DIR.is_dir() else 0,
    }


def meminfo_mb() -> dict:
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        if key in {"MemAvailable", "SwapFree"}:
            values[key] = int(value.strip().split()[0]) / 1024.0
    return values


def rss_mb() -> tuple[float, float]:
    pages = int(Path("/proc/self/statm").read_text().split()[1])
    current = pages * os.sysconf("SC_PAGE_SIZE") / (1024 ** 2)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    return current, peak


def check_resources(initial: bool = False) -> None:
    if initial:
        mem = meminfo_mb()
        if mem.get("MemAvailable", 0) < 800 or mem.get("SwapFree", 0) < 200:
            raise TechnicalStop(f"memory envelope failed before model load: {mem}")
    current, peak = rss_mb()
    if max(current, peak) > RSS_HARD_MIB:
        raise TechnicalStop(f"RSS hard stop exceeded: current={current:.1f} MiB peak={peak:.1f} MiB")
    if current > RSS_TARGET_MIB:
        print(f"[WARN] RSS target exceeded: {current:.1f} MiB", file=sys.stderr, flush=True)


def object_iou(gt, pred):
    import numpy as np

    gt_count = int(gt.max())
    pred_count = int(pred.max())
    if not gt_count or not pred_count:
        return np.zeros((gt_count, pred_count), dtype=np.float64)
    stride = pred_count + 1
    gt_area = np.bincount(gt.ravel(), minlength=gt_count + 1)
    pred_area = np.bincount(pred.ravel(), minlength=pred_count + 1)
    pairs = gt.ravel().astype(np.int64) * stride + pred.ravel().astype(np.int64)
    overlap = np.bincount(pairs, minlength=(gt_count + 1) * stride).reshape(
        gt_count + 1, stride
    )[1:, 1:]
    union = gt_area[1:, None] + pred_area[None, 1:] - overlap
    return np.divide(overlap, union, out=np.zeros_like(overlap, dtype=np.float64), where=union > 0)


def accepted_assignment(iou):
    import numpy as np
    from scipy.optimize import linear_sum_assignment

    if iou.shape[0] == 0 or iou.shape[1] == 0:
        empty = np.zeros(0, dtype=np.int64)
        return empty, empty, empty
    gt_idx, pred_idx = linear_sum_assignment(-iou)
    keep = iou[gt_idx, pred_idx] >= IOU_THRESHOLD
    return gt_idx[keep], pred_idx[keep], iou[gt_idx[keep], pred_idx[keep]]


def raw_candidate_iou(gt, points, dist):
    import numpy as np
    from skimage.draw import polygon
    from stardist.geometry.geom2d import dist_to_coord

    gt_count = int(gt.max())
    gt_area = np.bincount(gt.ravel(), minlength=gt_count + 1)[1:]
    coord = dist_to_coord(dist, points)
    iou = np.zeros((gt_count, len(points)), dtype=np.float32)
    areas = np.zeros(len(points), dtype=np.int64)
    matches = [[] for _ in range(gt_count)]
    for candidate, (cy, cx) in enumerate(coord):
        rr, cc = polygon(cy, cx, shape=gt.shape)
        areas[candidate] = len(rr)
        if not len(rr):
            continue
        overlap = np.bincount(gt[rr, cc], minlength=gt_count + 1)[1:]
        union = gt_area + areas[candidate] - overlap
        values = np.divide(overlap, union, out=np.zeros(gt_count, dtype=np.float64), where=union > 0)
        iou[:, candidate] = values
        for gt_idx in np.flatnonzero(values >= IOU_THRESHOLD):
            matches[int(gt_idx)].append(candidate)
    return iou, areas, matches


def areas(labels):
    import numpy as np

    count = int(labels.max())
    return np.bincount(labels.ravel(), minlength=count + 1)[1:].astype(np.int64)


def summarize(rows: list[dict], arm: str) -> dict:
    import numpy as np

    gt = np.asarray([row["gt_count"] for row in rows], dtype=np.float64)
    pred = np.asarray([row[f"{arm}_pred_count"] for row in rows], dtype=np.float64)
    tp = sum(row[f"{arm}_tp"] for row in rows)
    fp = sum(row[f"{arm}_fp"] for row in rows)
    fn = sum(row[f"{arm}_fn"] for row in rows)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    micro_f1 = 2 * precision * recall / (precision + recall) if precision and recall else None
    out = {
        "total_gt_objects": int(gt.sum()),
        "total_pred_objects": int(pred.sum()),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "micro_precision": precision,
        "micro_recall": recall,
        "micro_F1": micro_f1,
        "mean_F1": float(np.mean([row[f"{arm}_F1"] for row in rows])),
        "mean_location_F1": float(np.mean([row[f"{arm}_location_F1"] for row in rows])),
        "mean_count_error": float(np.mean(np.abs(pred - gt) / gt)),
        "count_density_pearson": float(np.corrcoef(gt, pred)[0, 1]) if gt.std() and pred.std() else None,
        "mean_split_rate": float(np.mean([row[f"{arm}_split_rate"] for row in rows])),
        "mean_merge_rate": float(np.mean([row[f"{arm}_merge_rate"] for row in rows])),
        "mean_pred_p99": float(np.mean([row["pred_p99"] for row in rows])),
        "blank_output_rate": float(np.mean([row["blank_output"] for row in rows])),
    }
    if arm == "default":
        recovered = sum(row["default_fn_with_pre_nms_match"] for row in rows)
        out["default_fn_with_pre_nms_candidate"] = recovered
        out["default_fn_with_pre_nms_candidate_fraction"] = recovered / fn if fn else None
    return out


def grouped_bootstrap(rows: list[dict]) -> dict:
    import numpy as np

    names = (
        "micro_F1", "mean_location_F1", "mean_count_error", "count_density_pearson",
        "mean_split_rate", "mean_merge_rate", "mean_pred_p99", "blank_output_rate",
        "default_fn_with_pre_nms_candidate_fraction",
    )
    groups = sorted({row["group_id"] for row in rows})
    indices = [np.asarray([i for i, row in enumerate(rows) if row["group_id"] == group]) for group in groups]
    samples = {(arm, name): [] for arm in ("default", "oracle") for name in names}
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    for _ in range(BOOTSTRAP):
        chosen = rng.integers(0, len(indices), len(indices))
        selected = [rows[i] for group in chosen for i in indices[group]]
        for arm in ("default", "oracle"):
            summary = summarize(selected, arm)
            for name in names:
                value = summary.get(name)
                if value is not None and math.isfinite(value):
                    samples[(arm, name)].append(value)
    return {
        "method": "source-group cluster bootstrap percentile 95% CI",
        "resamples": BOOTSTRAP,
        "seed": BOOTSTRAP_SEED,
        "intervals": {
            f"{arm}.{name}": [float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))]
            for (arm, name), values in samples.items() if values
        },
    }


def atomic_json(path: Path, value) -> None:
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    os.replace(temp, path)


def execute(verified: dict) -> None:
    import h5py
    import numpy as np
    import torch
    from csbdeep.utils import normalize
    from stardist.geometry.geom2d import dist_to_coord, polygons_to_label
    from stardist.models import StarDist2D
    from stardist.nms import non_maximum_suppression_sparse
    from src.models.eval_nuclear import _load_generator, _match_centroids, _match_objects, _predict
    from src.models.eval_offline import _load_provenance

    for path in (RESULT_PATH, PER_IMAGE_PATH, GT_OBJECTS_PATH, SUMS_PATH):
        if path.exists():
            raise TechnicalStop(f"refusing to overwrite result artifact: {path}")
    check_resources(initial=True)
    torch.set_num_threads(1)
    model = StarDist2D(None, name=STARDIST_DIR.name, basedir=str(STARDIST_DIR.parent))
    if float(model.thresholds.prob) != verified["gt_defaults"]["prob"] or float(model.thresholds.nms) != 0.3:
        raise TechnicalStop("loaded StarDist thresholds differ from frozen GT defaults")
    generator, is_unified, checkpoint_data, _ = _load_generator(str(CHECKPOINT), "he2dapi", 64)
    del checkpoint_data
    provenance = _load_provenance(str(ROOT / "data/raw/hemit/extracted"), "val", 630)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    check_resources()

    rows = []
    cache_artifacts = []
    started = time.monotonic()
    per_temp = PER_IMAGE_PATH.with_suffix(".jsonl.tmp")
    gt_temp = GT_OBJECTS_PATH.with_suffix(".jsonl.tmp")
    with h5py.File(H5, "r") as h5, h5py.File(PRIOR_H5, "r") as prior, per_temp.open("x") as per_sink, gt_temp.open("x") as gt_sink:
        if h5["he"].shape[0] < 630 or h5["mihc"].shape[0] < 630 or prior["he_nuclei"].shape[0] != 630:
            raise TechnicalStop("registered input/prior row mismatch")
        for position, index in enumerate(INDICES, 1):
            expected = verified["expected_rows"][index]
            cache_path = CACHE_DIR / f"row_{index:06d}.npz"
            he = h5["he"][index]
            dapi = h5["mihc"][index, ..., 2]
            prior_array = prior["he_nuclei"][index]
            reused = cache_path.exists()
            if reused:
                with np.load(cache_path, allow_pickle=False) as cached:
                    metadata = json.loads(cached["metadata_json"].item())
                    generated = cached["generated"].copy()
                    gt_labels = cached["gt_labels"].copy()
                    points = cached["raw_points"].copy()
                    prob = cached["raw_prob"].copy()
                    dist = cached["raw_dist"].copy()
                required_meta = {
                    "index": index,
                    "rule_sha256": RULE_SHA256,
                    "checkpoint_sha256": EXPECTED_HASHES[CHECKPOINT],
                    "h5_sha256": EXPECTED_HASHES[H5],
                    "prior_sha256": EXPECTED_HASHES[PRIOR_H5],
                    "script_sha256": verified["hashes"][str(Path(__file__).resolve())],
                    "generated_sha256": expected["prediction_sha256"],
                    "generated_prob_thresh": 0.5,
                    "nms_thresh": 0.3,
                }
                if any(metadata.get(key) != value for key, value in required_meta.items()):
                    raise TechnicalStop(f"cache identity mismatch at row {index}")
                if sha256_array(generated) != expected["prediction_sha256"]:
                    raise TechnicalStop(f"cached generated-image hash mismatch at row {index}")
                if metadata.get("raw_arrays_sha256") != sha256_arrays((points, prob, dist)):
                    raise TechnicalStop(f"cached raw-candidate hash mismatch at row {index}")
                if metadata.get("gt_labels_sha256") != sha256_array(gt_labels):
                    raise TechnicalStop(f"cached GT-label hash mismatch at row {index}")
            else:
                generated = _predict(he, dapi, "he2dapi", generator, is_unified, source_extra=[prior_array])
                generated_sha = sha256_array(generated)
                if generated_sha != expected["prediction_sha256"]:
                    raise TechnicalStop(f"generated-image control hash mismatch at row {index}")
                if float(np.std(dapi.astype(np.float32))) < 1.0:
                    raise TechnicalStop(f"unexpected degenerate real DAPI at row {index}")
                gt_labels, _ = model.predict_instances(
                    normalize(dapi.astype(np.float32), 1, 99.8), n_tiles=(1, 1), show_tile_progress=False
                )
                gt_labels = gt_labels.astype(np.int32)
                prob, dist, points = model.predict_sparse(
                    normalize(generated.astype(np.float32), 1, 99.8), prob_thresh=0.5,
                    n_tiles=(1, 1), show_tile_progress=False,
                )
                metadata = {
                    "index": index,
                    "rule_sha256": RULE_SHA256,
                    "checkpoint_sha256": EXPECTED_HASHES[CHECKPOINT],
                    "h5_sha256": EXPECTED_HASHES[H5],
                    "prior_sha256": EXPECTED_HASHES[PRIOR_H5],
                    "script_sha256": verified["hashes"][str(Path(__file__).resolve())],
                    "generated_sha256": generated_sha,
                    "raw_arrays_sha256": sha256_arrays((points, prob, dist)),
                    "gt_labels_sha256": sha256_array(gt_labels),
                    "generated_prob_thresh": 0.5,
                    "nms_thresh": 0.3,
                }
                cache_tmp = cache_path.with_suffix(".tmp")
                with cache_tmp.open("xb") as handle:
                    np.savez_compressed(
                        handle, metadata_json=np.array(json.dumps(metadata, sort_keys=True)),
                        generated=generated, gt_labels=gt_labels,
                        raw_points=points, raw_prob=prob, raw_dist=dist,
                    )
                os.replace(cache_tmp, cache_path)
            if generated.shape != (1024, 1024) or gt_labels.shape != generated.shape:
                raise TechnicalStop(f"image/label shape mismatch at row {index}")
            if int(gt_labels.max()) != expected["gt_count"]:
                raise TechnicalStop(f"GT control count mismatch at row {index}")
            if points.shape != (len(prob), 2) or dist.shape != (len(prob), 32):
                raise TechnicalStop(f"raw-candidate shape mismatch at row {index}")
            cache_sha = sha256_file(cache_path)
            cache_artifacts.append({"path": str(cache_path.relative_to(ROOT)), "sha256": cache_sha})

            # The control is decoded from these exact arrays. A separate canonical
            # predict_instances call proves sparse/raw/NMS/label parity per patch.
            nms_points, nms_prob, nms_dist, _ = non_maximum_suppression_sparse(
                dist, prob, points, nms_thresh=0.3, verbose=False
            )
            default_labels = polygons_to_label(nms_dist, nms_points, shape=generated.shape, prob=nms_prob)
            normalized = normalize(generated.astype(np.float32), 1, 99.8)
            direct_labels, direct = model.predict_instances(
                normalized, prob_thresh=0.5, nms_thresh=0.3,
                n_tiles=(1, 1), show_tile_progress=False,
            )
            parity = (
                np.array_equal(default_labels, direct_labels)
                and np.array_equal(nms_points, direct["points"])
                and np.array_equal(nms_prob, direct["prob"])
                and np.array_equal(dist_to_coord(nms_dist, nms_points), direct["coord"])
            )
            if not parity:
                raise TechnicalStop(f"raw-candidate/default control parity failed at row {index}")

            iou, candidate_areas, candidate_matches = raw_candidate_iou(gt_labels, points, dist)
            raw_gt, raw_pred, _ = accepted_assignment(iou)
            selected = np.asarray(raw_pred, dtype=np.int64)
            oracle_labels = polygons_to_label(
                dist[selected], points[selected], shape=generated.shape, prob=prob[selected]
            )
            default_match = _match_objects(gt_labels, default_labels)
            oracle_match = _match_objects(gt_labels, oracle_labels)
            default_location = _match_centroids(gt_labels, default_labels, 10.0)
            oracle_location = _match_centroids(gt_labels, oracle_labels, 10.0)
            default_iou = object_iou(gt_labels, default_labels)
            oracle_iou = object_iou(gt_labels, oracle_labels)
            default_gt, default_pred, default_match_iou = accepted_assignment(default_iou)
            oracle_gt, oracle_pred, oracle_match_iou = accepted_assignment(oracle_iou)
            default_map = {int(g): (int(p), float(v)) for g, p, v in zip(default_gt, default_pred, default_match_iou)}
            oracle_map = {int(g): (int(p), float(v)) for g, p, v in zip(oracle_gt, oracle_pred, oracle_match_iou)}
            raw_map = {int(g): int(p) for g, p in zip(raw_gt, raw_pred)}
            gt_areas = areas(gt_labels)
            default_areas = areas(default_labels)
            oracle_areas = areas(oracle_labels)
            default_fn = set(range(int(gt_labels.max()))) - set(default_map)
            recovered = sum(bool(candidate_matches[g]) for g in default_fn)

            row = {
                "index": index,
                "source_file": provenance[index]["source_file"],
                "group_id": provenance[index]["group_id"],
                "cache_reused": reused,
                "cache_sha256": cache_sha,
                "generated_sha256": expected["prediction_sha256"],
                "raw_arrays_sha256": sha256_arrays((points, prob, dist)),
                "gt_labels_sha256": sha256_array(gt_labels),
                "raw_candidate_count": len(points),
                "default_nms_retained_count": len(nms_points),
                "oracle_selected_candidate_count": len(selected),
                "gt_count": int(gt_labels.max()),
                "default_fn_with_pre_nms_match": recovered,
                "default_fn_without_pre_nms_match": len(default_fn) - recovered,
                "pred_p99": float(np.percentile(generated.astype(np.float32), 99)),
                "pred_max": float(generated.max()),
                "blank_output": bool(float(generated.max()) < 2.0),
                "control_raw_direct_parity": True,
                "gt_instance_areas": gt_areas.tolist(),
                "default_instance_areas": default_areas.tolist(),
                "oracle_instance_areas": oracle_areas.tolist(),
            }
            for arm, matched, location in (
                ("default", default_match, default_location),
                ("oracle", oracle_match, oracle_location),
            ):
                for key in ("pred_count", "tp", "fp", "fn", "F1", "split_rate", "merge_rate"):
                    row[f"{arm}_{key}"] = matched[key]
                row[f"{arm}_location_F1"] = location["location_F1"]
            rows.append(row)
            per_sink.write(json.dumps(row, allow_nan=False) + "\n")
            per_sink.flush()

            for gt_idx in range(int(gt_labels.max())):
                matches = [
                    {
                        "raw_candidate": candidate + 1,
                        "probability": float(prob[candidate]),
                        "iou": float(iou[gt_idx, candidate]),
                        "candidate_area_px": int(candidate_areas[candidate]),
                        "oracle_selected": raw_map.get(gt_idx) == candidate,
                    }
                    for candidate in candidate_matches[gt_idx]
                ]
                default_pair = default_map.get(gt_idx)
                oracle_pair = oracle_map.get(gt_idx)
                record = {
                    "index": index,
                    "group_id": row["group_id"],
                    "gt_label": gt_idx + 1,
                    "gt_area_px": int(gt_areas[gt_idx]),
                    "default_fn": gt_idx in default_fn,
                    "default_match": None if default_pair is None else {
                        "pred_label": default_pair[0] + 1,
                        "iou": default_pair[1],
                        "pred_area_px": int(default_areas[default_pair[0]]),
                    },
                    "default_fn_with_pre_nms_candidate": gt_idx in default_fn and bool(matches),
                    "pre_nms_candidate_count_iou_ge_0_5": len(matches),
                    "pre_nms_matches": matches,
                    "oracle_selected_raw_candidate": None if gt_idx not in raw_map else raw_map[gt_idx] + 1,
                    "oracle_match": None if oracle_pair is None else {
                        "pred_label": oracle_pair[0] + 1,
                        "iou": oracle_pair[1],
                        "pred_area_px": int(oracle_areas[oracle_pair[0]]),
                    },
                }
                gt_sink.write(json.dumps(record, allow_nan=False) + "\n")
            gt_sink.flush()
            print(f"[D-A] {position}/63 row={index} raw={len(points)} default_FN={len(default_fn)} recovered={recovered}", flush=True)
            check_resources()
            del he, dapi, prior_array, generated, gt_labels, points, prob, dist, iou, default_iou, oracle_iou

    if len(rows) != 63:
        raise TechnicalStop(f"incomplete diagnostic: {len(rows)}/63")
    default_summary = summarize(rows, "default")
    oracle_summary = summarize(rows, "oracle")
    control_keys = {
        "micro_f1": "micro_F1",
        "micro_precision": "micro_precision",
        "micro_recall": "micro_recall",
        "mean_count_error": "mean_count_error",
        "density_r": "count_density_pearson",
        "mean_split_rate": "mean_split_rate",
        "mean_merge_rate": "mean_merge_rate",
    }
    control_checks = {}
    for old_key, new_key in control_keys.items():
        expected_value = verified["expected_control"][old_key]
        actual_value = default_summary[new_key]
        control_checks[old_key] = {
            "expected": expected_value,
            "actual": actual_value,
            "delta": actual_value - expected_value,
            "pass": math.isclose(actual_value, expected_value, rel_tol=1e-12, abs_tol=1e-12),
        }
    control_pass = all(item["pass"] for item in control_checks.values())
    f1_pass = oracle_summary["micro_F1"] is not None and oracle_summary["micro_F1"] >= SUPPORT_F1
    recovery = default_summary["default_fn_with_pre_nms_candidate_fraction"]
    recovery_pass = recovery is not None and recovery >= 0.5
    decision = "INCONCLUSIVE" if not control_pass else ("SUPPORT_DECODER_RECOVERABLE_LOSS" if f1_pass and recovery_pass else "SCREEN_FAIL")

    by_source = []
    for group in sorted({row["group_id"] for row in rows}):
        group_rows = [row for row in rows if row["group_id"] == group]
        by_source.append({
            "group_id": group,
            "n": len(group_rows),
            "default": summarize(group_rows, "default"),
            "oracle": summarize(group_rows, "oracle"),
        })
    os.replace(per_temp, PER_IMAGE_PATH)
    os.replace(gt_temp, GT_OBJECTS_PATH)
    result = {
        "task": "S3-023 / D-A",
        "status": decision,
        "diagnostic_only": True,
        "gate_result": None,
        "interpretation": "GT-assisted upper bound only; never a gate result, selected checkpoint, or deployable decoder.",
        "rule": RULE,
        "rule_sha256": RULE_SHA256,
        "protocol": {
            "split": "registered val1024",
            "indices": list(INDICES),
            "n": 63,
            "detector": "StarDist 2D_versatile_fluo",
            "gt_prob_thresh": verified["gt_defaults"]["prob"],
            "generated_prob_thresh": 0.5,
            "nms_thresh": 0.3,
            "matching": "one-to-one Hungarian assignment, IoU >= 0.5",
            "oracle_selection": "Hungarian GT/raw-candidate IoU assignment; retain accepted raw candidates; standard StarDist polygon rendering; final Hungarian rescoring",
            "control": "default sparse StarDist NMS on identical raw arrays, with per-row direct predict_instances parity",
            "bootstrap": {"groups": "source", "resamples": BOOTSTRAP, "seed": BOOTSTRAP_SEED},
        },
        "input_sha256": verified["hashes"],
        "control_parity": {"pass": control_pass, "checks": control_checks},
        "default": default_summary,
        "oracle": oracle_summary,
        "by_source": by_source,
        "grouped_bootstrap": grouped_bootstrap(rows),
        "support_rule": {
            "oracle_micro_F1_threshold": SUPPORT_F1,
            "oracle_micro_F1_pass": f1_pass,
            "default_FN_pre_nms_match_fraction_threshold": 0.5,
            "default_FN_pre_nms_match_fraction_pass": recovery_pass,
            "both_required": True,
        },
        "artifacts": {
            "per_image": {"path": str(PER_IMAGE_PATH.relative_to(ROOT)), "sha256": sha256_file(PER_IMAGE_PATH)},
            "gt_objects": {"path": str(GT_OBJECTS_PATH.relative_to(ROOT)), "sha256": sha256_file(GT_OBJECTS_PATH)},
            "cache": cache_artifacts,
        },
        "resource": {
            "cpu_only": True,
            "gpu_t4h": 0,
            "rss_target_mib": RSS_TARGET_MIB,
            "rss_hard_stop_mib": RSS_HARD_MIB,
            "peak_rss_mib": rss_mb()[1],
            "runtime_seconds": time.monotonic() - started,
        },
        "evaluated": datetime.now(timezone.utc).isoformat(),
        "test945": "not_read",
    }
    atomic_json(RESULT_PATH, result)
    sum_lines = [
        f"{sha256_file(path)}  {path.relative_to(ROOT)}"
        for path in (RESULT_PATH, PER_IMAGE_PATH, GT_OBJECTS_PATH, Path(__file__).resolve())
    ]
    SUMS_PATH.write_text("\n".join(sum_lines) + "\n")
    print(json.dumps({"status": decision, "result": str(RESULT_PATH), "sha256": sha256_file(RESULT_PATH)}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true", help="hash inputs and audit cache; no model load")
    mode.add_argument("--execute", action="store_true", help="execute the frozen 63-patch diagnostic once")
    args = parser.parse_args()
    verified = verify_inputs()
    if args.verify_only:
        print(json.dumps({
            "status": "INPUT_HASHES_VERIFIED",
            "rows": list(INDICES),
            "cache_npz_rows": verified["cache_npz_rows"],
            "generated_images_and_raw_candidates_cached": verified["cache_npz_rows"] == 63,
            "hashes": verified["hashes"],
        }, indent=2))
        return
    execute(verified)


if __name__ == "__main__":
    try:
        main()
    except TechnicalStop as exc:
        print(f"[INCONCLUSIVE: TECHNICAL STOP] {exc}", file=sys.stderr)
        raise SystemExit(2)
