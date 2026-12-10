#!/usr/bin/env python3
"""S3-042/R3A: immutable cached-output failure audit, with fail-closed inventory.

Preparation/verify mode reads JSON, PNG headers, and HDF5 metadata only. Execution
never performs inference or loads a model. Because the registered raw val1024
prediction cache is absent, the fixed execution emits CACHE_INCOMPLETE and limits
analysis to P0.5 metrics and the four P0.6 localization-only atlas cases.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import struct
import sys

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research/s4/reverse/r3a"
DATE = "20261208"
RESULT = OUT / f"r3a_{DATE}.json"
PER_IMAGE = OUT / f"r3a_{DATE}_per_image.jsonl"
MANIFEST = OUT / f"run_manifest_{DATE}.json"
SHA_SUMS = OUT / f"r3a_{DATE}.SHA256SUMS"
RUNNER = ROOT / "scripts/research/s4_r3a.py"
LAUNCHER = ROOT / "scripts/research/s4_r3a.sh"
PREP = OUT / "PREP.md"
P05_DIR = ROOT / "docs/p0_5"
P06_DIR = ROOT / "docs/p0_6"
PREDICTION_DIR = P05_DIR / "reverse_stage25b_e20_1024_predictions"
H5 = ROOT / "data/processed/hemit_val_1024.h5"
P05_SUMMARY = P05_DIR / "reverse_stage25b_e20_1024.json"
P05_ROWS = P05_DIR / "reverse_stage25b_e20_1024_per_image.jsonl"
P06_MAP = P06_DIR / "dapi2he_failure_map.json"
MANUAL_SHEET = P06_DIR / "manual_review_sheet.csv"
R1B_MANIFEST = ROOT / "docs/research/s4/reverse/r1b/run_manifest_20261207.json"
R1B_PREDICTIONS = ROOT / "docs/research/s4/reverse/r1b/predictions_20261207"
EXPECTED_INDICES = list(range(0, 630, 10))
SELECTED_SHA = "8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c"
H5_SHA = "6039e5aa6073d905e0cb7c9fe5c106fae6c2c8f44662d8495828c93bba7066f4"
RSS_LIMIT_MIB = 512
WALL_CAP_SECONDS = 30 * 60
BOOTSTRAP_RESAMPLES = 2000
BOOTSTRAP_SEED = 20261102
HUMAN_FIELDS = (
    "nuclear_fidelity_1to5", "artifact_severity_1to5", "hallucination_1to5",
    "display_issue_yes_no", "notes",
)
RULE = (
    "S3-032-R3A-v1|artifact=selected_reverse_P0.5_val63_1024_and_P0.6_cached_outputs_only|"
    "change=none_offline_measurement|control=paired_real_HE_on_identical_unregistered_rows_and_registration_state|"
    "audit=all_63_stratified_descriptives_plus_4_preexisting_worst_cases_not_population_estimates|"
    "readouts=nuclear_omission_invention_displacement_color_saturation_blur_white_black_periodic_artifacts|"
    "gate=complete_counts_rates_grouped_CIs_and_unscored_human_fields_left_blank_no_absence_claim|"
    "RSS<=768MiB|wall_stop=2h|budget=0_T4h|stop=one_fixed_cached_audit_or_technical_stop|"
    "blind_key=sealed|test945=sealed"
)
RULE_SHA256 = "e45139930b4e70efe2d775a0c5ebccdf0a7556ae1a80c5075cbed5f7be5e5a68"
GATE_RULE = (
    "PROMOTE_CANDIDATE requires complete 63/63 raw cached selected-generator val1024 "
    "predictions and complete counts/rates/grouped CIs; any missed gate item is "
    "DO_NOT_PROMOTE. If 63/63 raw predictions are unavailable, emit CACHE_INCOMPLETE "
    "and limit the report to reproducible P0.5 metrics and the P0.6 atlas. Zero flags "
    "are not zero hallucination; four worst cases are localization only."
)
INPUT_SHA256 = {
    "data/processed/hemit_val_1024.h5": H5_SHA,
    "docs/p0_5/reverse_stage25b_e20_1024.json": "3b34f99e24adbee6d2edadd5683400f35891133c1aa9e93e1ced1053e7f1f956",
    "docs/p0_5/reverse_stage25b_e20_1024_per_image.jsonl": "c4fb22bee2f261ed0bdd87af3e377dfca0bc5e01ef85080ea5a9361b7dcf737e",
    "docs/p0_6/dapi2he_failure_map.json": "c9169885be2f8e468df664adcd8adac3826ef473f20091ad60fc3b2a0df60219",
    "docs/p0_6/index.json": "6e8575e9ca873012183c3270910253699cfe70f9c94e80f7aca7fc5b27136b50",
    "docs/p0_6/manual_review_sheet.csv": "ad6e9d226925c8123f615add05e156b1289f9f83642f50db7f7b6297adaddf7a",
    "docs/p0_6/dapi2he_atlas.png": "4d94215cc5ba5b83c85fd69a9eba9e8276a4a4cebc542c96913c62027d1c8560",
    "docs/p0_6/dapi2he_case_01.png": "a6faf493f1c310dc49c9757ae054c49947a7697f417ad985104069b84da211d1",
    "docs/p0_6/dapi2he_case_02.png": "62036a341d1de8387e48b1c5a22637b876719123ed74829e99d76bddff44cbe8",
    "docs/p0_6/dapi2he_case_03.png": "a7abba5aad4c5594a6e7c657523d2e9fb4b74cdc05590ab7c326355934c8d25f",
    "docs/p0_6/dapi2he_case_04.png": "892a69ffb4c1be520ef122892d877972e9a56e59bf707fcb04ab89bcb9d4faef",
    "docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md": "86708eea894f538c7da83966b503a8d3fdcc152043cfc98204c524afa28a49f2",
    "docs/research/s4/reverse/r1b/run_manifest_20261207.json": "bcb3a4f8d2302e47701604ebd0db6e304cafaa1499ee6a799f573a8749308447",
}


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def read_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def atomic_text(path: Path, text: str) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("x", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.link(temporary, path)
    finally:
        temporary.unlink()
    if temporary.exists() or not path.is_file():
        raise RuntimeError(f"atomic output failed: {path}")


def atomic_json(path: Path, payload: dict) -> None:
    atomic_text(path, json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n")


def output_paths() -> list[Path]:
    return [RESULT, PER_IMAGE, MANIFEST, SHA_SUMS]


def assert_outputs_absent() -> None:
    for path in output_paths():
        for candidate in (path, path.with_name(path.name + ".tmp")):
            if candidate.exists():
                raise FileExistsError(f"R3A fixed output/resume refused: {candidate}")


def png_header(path: Path) -> dict:
    # IHDR only: no IDAT inflation, decoding, or image-array allocation.
    with path.open("rb") as handle:
        header = handle.read(33)
    if len(header) != 33 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"invalid PNG header: {path}")
    width, height, depth, color, compression, filtering, interlace = struct.unpack(
        ">IIBBBBB", header[16:29]
    )
    return {
        "width": width, "height": height, "bit_depth": depth,
        "color_type": color, "compression": compression,
        "filter": filtering, "interlace": interlace,
        "pixel_array_loaded": False,
    }


def h5_metadata() -> dict:
    with h5py.File(H5, "r") as handle:
        if "he" not in handle or "mihc" not in handle:
            raise ValueError("val1024 H5 lacks paired he/mihc datasets")
        he = handle["he"]
        mihc = handle["mihc"]
        metadata = {
            "he_shape": list(he.shape), "he_dtype": str(he.dtype),
            "mihc_shape": list(mihc.shape), "mihc_dtype": str(mihc.dtype),
            "image_arrays_loaded": 0,
        }
    if metadata["he_shape"] != [630, 1024, 1024, 3] or metadata["he_dtype"] != "uint8":
        raise ValueError(f"unexpected paired real H&E metadata: {metadata}")
    if metadata["mihc_shape"] != [630, 1024, 1024, 3]:
        raise ValueError(f"unexpected mihc metadata: {metadata}")
    metadata["paired_real_he_available_for_selected_rows"] = len(EXPECTED_INDICES)
    return metadata


def verify_manual_fields_blank() -> None:
    with MANUAL_SHEET.open("r", encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["direction"] == "dapi2he"]
    if len(rows) != 4:
        raise ValueError("P0.6 reverse manual sheet does not contain exactly four rows")
    for row in rows:
        if any((row.get(field) or "").strip() for field in HUMAN_FIELDS):
            raise ValueError("manual fields are no longer blank; frozen prep binding changed")


def validate_metrics(summary: dict, rows: list[dict], failure_map: dict) -> None:
    if summary.get("n") != 63 or summary.get("split") != "val":
        raise ValueError("P0.5 is not val63")
    if summary.get("requested_num") != 630 or summary.get("sample_stride") != 10:
        raise ValueError("P0.5 sampling is not num630/stride10")
    if summary.get("h5") != rel(H5) or summary.get("h5_sha256") != H5_SHA:
        raise ValueError("P0.5 H5 identity mismatch")
    if summary.get("checkpoint_sha256") != SELECTED_SHA:
        raise ValueError("P0.5 selected-generator identity mismatch")
    if summary.get("manifest_status") != "UNMANIFESTED_OR_MISMATCH":
        raise ValueError("P0.5 1024/512 manifest limitation changed")
    if [row.get("index") for row in rows] != EXPECTED_INDICES:
        raise ValueError("P0.5 rows do not exactly match unregistered val1024/63")
    for row in rows:
        if not row.get("group_id") or not row.get("prediction_sha256"):
            raise ValueError("P0.5 row lacks group or prediction hash")
        if row["input_nuclei_count"] != row["gt_count"]:
            raise ValueError("P0.5 input count mismatch")
        if row["pred_he_nuclei_count"] != row["pred_count"]:
            raise ValueError("P0.5 prediction count mismatch")
        if row["tp"] + row["fp"] != row["pred_count"] or row["tp"] + row["fn"] != row["gt_count"]:
            raise ValueError("P0.5 matching counts are inconsistent")
    if failure_map.get("n") != 63 or failure_map.get("jsonl") != rel(P05_ROWS):
        raise ValueError("P0.6 map is not bound to selected P0.5 rows")
    atlas = failure_map.get("atlas") or []
    expected = [(1, 200), (2, 190), (3, 10), (4, 180)]
    if [(case.get("case"), case.get("index")) for case in atlas] != expected:
        raise ValueError("P0.6 four pre-existing worst cases changed")
    by_index = {row["index"]: row for row in rows}
    for case in atlas:
        row = by_index[case["index"]]
        if case["group_id"] != row["group_id"] or case["source_file"] != row["source_file"]:
            raise ValueError("P0.6 atlas row identity mismatch")
        for name, value in case["metrics"].items():
            if not math.isclose(float(value), float(row[name]), rel_tol=0, abs_tol=1e-12):
                raise ValueError(f"P0.6 atlas metric mismatch: {name}")


def cache_inventory() -> dict:
    if PREDICTION_DIR.exists():
        raise RuntimeError(f"unregistered raw cache appeared after preparation: {PREDICTION_DIR}")
    raw_candidates = []
    for directory in (P05_DIR, P06_DIR):
        for path in directory.iterdir():
            if path.suffix.lower() in {".npy", ".npz", ".tif", ".tiff"}:
                raw_candidates.append(rel(path))
    if raw_candidates:
        raise RuntimeError(f"unregistered raw cache candidates: {raw_candidates}")
    r1b = read_json(R1B_MANIFEST)
    r1b_h5 = str(r1b.get("static_binding", {}).get("input_and_source_sha256", {}))
    if r1b.get("n") != 630 or "hemit_val_512.h5" not in r1b_h5:
        raise ValueError("R1-B exclusion metadata no longer proves val512/630")
    r1b_files = sorted(path.name for path in R1B_PREDICTIONS.iterdir() if path.suffix == ".npy")
    return {
        "registration_state": "unregistered",
        "split": "val1024",
        "selected_rows": EXPECTED_INDICES,
        "raw_selected_generator_predictions_available": 0,
        "raw_selected_generator_predictions_expected": 63,
        "raw_prediction_cache_complete": False,
        "p0_5_metric_rows_available": 63,
        "p0_5_prediction_hashes_without_arrays": 63,
        "paired_real_he_available": 63,
        "p0_6_rendered_worst_case_composites_available": 4,
        "p0_6_rendered_atlases_available": 1,
        "rendered_composites_are_raw_predictions": False,
        "excluded_caches": [{
            "path": rel(R1B_PREDICTIONS), "npy_files": len(r1b_files),
            "reason": "R1-B direct val512/630 predictions; wrong H5, resolution, and sample population",
            "arrays_or_headers_read": False,
        }],
    }


def static_checks() -> dict:
    if hashlib.sha256(RULE.encode("utf-8")).hexdigest() != RULE_SHA256:
        raise ValueError("frozen R3A rule SHA mismatch")
    observed = {}
    for relative, expected in INPUT_SHA256.items():
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        actual = sha256_file(path)
        if actual != expected:
            raise ValueError(f"input SHA mismatch: {relative}")
        observed[relative] = actual
    summary = read_json(P05_SUMMARY)
    rows = read_jsonl(P05_ROWS)
    failure_map = read_json(P06_MAP)
    validate_metrics(summary, rows, failure_map)
    verify_manual_fields_blank()
    pngs = {}
    for name in ("dapi2he_atlas.png", *(f"dapi2he_case_{i:02d}.png" for i in range(1, 5))):
        pngs[f"docs/p0_6/{name}"] = png_header(P06_DIR / name)
    return {
        "rule_sha256": RULE_SHA256,
        "input_sha256": observed,
        "cache_inventory": cache_inventory(),
        "h5_metadata": h5_metadata(),
        "png_ihdr_metadata": pngs,
        "manual_human_fields": "BLANK_VERIFIED",
        "blind_key": "SEALED_NOT_ACCESSED",
        "test945": "SEALED_NOT_ACCESSED",
        "model_loads": 0,
        "new_inference": False,
    }


def finite_mean(rows: list[dict], name: str) -> float | None:
    values = [float(row[name]) for row in rows if row.get(name) is not None and math.isfinite(row[name])]
    return float(np.mean(values)) if values else None


def derived_rows(rows: list[dict]) -> list[dict]:
    derived = []
    for source in rows:
        row = dict(source)
        input_count = int(row["input_nuclei_count"])
        pred_count = int(row["pred_he_nuclei_count"])
        row["count_error"] = abs(pred_count - input_count) / input_count if input_count else None
        row["detector_omission_rate"] = row["fn"] / input_count if input_count else None
        row["detector_unmatched_prediction_rate"] = row["fp"] / pred_count if pred_count else None
        row["saturated_output_ge_1pct"] = float(row["saturated_fraction"] >= 0.01)
        row["nuclear_displacement_gt_5px"] = (
            float(row["median_centroid_distance_px"] > 5.0)
            if row.get("median_centroid_distance_px") is not None else None
        )
        row["possible_tissue_invention_proxy"] = (
            float(row["gt_he_location_F1"] < 0.3)
            if row.get("gt_he_location_F1") is not None else None
        )
        row["blank_output_numeric"] = float(bool(row["blank_output"]))
        derived.append(row)
    return derived


def clustered_bootstrap(rows: list[dict]) -> dict:
    # Same selected-group draws and percentile definition as immutable P0.5.
    metric_names = (
        "location_precision", "location_recall", "location_F1",
        "median_centroid_distance_px", "saturated_fraction", "count_error",
        "detector_omission_rate", "detector_unmatched_prediction_rate",
        "black_fraction", "blank_output_numeric", "saturated_output_ge_1pct",
        "nuclear_displacement_gt_5px", "possible_tissue_invention_proxy", "p99",
    )
    group_ids = sorted({row["group_id"] for row in rows})
    indices_by_group = [
        np.array([i for i, row in enumerate(rows) if row["group_id"] == group], dtype=np.int64)
        for group in group_ids
    ]
    values = {
        name: np.array([
            np.nan if row.get(name) is None else row.get(name) for row in rows
        ], dtype=np.float64)
        for name in metric_names
    }
    input_counts = np.array([row["input_nuclei_count"] for row in rows], dtype=np.float64)
    pred_counts = np.array([row["pred_he_nuclei_count"] for row in rows], dtype=np.float64)
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    samples = {name: [] for name in metric_names}
    density_samples = []
    for _ in range(BOOTSTRAP_RESAMPLES):
        selected = rng.integers(0, len(indices_by_group), len(indices_by_group))
        indices = np.concatenate([indices_by_group[i] for i in selected])
        for name, array in values.items():
            finite = array[indices]
            finite = finite[np.isfinite(finite)]
            if finite.size:
                samples[name].append(float(finite.mean()))
        x = input_counts[indices]
        y = pred_counts[indices]
        if x.size >= 2 and np.std(x) > 0 and np.std(y) > 0:
            density_samples.append(float(np.corrcoef(x, y)[0, 1]))
    samples["count_density_pearson_r"] = density_samples
    values["count_density_pearson_r"] = np.array([
        float(np.corrcoef(input_counts, pred_counts)[0, 1])
    ], dtype=np.float64)
    metrics = {}
    for name, array in values.items():
        observed = array[np.isfinite(array)]
        boot = np.array(samples[name], dtype=np.float64)
        if not observed.size or not boot.size:
            continue
        metrics[name] = {
            "mean": float(observed.mean()),
            "ci95": [float(value) for value in np.percentile(boot, [2.5, 97.5])],
            "bootstrap_sd": float(boot.std(ddof=1)) if boot.size > 1 else 0.0,
            "denominator": int(observed.size),
        }
    return {
        "resamples": BOOTSTRAP_RESAMPLES, "seed": BOOTSTRAP_SEED,
        "group": "source", "groups": len(group_ids),
        "scope": "source-prefix cluster bootstrap; prefixes are not verified patient IDs",
        "metrics": metrics,
    }


def aggregate_metrics(summary: dict, rows: list[dict]) -> tuple[dict, list[dict]]:
    rows = derived_rows(rows)
    total_input = sum(row["input_nuclei_count"] for row in rows)
    total_pred = sum(row["pred_he_nuclei_count"] for row in rows)
    total_tp = sum(row["tp"] for row in rows)
    total_fp = sum(row["fp"] for row in rows)
    total_fn = sum(row["fn"] for row in rows)
    micro_precision = total_tp / (total_tp + total_fp)
    micro_recall = total_tp / (total_tp + total_fn)
    micro_f1 = 2 * micro_precision * micro_recall / (micro_precision + micro_recall)
    for name, observed in (
        ("micro_location_precision", micro_precision),
        ("micro_location_recall", micro_recall), ("micro_location_F1", micro_f1),
    ):
        if not math.isclose(summary["aggregate"][name], observed, rel_tol=0, abs_tol=1e-12):
            raise ValueError(f"P0.5 aggregate reproduction failed: {name}")
    x = np.array([row["input_nuclei_count"] for row in rows], dtype=np.float64)
    y = np.array([row["pred_he_nuclei_count"] for row in rows], dtype=np.float64)
    bootstrap = clustered_bootstrap(rows)
    for name in (
        "location_precision", "location_recall", "location_F1",
        "median_centroid_distance_px", "saturated_fraction",
    ):
        for field in ("mean", "ci95", "bootstrap_sd"):
            if not np.allclose(bootstrap["metrics"][name][field], summary["bootstrap"]["metrics"][name][field], rtol=0, atol=1e-12):
                raise ValueError(f"P0.5 grouped bootstrap reproduction failed: {name}/{field}")
    aggregate = {
        "n": len(rows),
        "total_input_nuclei": total_input, "total_pred_he_nuclei": total_pred,
        "total_matched_tp": total_tp, "total_unmatched_prediction_fp": total_fp,
        "total_unmatched_input_fn": total_fn,
        "micro_location_precision": micro_precision, "micro_location_recall": micro_recall,
        "micro_location_F1": micro_f1,
        "micro_detector_omission_rate": total_fn / total_input,
        "micro_detector_unmatched_prediction_rate": total_fp / total_pred,
        "micro_count_error": abs(total_pred - total_input) / total_input,
        "mean_count_error": finite_mean(rows, "count_error"),
        "count_density_pearson_r": float(np.corrcoef(x, y)[0, 1]),
        "mean_location_precision": finite_mean(rows, "location_precision"),
        "mean_location_recall": finite_mean(rows, "location_recall"),
        "mean_location_F1": finite_mean(rows, "location_F1"),
        "mean_median_centroid_distance_px": finite_mean(rows, "median_centroid_distance_px"),
        "mean_gt_he_location_F1": finite_mean(rows, "gt_he_location_F1"),
        "mean_p99": finite_mean(rows, "p99"),
        "mean_saturated_fraction": finite_mean(rows, "saturated_fraction"),
        "mean_black_fraction": finite_mean(rows, "black_fraction"),
        "mean_white_fraction": None,
        "blank_output_rate": finite_mean(rows, "blank_output_numeric"),
        "note": "tp/fp/fn are detector-matching proxies, not pathologist invention/omission labels; white fraction is absent from P0.5 and is not inferred from saturation.",
    }
    flags = {}
    for name in (
        "blank_output_numeric", "saturated_output_ge_1pct", "nuclear_displacement_gt_5px",
        "possible_tissue_invention_proxy",
    ):
        valid = [row for row in rows if row.get(name) is not None]
        flags[name] = {
            "count": int(sum(row[name] for row in valid)), "denominator": len(valid),
            "rate": finite_mean(valid, name),
        }
    by_source = []
    for group in sorted({row["group_id"] for row in rows}):
        group_rows = [row for row in rows if row["group_id"] == group]
        by_source.append({
            "group_id": group, "n": len(group_rows),
            "mean_location_F1": finite_mean(group_rows, "location_F1"),
            "mean_count_error": finite_mean(group_rows, "count_error"),
            "mean_saturated_fraction": finite_mean(group_rows, "saturated_fraction"),
            "blank_output_rate": finite_mean(group_rows, "blank_output_numeric"),
        })
    return {
        "aggregate": aggregate, "flags": flags, "by_source": by_source,
        "grouped_bootstrap": bootstrap,
        "p0_6_stratified_descriptives": read_json(P06_MAP)["strata"],
        "p0_6_strata_ci_status": "NOT_RECOMPUTED; row-level density/intensity assignments require image arrays",
    }, rows


def image_only_readouts() -> dict:
    names = (
        "color_rgb_distributions", "deconvolved_hematoxylin_eosin", "white_fraction",
        "blur", "texture", "periodic_artifacts", "tile_artifacts",
        "glands_stroma_tumor_like_structures",
    )
    return {
        name: {
            "status": "NOT_ASSESSABLE_CACHE_INCOMPLETE", "value": None,
            "population_rate": None, "denominator": 0,
            "reason": "0/63 raw val1024 predictions; resized/overlaid P0.6 composites are not quantitative raw outputs",
        }
        for name in names
    }


def worst_cases(rows: list[dict]) -> list[dict]:
    by_index = {row["index"]: row for row in rows}
    output = []
    for case in read_json(P06_MAP)["atlas"]:
        row = by_index[case["index"]]
        image = P06_DIR / f"dapi2he_case_{case['case']:02d}.png"
        output.append({
            **case, "cached_composite": rel(image),
            "cached_composite_sha256": sha256_file(image),
            "paired_real_he_metadata_available": True,
            "raw_prediction_available": False,
            "scope": "failure_localization_only_not_a_population_estimate",
            "p0_5_nuclear_proxy_metrics": {
                name: row.get(name) for name in (
                    "input_nuclei_count", "pred_he_nuclei_count", "tp", "fp", "fn",
                    "location_F1", "median_centroid_distance_px", "gt_he_location_F1",
                    "saturated_fraction", "black_fraction", "blank_output", "prediction_sha256",
                )
            },
            "human_scores": {field: None for field in HUMAN_FIELDS},
        })
    return output


def public_per_image(rows: list[dict]) -> list[dict]:
    fields = (
        "index", "source_file", "group_id", "input_nuclei_count", "pred_he_nuclei_count",
        "gt_he_nuclei_count", "tp", "fp", "fn", "location_precision", "location_recall",
        "location_F1", "median_centroid_distance_px", "gt_he_location_F1", "count_error",
        "detector_omission_rate", "detector_unmatched_prediction_rate", "mean", "p99", "std",
        "saturated_fraction", "black_fraction", "blank_output", "counterfactual_tested",
        "counterfactual_pass", "prediction_sha256",
    )
    return [
        {**{name: row.get(name) for name in fields},
         "raw_prediction_available": False,
         "human_invented_nuclei": None, "human_omitted_nuclei": None,
         "image_only_readouts": "NOT_ASSESSABLE_CACHE_INCOMPLETE"}
        for row in rows
    ]


def write_sha_sums() -> None:
    artifacts = [RESULT, PER_IMAGE, MANIFEST, RUNNER, LAUNCHER, PREP]
    artifacts.extend(ROOT / relative for relative in INPUT_SHA256)
    lines = []
    for path in artifacts:
        if not path.is_file():
            raise FileNotFoundError(f"cannot checksum missing artifact: {path}")
        lines.append(f"{sha256_file(path)}  {rel(path)}\n")
    atomic_text(SHA_SUMS, "".join(lines))


def execute() -> int:
    resource.setrlimit(resource.RLIMIT_AS, (RSS_LIMIT_MIB << 20, RSS_LIMIT_MIB << 20))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    assert_outputs_absent()
    started = datetime.now(timezone.utc).isoformat()
    static = static_checks()
    atomic_json(MANIFEST, {
        "task": "S3-042/reverse-R3A", "created_utc": started,
        "exact_command": "bash scripts/research/s4_r3a.sh --execute",
        "rule": RULE, "rule_sha256": RULE_SHA256, "gate_rule": GATE_RULE,
        "static_binding": static,
        "runner_sha256": sha256_file(RUNNER), "launcher_sha256": sha256_file(LAUNCHER),
        "rss_address_space_limit_mib": RSS_LIMIT_MIB,
        "external_wall_cap_seconds": WALL_CAP_SECONDS,
        "outputs": [rel(path) for path in output_paths()] + [
            f"docs/research/s4/reverse/r3a/execution_{DATE}.log",
            f"docs/research/s4/reverse/r3a/supervisor_{DATE}.time",
            f"docs/research/s4/reverse/r3a/execution_{DATE}.log.sha256",
            f"docs/research/s4/reverse/r3a/supervisor_{DATE}.time.sha256",
        ],
        "stop": "one fixed CACHE_INCOMPLETE result or any technical stop; no resume/overwrite/altered retry",
        "network": False, "gpu": False, "kaggle": False, "test945": "SEALED_NOT_ACCESSED",
        "blind_key": "SEALED_NOT_ACCESSED", "model_load": False, "new_inference": False,
    })
    try:
        summary = read_json(P05_SUMMARY)
        metrics, rows = aggregate_metrics(summary, read_jsonl(P05_ROWS))
        per_image = public_per_image(rows)
        result = {
            "task": "S3-042/reverse-R3A", "created_utc": started,
            "status": "CACHE_INCOMPLETE", "verdict": "DO_NOT_PROMOTE",
            "rule_sha256": RULE_SHA256, "gate_rule": GATE_RULE, "gate_passed": False,
            "cache_inventory": static["cache_inventory"],
            "input_sha256": static["input_sha256"],
            "analysis_scope": "reproducible_P0.5_metrics_and_P0.6_atlas_only",
            "metrics": metrics,
            "image_only_readouts": image_only_readouts(),
            "worst_cases": worst_cases(rows),
            "human_fields": "BLANK_NULL_UNSCORED",
            "zero_flag_interpretation": "Zero automated flags do not establish zero hallucination or absence of artifacts.",
            "image_arrays_loaded": 0, "model_loads": 0, "new_inference": False,
            "network_gpu_kaggle_test945": "NONE_OR_SEALED",
            "resource_caps": {"rss_mib": RSS_LIMIT_MIB, "wall_seconds": WALL_CAP_SECONDS},
            "stop": "ONE_FIXED_RESULT_NO_RESUME",
        }
        atomic_text(PER_IMAGE, "".join(
            json.dumps(row, sort_keys=True, allow_nan=False) + "\n" for row in per_image
        ))
        atomic_json(RESULT, result)
        write_sha_sums()
    except Exception as exc:
        if not RESULT.exists():
            atomic_json(RESULT, {
                "task": "S3-042/reverse-R3A", "created_utc": started,
                "status": "TECHNICAL_STOP", "verdict": "DO_NOT_PROMOTE",
                "rule_sha256": RULE_SHA256, "gate_rule": GATE_RULE, "gate_passed": False,
                "error": str(exc), "model_loads": 0, "new_inference": False,
                "stop": "ONE_FIXED_RESULT_NO_RESUME",
            })
        if not SHA_SUMS.exists() and PER_IMAGE.exists():
            write_sha_sums()
        print(f"[R3A TECHNICAL STOP] {exc}", file=sys.stderr, flush=True)
        return 3
    print(f"[R3A CACHE_INCOMPLETE] raw=0/63 metrics=63/63 worst_case_composites=4; {rel(RESULT)}", flush=True)
    return 0


def verify_only() -> int:
    assert_outputs_absent()
    static = static_checks()
    print(json.dumps({
        "status": "R3A_PREP_STATIC_METADATA_VERIFIED_NO_IMAGE_ARRAYS_NO_MODEL_NO_INFERENCE",
        "rule_sha256": RULE_SHA256, "cache_inventory": static["cache_inventory"],
        "h5_metadata": static["h5_metadata"], "png_ihdr_metadata": static["png_ihdr_metadata"],
        "manual_human_fields": static["manual_human_fields"],
        "input_sha256": static["input_sha256"], "outputs_absent": True,
        "python": sys.version.split()[0], "numpy": np.__version__, "h5py": h5py.__version__,
    }, indent=2, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true")
    mode.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    return verify_only() if args.verify_only else execute()


if __name__ == "__main__":
    raise SystemExit(main())
