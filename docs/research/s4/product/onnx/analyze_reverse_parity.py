#!/usr/bin/env python3
"""Offline S3-036 parity diagnosis from saved NPY/JSON artifacts only."""

from __future__ import annotations

import hashlib
import json
import math
import resource
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[5]
BASE = ROOT / "docs/research/s4/product/onnx"
OUT = BASE / "REVERSE_PARITY_ANALYSIS.json"
RTOL = 1e-5
ATOL = 1e-6
MAX_ABS_LIMIT = 1e-5
MEAN_ABS_LIMIT = 1e-6
TILE = 64


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def scalar(value):
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    value = float(value)
    return value if math.isfinite(value) else None


def summary(values: np.ndarray) -> dict:
    values = np.asarray(values, dtype=np.float64).ravel()
    if values.size == 0:
        return {"count": 0}
    quantiles = np.quantile(values, [0.5, 0.9, 0.95, 0.99, 0.999])
    return {
        "count": int(values.size),
        "min": scalar(values.min()),
        "median": scalar(quantiles[0]),
        "p90": scalar(quantiles[1]),
        "p95": scalar(quantiles[2]),
        "p99": scalar(quantiles[3]),
        "p999": scalar(quantiles[4]),
        "max": scalar(values.max()),
        "mean": scalar(values.mean()),
    }


def location(index, shape) -> dict:
    batch, c, y, x = (int(v) for v in (index if len(index) == 4 else (0, *index)))
    return {"batch": batch, "channel": c, "y": y, "x": x,
            "index_0_based": [batch, c, y, x]}


def point_record(a, b, close, delta, tolerance, index) -> dict:
    batch, c, y, x = (int(v) for v in (index if len(index) == 4 else (0, *index)))
    return {
        "index_0_based": [0, c, y, x],
        "pytorch": scalar(a[0, c, y, x]),
        "onnx": scalar(b[0, c, y, x]),
        "signed_pytorch_minus_onnx": scalar(float(a[0, c, y, x]) - float(b[0, c, y, x])),
        "abs_diff": scalar(delta[0, c, y, x]),
        "rtol_term": scalar(RTOL * abs(float(b[0, c, y, x]))),
        "allowed": scalar(tolerance[0, c, y, x]),
        "excess": scalar(delta[0, c, y, x] - tolerance[0, c, y, x]),
        "abs_diff_over_allowed": scalar(delta[0, c, y, x] / tolerance[0, c, y, x]),
        "isclose": bool(close[0, c, y, x]),
    }


def tile_counts(mask: np.ndarray) -> list[list[int]]:
    grid = np.zeros((mask.shape[-2] // TILE, mask.shape[-1] // TILE), dtype=np.int64)
    for iy in range(grid.shape[0]):
        for ix in range(grid.shape[1]):
            grid[iy, ix] = np.count_nonzero(
                mask[..., iy * TILE:(iy + 1) * TILE, ix * TILE:(ix + 1) * TILE]
            )
    return grid.tolist()


def row_diagnostics(channel_delta: np.ndarray, channel_failed: np.ndarray) -> dict:
    maxima = channel_delta.max(axis=1)
    means = channel_delta.mean(axis=1)
    top = np.argsort(maxima)[-10:][::-1]
    return {
        "max_abs_row_0_based": int(maxima.argmax()),
        "max_mean_abs_row_0_based": int(means.argmax()),
        "top_10_rows_by_max_abs": [
            {"y": int(y), "max_abs": scalar(maxima[y]), "mean_abs": scalar(means[y]),
             "failing_count": int(channel_failed[y].sum())}
            for y in top
        ],
        "bottom_16_rows_abs_diff": summary(channel_delta[-16:]),
        "above_bottom_16_rows_abs_diff": summary(channel_delta[:-16]),
        "bottom_16_rows_failing_count": int(channel_failed[-16:].sum()),
    }


def input_diagnostics(x: np.ndarray, direction: str) -> dict:
    result = {
        "shape": list(x.shape), "dtype": str(x.dtype),
        "finite": bool(np.isfinite(x).all()),
        "min": scalar(x.min()), "max": scalar(x.max()),
        "unique_values": int(np.unique(x).size),
    }
    if direction == "dapi2he":
        quantized = np.rint((x.astype(np.float64) + 1.0) * 127.5)
        reconstructed = (quantized.astype(np.float32) / 255.0) * 2.0 - 1.0
        result.update({
            "integer_codes_in_0_255": bool(np.all((quantized >= 0) & (quantized <= 255))),
            "exactly_on_reverse_uint8_normalization_grid": bool(np.array_equal(x, reconstructed)),
            "max_reconstruction_abs_diff": scalar(np.max(np.abs(x.astype(np.float64) - reconstructed.astype(np.float64)))),
            "channel_selection_proven_by_array_alone": False,
        })
    return result


def analyze(direction: str) -> dict:
    folder = BASE / direction
    sidecar_path = folder / "result.json"
    sidecar = json.loads(sidecar_path.read_text())
    a = np.load(folder / "pytorch_output_fp32.npy", allow_pickle=False)
    b = np.load(folder / "onnx_output_fp32.npy", allow_pickle=False)
    x = np.load(folder / "fixture_input_fp32.npy", allow_pickle=False)
    if a.shape != b.shape or a.dtype != b.dtype or a.ndim != 4 or a.shape[0] != 1:
        raise ValueError(f"Unexpected output contract for {direction}: {a.shape}/{b.shape}, {a.dtype}/{b.dtype}")

    close = np.isclose(a, b, rtol=RTOL, atol=ATOL, equal_nan=False)
    failed = ~close
    delta = np.abs(a.astype(np.float64) - b.astype(np.float64))
    signed = a.astype(np.float64) - b.astype(np.float64)
    tolerance = ATOL + RTOL * np.abs(b.astype(np.float64))
    rtol_term = RTOL * np.abs(b.astype(np.float64))
    excess = delta - tolerance
    ratio = delta / tolerance
    bitwise_equal = a.view(np.int32) == b.view(np.int32)
    n = a.size
    fail_n = int(failed.sum())
    max_index = np.unravel_index(np.argmax(delta), delta.shape)
    max_ratio_index = np.unravel_index(np.argmax(ratio), ratio.shape)

    channel_rows = []
    for c in range(a.shape[1]):
        cf = failed[0, c]
        cd = delta[0, c]
        ca, cb = a[0, c], b[0, c]
        cmax = np.unravel_index(np.argmax(cd), cd.shape)
        row = {
            "channel": c,
            "elements": int(cf.size),
            "failing_count": int(cf.sum()),
            "failing_fraction": scalar(cf.mean()),
            "allclose": bool(np.allclose(ca, cb, rtol=RTOL, atol=ATOL, equal_nan=False)),
            "bitwise_equal_count": int(bitwise_equal[0, c].sum()),
            "nonzero_abs_diff_count": int(np.count_nonzero(cd)),
            "abs_diff": summary(cd),
            "nonzero_abs_diff": summary(cd[cd > 0]),
            "failing_abs_diff": summary(cd[cf]),
            "pytorch_range": [scalar(ca.min()), scalar(ca.max())],
            "onnx_range": [scalar(cb.min()), scalar(cb.max())],
            "failing_pytorch_range": [scalar(ca[cf].min()), scalar(ca[cf].max())] if cf.any() else None,
            "failing_onnx_range": [scalar(cb[cf].min()), scalar(cb[cf].max())] if cf.any() else None,
            "signed_diff_mean": scalar(signed[0, c].mean()),
            "signed_diff_at_failures_mean": scalar(signed[0, c][cf].mean()) if cf.any() else None,
            "failure_signs": {
                "pytorch_gt_onnx": int(np.count_nonzero(signed[0, c][cf] > 0)),
                "pytorch_lt_onnx": int(np.count_nonzero(signed[0, c][cf] < 0)),
                "equal": int(np.count_nonzero(signed[0, c][cf] == 0)),
            },
            "nonzero_difference_signs": {
                "pytorch_gt_onnx": int(np.count_nonzero(signed[0, c] > 0)),
                "pytorch_lt_onnx": int(np.count_nonzero(signed[0, c] < 0)),
            },
            "rows": row_diagnostics(cd, cf),
            "max_abs_diff_location": location((c, *cmax), a.shape),
            "max_abs_diff_location_isclose": bool(close[(0, c, *cmax)]),
            "failing_tile64_counts": tile_counts(cf),
        }
        channel_rows.append(row)

    union = np.any(failed, axis=1)[0]
    fail_coords = np.argwhere(failed)
    coordinates = [[int(batch), int(c), int(y), int(x)] for batch, c, y, x in fail_coords]
    if union.any():
        yy, xx = np.nonzero(union)
        bbox = {"y_min": int(yy.min()), "y_max": int(yy.max()),
                "x_min": int(xx.min()), "x_max": int(xx.max())}
        row_counts = np.count_nonzero(union, axis=1)
        col_counts = np.count_nonzero(union, axis=0)
        spatial_rows = {
            "nonzero_rows": int(np.count_nonzero(row_counts)),
            "nonzero_columns": int(np.count_nonzero(col_counts)),
            "max_failed_pixels_in_one_row": int(row_counts.max()),
            "max_failed_pixels_in_one_column": int(col_counts.max()),
            "row_with_max_failures_0_based": int(row_counts.argmax()),
            "column_with_max_failures_0_based": int(col_counts.argmax()),
        }
    else:
        bbox = None
        spatial_rows = {"nonzero_rows": 0, "nonzero_columns": 0,
                        "max_failed_pixels_in_one_row": 0, "max_failed_pixels_in_one_column": 0,
                        "row_with_max_failures_0_based": None, "column_with_max_failures_0_based": None}
    channels_per_failed_pixel = failed.sum(axis=1)[0][union]
    per_pixel_multiplicity = {str(k): int(np.count_nonzero(channels_per_failed_pixel == k))
                              for k in range(1, a.shape[1] + 1)}

    failure_structure = None
    if fail_n:
        failure_rows = sorted(int(v) for v in np.unique(fail_coords[:, 2]))
        x_by_row = {}
        x_steps = {}
        for y in failure_rows:
            xs = sorted(int(v) for v in fail_coords[fail_coords[:, 2] == y, 3])
            x_by_row[str(y)] = xs
            x_steps[str(y)] = sorted(set(np.diff(xs).tolist()))
        failure_input = x[0, 0][fail_coords[:, 2], fail_coords[:, 3]]
        periodicity = {}
        x0, x1 = int(fail_coords[:, 3].min()), int(fail_coords[:, 3].max()) + 1
        arrays = {"input": x[0, 0], "pytorch_channel1": a[0, 1], "onnx_channel1": b[0, 1]}
        for name, array in arrays.items():
            periodicity[name] = {}
            for period in [8, 16, 32, 64]:
                global_left, global_right = array[:, :-period], array[:, period:]
                roi = array[failure_rows, x0:x1]
                roi_left, roi_right = roi[:, :-period], roi[:, period:]
                periodicity[name][str(period)] = {
                    "global_exact_match_fraction": scalar(np.mean(global_left == global_right)),
                    "failure_rows_bbox_exact_match_fraction": scalar(np.mean(roi_left == roi_right)),
                }
        failure_structure = {
            "channel_values": sorted(int(v) for v in np.unique(fail_coords[:, 1])),
            "row_counts": {str(y): int(np.count_nonzero(fail_coords[:, 2] == y)) for y in failure_rows},
            "x_by_row_0_based": x_by_row,
            "successive_x_steps_by_row": x_steps,
            "distance_from_bottom_by_row": {str(y): int(a.shape[-2] - 1 - y) for y in failure_rows},
            "all_failed_pytorch_lt_onnx": bool(np.all(signed[failed] < 0)),
            "input_values_at_failures": summary(failure_input),
            "unique_input_values_at_failures": int(np.unique(failure_input).size),
            "horizontal_exact_periodicity": periodicity,
            "note": "Descriptive post-hoc spatial pattern; periodicity can originate in fixture content and is not a root-cause test.",
        }

    upward = np.nextafter(b, np.float32(np.inf), dtype=np.float32)
    ulp = np.abs(upward.astype(np.float64) - b.astype(np.float64))
    ulp_ratio = np.divide(delta, ulp, out=np.full_like(delta, np.inf), where=ulp > 0)
    top_violation_indices = np.argsort(ratio.ravel())[-min(20, n):][::-1]
    top_delta_indices = np.argsort(delta.ravel())[-min(20, n):][::-1]

    result = {
        "shape": list(a.shape), "dtype": str(a.dtype),
        "finite_pytorch": bool(np.isfinite(a).all()), "finite_onnx": bool(np.isfinite(b).all()),
        "input": input_diagnostics(x, direction),
        "elements": n,
        "allclose": bool(np.allclose(a, b, rtol=RTOL, atol=ATOL, equal_nan=False)),
        "recorded_allclose": sidecar["parity"]["allclose"],
        "failing_count": fail_n,
        "failing_fraction": scalar(fail_n / n),
        "passing_count": int(n - fail_n),
        "float64_formula_failing_count": int(np.count_nonzero(delta > tolerance)),
        "float64_formula_matches_exact_isclose_mask": bool(np.array_equal(delta > tolerance, failed)),
        "bitwise_equal_count": int(bitwise_equal.sum()),
        "bitwise_equal_fraction": scalar(bitwise_equal.mean()),
        "nonzero_abs_diff_count": int(np.count_nonzero(delta)),
        "nonzero_abs_diff_fraction": scalar(np.count_nonzero(delta) / n),
        "nonzero_difference_signs": {
            "pytorch_gt_onnx": int(np.count_nonzero(signed > 0)),
            "pytorch_lt_onnx": int(np.count_nonzero(signed < 0)),
        },
        "abs_diff": summary(delta),
        "nonzero_abs_diff": summary(delta[delta > 0]),
        "failing_abs_diff": summary(delta[failed]),
        "max_abs_over_mean_abs": scalar(delta.max() / delta.mean()),
        "max_abs_diff_among_allclose_passing": scalar(delta[close].max()),
        "min_abs_diff_among_allclose_failing": scalar(delta[failed].min()) if fail_n else None,
        "passing_with_abs_diff_gt_min_failing": int(np.count_nonzero(close & (delta > delta[failed].min()))) if fail_n else 0,
        "signed_diff_mean": scalar(signed.mean()),
        "signed_diff_at_failures_mean": scalar(signed[failed].mean()) if fail_n else None,
        "pytorch_range": [scalar(a.min()), scalar(a.max())],
        "onnx_range": [scalar(b.min()), scalar(b.max())],
        "failing_pytorch_range": [scalar(a[failed].min()), scalar(a[failed].max())] if fail_n else None,
        "failing_onnx_range": [scalar(b[failed].min()), scalar(b[failed].max())] if fail_n else None,
        "max_abs_diff_location": location(max_index, a.shape),
        "max_abs_diff_location_isclose": bool(close[max_index]),
        "recorded_max_abs_diff": sidecar["parity"]["max_abs_diff"],
        "recorded_mean_abs_diff": sidecar["parity"]["mean_abs_diff"],
        "max_abs_gate_pass": bool(delta.max() <= MAX_ABS_LIMIT),
        "mean_abs_gate_pass": bool(delta.mean() <= MEAN_ABS_LIMIT),
        "tolerance": {
            "formula": "abs(pytorch-onnx) <= atol + rtol*abs(onnx); ONNX is np.isclose second argument",
            "atol": ATOL, "rtol": RTOL,
            "rtol_term_at_failures": summary(rtol_term[failed]),
            "allowed_at_failures": summary(tolerance[failed]),
            "atol_fraction_of_allowed_at_failures": summary((ATOL / tolerance)[failed]),
            "rtol_fraction_of_allowed_at_failures": summary((rtol_term / tolerance)[failed]),
            "excess_at_failures": summary(excess[failed]),
            "abs_diff_over_allowed_all": summary(ratio),
            "abs_diff_over_allowed_at_failures": summary(ratio[failed]),
            "failing_with_abs_diff_gt_atol": int(np.count_nonzero(failed & (delta > ATOL))),
            "failing_with_abs_diff_gt_rtol_term": int(np.count_nonzero(failed & (delta > rtol_term))),
            "failing_where_rtol_term_lt_atol": int(np.count_nonzero(failed & (rtol_term < ATOL))),
            "failing_where_rtol_term_ge_atol": int(np.count_nonzero(failed & (rtol_term >= ATOL))),
            "failing_that_atol_alone_would_pass": int(np.count_nonzero(failed & (delta <= ATOL))),
            "failing_that_rtol_alone_would_pass": int(np.count_nonzero(failed & (delta <= rtol_term))),
            "max_abs_diff_over_allowed_location": location(max_ratio_index, a.shape),
            "alternative_tolerances_evaluated": False,
        },
        "float32_ulp_diagnostic": {
            "definition": "abs_diff / distance(ONNX value, nextafter(ONNX value,+inf,float32))",
            "all": summary(ulp_ratio),
            "at_failures": summary(ulp_ratio[failed]),
            "failing_within_1_2_4_8_16_ulp": {str(k): int(np.count_nonzero(failed & (ulp_ratio <= k)))
                                               for k in [1, 2, 4, 8, 16]},
        },
        "failure_structure": failure_structure,
        "spatial": {
            "pixels": int(union.size),
            "failed_pixels_union_channels": int(union.sum()),
            "failed_pixel_fraction": scalar(union.mean()),
            "failed_channels_per_failed_pixel": per_pixel_multiplicity,
            "bounding_box_0_based_inclusive": bbox,
            **spatial_rows,
            "tile_size": TILE,
            "failed_elements_tile64_counts": tile_counts(failed),
            "failed_pixels_union_tile64_counts": tile_counts(union),
        },
        "channels": channel_rows,
        "all_failure_indices_0_based_batch_channel_y_x": coordinates,
        "top_20_by_abs_diff_over_allowed": [
            point_record(a, b, close, delta, tolerance, np.unravel_index(int(i), a.shape))
            for i in top_violation_indices
        ],
        "top_20_by_abs_diff": [
            point_record(a, b, close, delta, tolerance, np.unravel_index(int(i), a.shape))
            for i in top_delta_indices
        ],
    }
    return result


def main() -> None:
    relative_inputs = [
        "docs/research/s4/product/onnx/PREP.md",
        "docs/research/s4/product/onnx/P0_2_RESULT.md",
        "docs/research/s4/product/onnx/he2dapi/result.json",
        "docs/research/s4/product/onnx/dapi2he/result.json",
    ]
    for direction in ["he2dapi", "dapi2he"]:
        for name in ["fixture_input_fp32.npy", "pytorch_output_fp32.npy", "onnx_output_fp32.npy"]:
            relative_inputs.append(f"docs/research/s4/product/onnx/{direction}/{name}")
    inputs = []
    for relative in relative_inputs:
        path = ROOT / relative
        inputs.append({"path": relative, "sha256": sha256(path), "size_bytes": path.stat().st_size})
    for direction in ["he2dapi", "dapi2he"]:
        sidecar = json.loads((BASE / direction / "result.json").read_text())
        for record in sidecar["arrays"].values():
            actual = sha256(ROOT / record["path"])
            if actual != record["sha256"]:
                raise ValueError(f"NPY SHA mismatch: {record['path']}")

    reverse = analyze("dapi2he")
    forward = analyze("he2dapi")
    result = {
        "schema_version": 1,
        "task": "S3-036 reverse ONNX numerical parity diagnosis",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "existing_saved_json_and_npy_only": True,
            "model_checkpoint_or_onnx_deserialized": False,
            "export_or_inference_performed": False,
            "network_gpu_kaggle_test945_used": False,
            "tolerance_relaxed_or_reverse_integrated": False,
        },
        "contract": {
            "rtol": RTOL, "atol": ATOL, "max_abs_limit": MAX_ABS_LIMIT, "mean_abs_limit": MEAN_ABS_LIMIT,
            "all_mandatory": True, "equal_nan": False,
            "source": "docs/research/s4/product/onnx/PREP.md and scripts/research/s4_p02_onnx.py argument order",
        },
        "analysis_script": {
            "path": str(Path(__file__).resolve().relative_to(ROOT)),
            "sha256": sha256(Path(__file__).resolve()),
        },
        "inputs": inputs,
        "reverse": reverse,
        "forward_control": forward,
        "comparison": {
            "reverse_max_abs_over_forward_max_abs": scalar(reverse["abs_diff"]["max"] / forward["abs_diff"]["max"]),
            "reverse_mean_abs_over_forward_mean_abs": scalar(reverse["abs_diff"]["mean"] / forward["abs_diff"]["mean"]),
            "forward_is_control_not_same_model_fixture_or_output_channel_count": True,
            "max_and_mean_pass_while_allclose_fails_reverse": bool(
                reverse["max_abs_gate_pass"] and reverse["mean_abs_gate_pass"] and not reverse["allclose"]
            ),
        },
        "analysis_process_peak_rss_mib": scalar(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0),
    }
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(json.dumps({
        "output": str(OUT.relative_to(ROOT)),
        "reverse_failures": reverse["failing_count"],
        "reverse_failed_pixels": reverse["spatial"]["failed_pixels_union_channels"],
        "forward_failures": forward["failing_count"],
        "peak_rss_mib": result["analysis_process_peak_rss_mib"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
