#!/usr/bin/env python3
"""S3-050/R3B paired-counterfactual battery: frozen perturbation implementation.

This module implements the frozen R3B perturbations (blank, deletion, insertion,
shuffle), eligibility, edited/unchanged masks, and report-only metric scaffolding.
It contains no model loading, no H5 image-array decode, and no inference. The
``--execute`` path verifies the frozen rule and registered input hashes, then
still refuses because a fresh owner inference window and a SAFE preflight are
prerequisites that only an authorized execution may satisfy.

Authoritative frozen rule:
    docs/research/s4/reverse/r3b/FROZEN_RULE_20261210.json
    sha256 892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5

The older R3B protocol rule string (``RULE`` below) is retained only as the
registered protocol identity. The D09 implementation values are read from the
dated frozen-rule JSON above; they are never guessed or tuned here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research/s4/reverse/r3b"
DATE = "20261210"
RESULT = OUT / f"r3b_{DATE}.json"
PER_IMAGE = OUT / f"r3b_{DATE}_per_image.jsonl"
MANIFEST = OUT / f"run_manifest_{DATE}.json"
SHA_SUMS = OUT / f"r3b_{DATE}.SHA256SUMS"
FROZEN_RULE = OUT / "FROZEN_RULE_20261210.json"

RULE = (
    "S3-032-R3B-v1|selected_generator_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|"
    "protocol=unregistered_val512_same_63_stride10_rows_same_detector_settings_as_P0.3|"
    "control=unperturbed_DAPI_output_on_identical_pixels|"
    "experiments=independent_paired_blank_deletion_insertion_shuffle_each_one_input_change_no_cross_arm_selection|"
    "gate=paired_invention_omission_displacement_saturation_blank_counts_rates_grouped_CIs_complete_no_zero_hallucination_claim|"
    "RSS<=1GiB|wall_stop=12h|budget=0_T4h|stop=first_complete_fixed_battery_or_technical_stop|test945=sealed"
)
RULE_SHA256 = "6c9d861ecd1249eb778dc0ae64a3a025610bb316fa6b21ed45d30710a238281e"
FROZEN_RULE_SHA256 = "892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5"

# Frozen input identities. Hashing reads file bytes only; it never decodes HDF5
# arrays or deserializes a checkpoint.
INPUT_SHA256 = {
    "data/processed/hemit_val_512.h5":
        "b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201",
    "resources/models/checkpoints/dapi2he/generator_epoch20.pt":
        "8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c",
    "resources/models/manifest.json":
        "3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f",
    "docs/p0_3_stardist_dapi2he_val63.json":
        "bd5a7d44784d22f915846276405fdfaa32312151cdd6dbc78432d2e2b00c1aa8",
    "docs/p0_3_stardist_dapi2he_val63_per_image.jsonl":
        "081494a55efef9a320a523f07d2feb5034cf66796c1953cbae26b2f463ebf2e2",
    "docs/p0_3_detector_agreement_val63.json":
        "67e4694389f2178997e54672d31369a6384e4ba5fb8b302a1da4e153b4eec283",
    "docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md":
        "86708eea894f538c7da83966b503a8d3fdcc152043cfc98204c524afa28a49f2",
    "docs/research/s4/research/REVERSE_QUALITY_QC_GATE_PROPOSAL.md":
        "e34105e1203a777f83baf315595b0767e67d93fb5cb7bdd4177c6c342b6e835a",
}

# PREP §5 freezes P0.3 Hungarian centroid matching at 20 px; it is not an R3B
# pass/fail threshold. The bootstrap settings are the pre-declared PREP values.
MATCH_RADIUS_PX = 20.0
BOOTSTRAP_RESAMPLES = 2000
BOOTSTRAP_SEED = 20261102


class FrozenViolation(RuntimeError):
    """A rule/input/output invariant failed."""


class ExecutionNotAuthorized(RuntimeError):
    """The run was requested without a fresh owner inference window."""


class IneligibleRow(RuntimeError):
    """A row lacks the frozen prerequisite for an arm; it is reported, not imputed."""


# Backwards-compatible name used by the preparation skeleton.
ParameterUnfrozen = IneligibleRow


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_array(array: np.ndarray) -> str:
    digest = hashlib.sha256()
    digest.update(str(array.shape).encode("ascii"))
    digest.update(str(array.dtype).encode("ascii"))
    digest.update(np.ascontiguousarray(array).tobytes())
    return digest.hexdigest()


def verify_rule() -> str:
    actual = hashlib.sha256(RULE.encode("utf-8")).hexdigest()
    if actual != RULE_SHA256:
        raise FrozenViolation(f"rule sha mismatch: {actual} != {RULE_SHA256}")
    return actual


def verify_frozen_rule(path: Path = FROZEN_RULE) -> str:
    if not path.is_file():
        raise FrozenViolation(f"missing frozen rule: {path}")
    actual = sha256_file(path)
    if actual != FROZEN_RULE_SHA256:
        raise FrozenViolation(
            f"frozen rule sha mismatch: {actual} != {FROZEN_RULE_SHA256}"
        )
    return actual


def load_frozen_rule(path: Path = FROZEN_RULE) -> dict:
    verify_frozen_rule(path)
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _dilate_px(text: str) -> int:
    match = re.search(r"dilate\(instance,\s*(\d+)", text)
    if match is None:
        raise FrozenViolation(f"cannot read dilation from frozen mask rule: {text}")
    return int(match.group(1))


def frozen_parameters(rule: dict | None = None) -> dict:
    """Read every D09 value from the dated authoritative frozen-rule JSON."""
    rule = load_frozen_rule() if rule is None else rule
    d09 = rule["d09"]
    ring = d09["D09.1_ring"]
    grid = d09["D09.3_grid"]
    masks = d09["D09.4_masks"]
    params = {
        "ring_inner_px": int(ring["inner_offset_px"]),
        "ring_outer_px": int(ring["outer_offset_px"]),
        "ring_width_px": int(ring["width_px"]),
        "ring_statistic": str(ring["statistic"]),
        "grid_px": int(grid["grid_px"]),
        "border_margin_px": int(grid["border_margin_px"]),
        "overlap_clearance_px": int(grid["overlap_clearance_px"]),
        "edited_dilation_px": _dilate_px(masks["edited"]),
        "unchanged_dilation_px": _dilate_px(masks["unchanged"]),
        "expected_rows": int(rule["rows"]["expected"]),
        "indices": tuple(int(index) for index in rule["rows"]["indices"]),
        "numeric_pass_fail_limit": d09["D09.6_artifact_rubric"][
            "numeric_pass_fail_limit"
        ],
        "referent_rule": str(d09["D09.2_insertion_referent"]["rule"]),
        "referent_tie_break": str(d09["D09.2_insertion_referent"]["tie_break"]),
        "insertion_objective": str(grid["objective"]),
        "insertion_tie_break": tuple(grid["tie_break"]),
    }
    expected = {
        "ring_inner_px": 2,
        "ring_outer_px": 6,
        "ring_width_px": 4,
        "grid_px": 32,
        "border_margin_px": 32,
        "overlap_clearance_px": 2,
        "edited_dilation_px": 2,
        "unchanged_dilation_px": 6,
        "expected_rows": 63,
        "numeric_pass_fail_limit": None,
    }
    observed = {name: params[name] for name in expected}
    if observed != expected:
        raise FrozenViolation(f"frozen D09 values changed: {observed} != {expected}")
    if len(params["indices"]) != params["expected_rows"]:
        raise FrozenViolation("frozen row index count does not equal expected rows")
    return params


def verify_inputs() -> dict[str, str]:
    verify_rule()
    verified: dict[str, str] = {}
    for relative, expected in INPUT_SHA256.items():
        path = ROOT / relative
        if not path.is_file():
            raise FrozenViolation(f"missing registered input: {relative}")
        actual = sha256_file(path)
        if actual != expected:
            raise FrozenViolation(
                f"input sha mismatch: {relative}: {actual} != {expected}"
            )
        verified[relative] = actual
    return verified


def assert_outputs_absent() -> None:
    for path in (RESULT, PER_IMAGE, MANIFEST, SHA_SUMS):
        if path.exists():
            raise FrozenViolation(f"pre-existing final output: {path.name}")


def assert_primary_outputs_absent() -> None:
    """Self-check guard: the prep checksum file is not a result artifact."""
    for path in (RESULT, PER_IMAGE, MANIFEST):
        if path.exists():
            raise FrozenViolation(f"pre-existing final output: {path.name}")


# ---------------------------------------------------------------------------
# Instance geometry
# ---------------------------------------------------------------------------


def instance_ids(labels: np.ndarray) -> list[int]:
    labels = np.asarray(labels)
    if labels.ndim != 2:
        raise ValueError(f"instance labels must be 2-D, got shape {labels.shape}")
    return [int(value) for value in np.unique(labels) if int(value) != 0]


def instance_mask(labels: np.ndarray, label_id: int) -> np.ndarray:
    return np.asarray(labels) == int(label_id)


def instance_area(labels: np.ndarray, label_id: int) -> int:
    return int(np.count_nonzero(instance_mask(labels, label_id)))


def instance_centroids(labels: np.ndarray) -> tuple[list[int], np.ndarray]:
    ids = instance_ids(labels)
    centroids = np.empty((len(ids), 2), dtype=np.float64)
    for position, label_id in enumerate(ids):
        rows, cols = np.nonzero(instance_mask(labels, label_id))
        centroids[position] = (float(rows.mean()), float(cols.mean()))
    return ids, centroids


def binary_dilate(mask: np.ndarray, radius: int) -> np.ndarray:
    if radius < 0:
        raise ValueError("dilation radius must be non-negative")
    mask = np.asarray(mask, dtype=bool)
    if radius == 0:
        return mask.copy()
    return ndi.binary_dilation(mask, iterations=int(radius))


def instance_touches_border(mask: np.ndarray) -> bool:
    mask = np.asarray(mask, dtype=bool)
    if mask.size == 0:
        return False
    return bool(
        mask[0, :].any()
        or mask[-1, :].any()
        or mask[:, 0].any()
        or mask[:, -1].any()
    )


def ring_mask(
    labels: np.ndarray,
    label_id: int,
    inner_px: int,
    outer_px: int,
) -> np.ndarray:
    """Frozen D09.1 ring: pixels in the 2–6 px shell outside the instance.

    The literal frozen offsets are applied with the same binary dilation used by
    the edited/unchanged masks. ``outer & ~inner`` is the four-pixel band implied
    by outer 6 minus inner 2.
    """
    if inner_px < 0 or outer_px <= inner_px:
        raise ValueError(f"invalid frozen ring offsets: {inner_px}, {outer_px}")
    mask = instance_mask(labels, label_id)
    return binary_dilate(mask, outer_px) & ~binary_dilate(mask, inner_px)


def selection_ring_stats(
    labels: np.ndarray, params: dict
) -> dict[int, dict[str, int | bool]]:
    return {
        label_id: {
            "area_px": instance_area(labels, label_id),
            "ring_pixels": int(
                ring_mask(
                    labels,
                    label_id,
                    params["ring_inner_px"],
                    params["ring_outer_px"],
                ).sum()
            ),
        }
        for label_id in instance_ids(labels)
    }


def row_eligibility(labels: np.ndarray, params: dict | None = None) -> dict:
    """D09.5 eligibility: at least one instance and a non-empty surrounding ring.

    Every row is reported independently. Ineligible/missing rows are enumerated
    by the caller and are never imputed.
    """
    params = frozen_parameters() if params is None else params
    stats = selection_ring_stats(labels, params)
    if not stats:
        return {
            "eligible": False,
            "reason": "no_instance",
            "n_instances": 0,
            "instances": {},
            "instances_with_nonempty_ring": [],
        }
    with_ring = [
        label_id for label_id, values in stats.items() if values["ring_pixels"] > 0
    ]
    if not with_ring:
        return {
            "eligible": False,
            "reason": "empty_ring",
            "n_instances": len(stats),
            "instances": stats,
            "instances_with_nonempty_ring": [],
        }
    return {
        "eligible": True,
        "reason": None,
        "n_instances": len(stats),
        "instances": stats,
        "instances_with_nonempty_ring": with_ring,
    }


def enumerate_eligibility(rows: list[dict], params: dict | None = None) -> dict:
    """Enumerate the fixed rows; missing/ineligible rows are reported, not filled."""
    params = frozen_parameters() if params is None else params
    per_row: list[dict] = []
    eligible_indices: list[int] = []
    missing: list[dict] = []
    for row in rows:
        if "labels" not in row:
            raise FrozenViolation("eligibility row has no instance labels")
        index = int(row["index"])
        status = row_eligibility(row["labels"], params)
        per_row.append({"index": index, **status})
        if status["eligible"]:
            eligible_indices.append(index)
        else:
            missing.append({"index": index, "reason": status["reason"]})
    return {
        "n_rows": len(rows),
        "expected_rows": params["expected_rows"],
        "eligible_count": len(eligible_indices),
        "eligible_indices": eligible_indices,
        "missing_or_ineligible": missing,
        "per_row": per_row,
        "imputed_rows": 0,
    }


# ---------------------------------------------------------------------------
# Frozen arms
# ---------------------------------------------------------------------------


def blank_dapi(dapi: np.ndarray) -> np.ndarray:
    """Frozen blank arm: all-zero DAPI on identical pixels."""
    return np.zeros_like(dapi)


def shuffle_dapi(dapi: np.ndarray) -> np.ndarray:
    """Frozen shuffle arm: np.roll by (257,131) on the two spatial axes."""
    return np.roll(dapi, shift=(257, 131), axis=(0, 1))


def _cast_fill(value: np.ndarray | float, dtype: np.dtype) -> np.ndarray:
    value = np.asarray(value)
    if np.issubdtype(dtype, np.integer):
        info = np.iinfo(dtype)
        return np.clip(np.rint(value), info.min, info.max).astype(dtype)
    return value.astype(dtype)


def ring_median(
    dapi: np.ndarray,
    labels: np.ndarray,
    label_id: int,
    params: dict | None = None,
) -> np.ndarray:
    """Per-channel median over the frozen 2–6 px ring; empty ring fails closed."""
    params = frozen_parameters() if params is None else params
    ring = ring_mask(
        labels,
        label_id,
        params["ring_inner_px"],
        params["ring_outer_px"],
    )
    if not ring.any():
        raise IneligibleRow(f"empty_ring:instance_{label_id}")
    values = dapi[ring]
    return np.median(values, axis=0)


def _centroid_sort_key(labels: np.ndarray, label_id: int) -> tuple[float, float, int]:
    rows, cols = np.nonzero(instance_mask(labels, label_id))
    return (float(rows.mean()), float(cols.mean()), int(label_id))


def select_deletion_instances(labels: np.ndarray) -> list[int]:
    """Every fourth DAPI instance sorted by centroid, then label id."""
    ids = instance_ids(labels)
    ids.sort(key=lambda label_id: _centroid_sort_key(labels, label_id))
    return ids[3::4]


def deletion_plan(labels: np.ndarray, params: dict | None = None) -> dict:
    params = frozen_parameters() if params is None else params
    selected = select_deletion_instances(labels)
    if not selected:
        raise IneligibleRow("no_deletion_instance")
    rings = {}
    for label_id in selected:
        ring = ring_mask(
            labels,
            label_id,
            params["ring_inner_px"],
            params["ring_outer_px"],
        )
        if not ring.any():
            raise IneligibleRow(f"empty_ring:instance_{label_id}")
        rings[label_id] = int(ring.sum())
    return {"selected_labels": selected, "ring_pixels": rings}


def delete_instances(
    dapi: np.ndarray,
    labels: np.ndarray,
    params: dict | None = None,
) -> dict:
    """Frozen deletion: fill each selected instance from its original ring median."""
    params = frozen_parameters() if params is None else params
    plan = deletion_plan(labels, params)
    output = np.array(dapi, copy=True)
    removed: dict[int, dict] = {}
    for label_id in plan["selected_labels"]:
        mask = instance_mask(labels, label_id)
        median = ring_median(dapi, labels, label_id, params)
        output[mask] = _cast_fill(median, output.dtype)
        removed[label_id] = {
            "area_px": int(mask.sum()),
            "ring_pixels": plan["ring_pixels"][label_id],
            "fill_median": np.asarray(median).tolist(),
        }
    instance_union = np.zeros(labels.shape, dtype=bool)
    for label_id in plan["selected_labels"]:
        instance_union |= instance_mask(labels, label_id)
    masks = arm_masks(instance_union, params)
    edited_labels = np.array(labels, copy=True)
    edited_labels[instance_union] = 0
    return {
        "eligible": True,
        "reason": None,
        "dapi": output,
        "labels": edited_labels,
        "selected_labels": plan["selected_labels"],
        "removed": removed,
        "instance_mask": instance_union,
        "edited_mask": masks["edited_mask"],
        "unchanged_mask": masks["unchanged_mask"],
        "border_touching": masks["border_touching"],
        "unchanged_usable": masks["unchanged_usable"],
        "dapi_sha256": sha256_array(output),
        "mask_sha256": sha256_array(instance_union),
    }


def select_insertion_referent(labels: np.ndarray) -> dict:
    """D09.2 referent: area closest to the row median area; tie lowest label."""
    ids = instance_ids(labels)
    if not ids:
        raise IneligibleRow("no_instance")
    areas = {label_id: instance_area(labels, label_id) for label_id in ids}
    median_area = float(np.median([areas[label_id] for label_id in ids]))
    referent = min(
        ids,
        key=lambda label_id: (abs(areas[label_id] - median_area), label_id),
    )
    return {
        "referent_label": referent,
        "areas": areas,
        "median_area": median_area,
        "referent_area": areas[referent],
    }


def arm_masks(instance_union: np.ndarray, params: dict | None = None) -> dict:
    """D09.4 edited/unchanged masks with border reporting (no imputation)."""
    params = frozen_parameters() if params is None else params
    instance_union = np.asarray(instance_union, dtype=bool)
    edited = instance_union | binary_dilate(
        instance_union, params["edited_dilation_px"]
    )
    unchanged = ~binary_dilate(instance_union, params["unchanged_dilation_px"])
    touching = instance_touches_border(instance_union)
    return {
        "edited_mask": edited,
        "unchanged_mask": unchanged,
        "border_touching": touching,
        "unchanged_usable": not touching,
        "edited_pixels": int(edited.sum()),
        "unchanged_pixels": int(unchanged.sum()),
        "edited_fraction": float(edited.mean()) if edited.size else 0.0,
        "unchanged_fraction": float(unchanged.mean()) if unchanged.size else 0.0,
    }


def _placement_candidates(
    labels: np.ndarray,
    referent_mask: np.ndarray,
    params: dict,
) -> dict:
    """Place a copy of the referent mask on the frozen 32-px grid.

    Candidate anchors are the bounding-box top-left positions on the frozen grid
    (multiples of ``grid_px`` beginning at ``border_margin_px``). A candidate is
    valid only when every inserted pixel is at least ``border_margin_px`` from
    the border and the inserted mask does not overlap existing instances dilated
    by ``overlap_clearance_px``. The objective is maximum minimum Euclidean
    distance from the inserted centroid to existing instance centroids; ties use
    smallest (row, col) anchor then smallest (y, x) inserted centroid.
    """
    rows, cols = np.nonzero(referent_mask)
    if rows.size == 0:
        raise IneligibleRow("empty_referent")
    r0, r1 = int(rows.min()), int(rows.max())
    c0, c1 = int(cols.min()), int(cols.max())
    patch = np.asarray(referent_mask, dtype=bool)[r0:r1 + 1, c0:c1 + 1]
    height, width = patch.shape
    image_rows, image_cols = labels.shape
    margin = int(params["border_margin_px"])
    grid = int(params["grid_px"])
    clearance = binary_dilate(
        np.asarray(labels) > 0, int(params["overlap_clearance_px"])
    )
    _, centroids = instance_centroids(labels)

    best = None
    candidate_count = 0
    for anchor_row in range(margin, image_rows - margin + 1, grid):
        if anchor_row + height > image_rows - margin:
            continue
        for anchor_col in range(margin, image_cols - margin + 1, grid):
            if anchor_col + width > image_cols - margin:
                continue
            placed = np.zeros(labels.shape, dtype=bool)
            placed[anchor_row:anchor_row + height, anchor_col:anchor_col + width] = patch
            if np.any(placed & clearance):
                continue
            placed_rows, placed_cols = np.nonzero(placed)
            if (
                placed_rows.min() < margin
                or placed_rows.max() >= image_rows - margin
                or placed_cols.min() < margin
                or placed_cols.max() >= image_cols - margin
            ):
                continue
            centroid_y = float(placed_rows.mean())
            centroid_x = float(placed_cols.mean())
            if len(centroids):
                distances = np.hypot(
                    centroids[:, 0] - centroid_y, centroids[:, 1] - centroid_x
                )
                min_distance = float(distances.min())
            else:
                min_distance = float("inf")
            candidate_count += 1
            key = (-min_distance, anchor_row, anchor_col, centroid_y, centroid_x)
            if best is None or key < best["key"]:
                best = {
                    "key": key,
                    "inserted_mask": placed,
                    "anchor_row": anchor_row,
                    "anchor_col": anchor_col,
                    "centroid_y": centroid_y,
                    "centroid_x": centroid_x,
                    "min_distance": min_distance,
                }
    if best is None:
        raise IneligibleRow("no_valid_insertion_site")
    best.pop("key")
    best["candidate_count"] = candidate_count
    return best


def insert_instance(
    dapi: np.ndarray,
    labels: np.ndarray,
    params: dict | None = None,
) -> dict:
    """Frozen insertion: copy the deterministic referent to the best grid site."""
    params = frozen_parameters() if params is None else params
    referent = select_insertion_referent(labels)
    referent_mask = instance_mask(labels, referent["referent_label"])
    placement = _placement_candidates(labels, referent_mask, params)
    inserted_mask = placement["inserted_mask"]
    output = np.array(dapi, copy=True)
    output[inserted_mask] = dapi[referent_mask]
    masks = arm_masks(inserted_mask, params)
    next_label = (max(instance_ids(labels), default=0) + 1)
    inserted_labels = np.array(labels, copy=True)
    inserted_labels[inserted_mask] = next_label
    return {
        "eligible": True,
        "reason": None,
        "dapi": output,
        "labels": inserted_labels,
        "referent_label": referent["referent_label"],
        "referent_area": referent["referent_area"],
        "row_median_area": referent["median_area"],
        "inserted_label": next_label,
        "inserted_mask": inserted_mask,
        "destination": [placement["anchor_row"], placement["anchor_col"]],
        "inserted_centroid": [
            placement["centroid_y"],
            placement["centroid_x"],
        ],
        "min_distance_to_existing_centroids": placement["min_distance"],
        "candidate_count": placement["candidate_count"],
        "edited_mask": masks["edited_mask"],
        "unchanged_mask": masks["unchanged_mask"],
        "border_touching": masks["border_touching"],
        "unchanged_usable": masks["unchanged_usable"],
        "dapi_sha256": sha256_array(output),
        "mask_sha256": sha256_array(inserted_mask),
    }


def perturb_row(
    dapi: np.ndarray,
    labels: np.ndarray,
    params: dict | None = None,
) -> dict:
    """Build every independent arm for one row; ineligible arms are enumerated."""
    params = frozen_parameters() if params is None else params
    eligibility = row_eligibility(labels, params)
    result = {
        "eligibility": eligibility,
        "control": {
            "dapi_sha256": sha256_array(dapi),
            "identical_pixels": True,
        },
        "blank": {
            "dapi": blank_dapi(dapi),
            "dapi_sha256": sha256_array(blank_dapi(dapi)),
            "all_zero": True,
            "masks": "NOT_APPLICABLE",
        },
        "shuffle": {
            "dapi": shuffle_dapi(dapi),
            "dapi_sha256": sha256_array(shuffle_dapi(dapi)),
            "shift": [257, 131],
            "spatial_axes": [0, 1],
            "masks": "NOT_APPLICABLE",
        },
    }
    try:
        result["deletion"] = delete_instances(dapi, labels, params)
    except IneligibleRow as exc:
        result["deletion"] = {
            "eligible": False,
            "reason": str(exc),
            "imputed": False,
            "masks": "NOT_APPLICABLE",
        }
    try:
        result["insertion"] = insert_instance(dapi, labels, params)
    except IneligibleRow as exc:
        result["insertion"] = {
            "eligible": False,
            "reason": str(exc),
            "imputed": False,
            "masks": "NOT_APPLICABLE",
        }
    return result


# ---------------------------------------------------------------------------
# Report-only metric scaffolding (PREP §5); no pass/fail thresholds
# ---------------------------------------------------------------------------


def location_metrics(
    input_labels: np.ndarray,
    predicted_labels: np.ndarray,
    max_distance_px: float = MATCH_RADIUS_PX,
) -> dict:
    """Hungarian centroid matching at the frozen P0.3 20-px radius."""
    _, input_centroids = instance_centroids(input_labels)
    _, predicted_centroids = instance_centroids(predicted_labels)
    input_count = int(len(input_centroids))
    predicted_count = int(len(predicted_centroids))
    matched_distances: list[float] = []
    if input_count and predicted_count:
        distances = np.hypot(
            input_centroids[:, None, 0] - predicted_centroids[None, :, 0],
            input_centroids[:, None, 1] - predicted_centroids[None, :, 1],
        )
        input_indices, predicted_indices = linear_sum_assignment(distances)
        matched_distances = [
            float(distances[i, j])
            for i, j in zip(input_indices, predicted_indices)
            if distances[i, j] <= max_distance_px
        ]
    tp = len(matched_distances)
    fp = predicted_count - tp
    fn = input_count - tp
    precision = tp / predicted_count if predicted_count else None
    recall = tp / input_count if input_count else None
    f1 = (
        2.0 * tp / (2.0 * tp + fp + fn)
        if (2 * tp + fp + fn) > 0
        else None
    )
    return {
        "input_count": input_count,
        "predicted_count": predicted_count,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "location_precision": precision,
        "location_recall": recall,
        "location_F1": f1,
        "median_centroid_distance_px": (
            float(np.median(matched_distances)) if matched_distances else None
        ),
        "matched_distances_px": matched_distances,
        "match_radius_px": float(max_distance_px),
    }


def count_metrics(input_count: int, predicted_count: int) -> dict:
    delta = int(predicted_count) - int(input_count)
    return {
        "count_error": (
            abs(delta) / int(input_count) if int(input_count) > 0 else None
        ),
        "signed_count_delta": delta,
        "count_ratio": (
            float(predicted_count) / int(input_count)
            if int(input_count) > 0
            else None
        ),
    }


def _intensity_scale(dtype: np.dtype) -> tuple[float | None, float | None]:
    dtype = np.dtype(dtype)
    if np.issubdtype(dtype, np.bool_):
        return 0.0, 1.0
    if np.issubdtype(dtype, np.integer):
        info = np.iinfo(dtype)
        return float(info.min), float(info.max)
    return None, None


def intensity_metrics(
    array: np.ndarray,
    value_min: float | None = None,
    value_max: float | None = None,
) -> dict:
    """Exact-scale intensity readouts; no invented saturation threshold."""
    array = np.asarray(array)
    if array.size == 0:
        raise ValueError("intensity metrics require a non-empty array")
    dtype_min, dtype_max = _intensity_scale(array.dtype)
    value_min = dtype_min if value_min is None else float(value_min)
    value_max = dtype_max if value_max is None else float(value_max)
    if value_max is None and np.issubdtype(array.dtype, np.floating):
        observed_max = float(np.max(array))
        if observed_max <= 1.0:
            value_max = 1.0
        elif observed_max <= 255.0:
            value_max = 255.0
    if value_min is None and np.issubdtype(array.dtype, np.floating):
        value_min = 0.0
    values = array.astype(np.float64, copy=False)
    saturated = (
        float(np.mean(values >= value_max)) if value_max is not None else None
    )
    black = float(np.mean(values <= value_min)) if value_min is not None else None
    blank = (
        bool(np.all(values == value_min)) if value_min is not None else None
    )
    return {
        "mean": float(values.mean()),
        "p99": float(np.percentile(values, 99)),
        "saturated_fraction": saturated,
        "black_fraction": black,
        "blank_output": blank,
        "value_min": value_min,
        "value_max": value_max,
    }


def mask_metrics(
    predicted_labels: np.ndarray,
    edited_mask: np.ndarray | None,
    unchanged_mask: np.ndarray | None,
) -> dict:
    """Mask pixel counts and predicted-centroid occupancy; report-only."""
    predicted_ids, centroids = instance_centroids(predicted_labels)
    output = {
        "predicted_instances": len(predicted_ids),
        "edited_mask_pixels": None,
        "unchanged_mask_pixels": None,
        "edited_predicted_count": None,
        "unchanged_predicted_count": None,
        "edited_predicted_rate": None,
        "unchanged_predicted_rate": None,
    }
    for name, mask in (("edited", edited_mask), ("unchanged", unchanged_mask)):
        if mask is None:
            continue
        mask = np.asarray(mask, dtype=bool)
        if mask.shape != predicted_labels.shape:
            raise ValueError(f"{name} mask shape does not match prediction labels")
        output[f"{name}_mask_pixels"] = int(mask.sum())
        if len(centroids):
            inside = np.array(
                [bool(mask[int(round(y)), int(round(x))]) for y, x in centroids]
            )
            count = int(inside.sum())
        else:
            count = 0
        output[f"{name}_predicted_count"] = count
        output[f"{name}_predicted_rate"] = (
            count / len(predicted_ids) if predicted_ids else None
        )
    return output


def arm_metrics(
    input_labels: np.ndarray,
    predicted_array: np.ndarray,
    predicted_labels: np.ndarray,
    edited_mask: np.ndarray | None = None,
    unchanged_mask: np.ndarray | None = None,
    value_min: float | None = None,
    value_max: float | None = None,
) -> dict:
    """Per-row report-only metrics for one arm (PREP §5)."""
    location = location_metrics(input_labels, predicted_labels)
    counts = count_metrics(
        location["input_count"], location["predicted_count"]
    )
    intensity = intensity_metrics(
        predicted_array, value_min=value_min, value_max=value_max
    )
    masks = mask_metrics(predicted_labels, edited_mask, unchanged_mask)
    return {
        "location": location,
        "counts": counts,
        "intensity": intensity,
        "masks": masks,
        "split": "NOT_ASSESSABLE",
        "merge": "NOT_ASSESSABLE",
        "artifacts": "NOT_ASSESSABLE",
        "pass_fail": None,
        "note": (
            "Detector/matching values are proxies, not pathology labels; split, "
            "merge, and artifact counts require a frozen implementation/rubric."
        ),
    }


def _finite_mean(values: list[float | None]) -> float | None:
    finite = [float(value) for value in values if value is not None and math.isfinite(value)]
    return float(np.mean(finite)) if finite else None


def grouped_bootstrap(
    rows: list[dict],
    metric_names: tuple[str, ...],
    group_key: str = "group_id",
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> dict:
    """Source-group cluster bootstrap, paired rows, percentile intervals."""
    groups = sorted({row[group_key] for row in rows})
    if not groups:
        return {
            "resamples": resamples,
            "seed": seed,
            "group": group_key,
            "groups": 0,
            "metrics": {},
        }
    indices_by_group = [
        np.array(
            [i for i, row in enumerate(rows) if row[group_key] == group],
            dtype=np.int64,
        )
        for group in groups
    ]
    values = {
        name: np.array(
            [
                np.nan if row.get(name) is None else float(row[name])
                for row in rows
            ],
            dtype=np.float64,
        )
        for name in metric_names
    }
    rng = np.random.default_rng(seed)
    samples: dict[str, list[float]] = {name: [] for name in metric_names}
    for _ in range(resamples):
        selected = rng.integers(0, len(indices_by_group), len(indices_by_group))
        indices = np.concatenate([indices_by_group[i] for i in selected])
        for name, array in values.items():
            finite = array[indices]
            finite = finite[np.isfinite(finite)]
            if finite.size:
                samples[name].append(float(finite.mean()))
    metrics = {}
    for name, array in values.items():
        observed = array[np.isfinite(array)]
        boot = np.array(samples[name], dtype=np.float64)
        if not observed.size or not boot.size:
            metrics[name] = {
                "mean": None,
                "ci95": None,
                "bootstrap_sd": None,
                "denominator": int(observed.size),
            }
            continue
        metrics[name] = {
            "mean": float(observed.mean()),
            "ci95": [float(value) for value in np.percentile(boot, [2.5, 97.5])],
            "bootstrap_sd": float(boot.std(ddof=1)) if boot.size > 1 else 0.0,
            "denominator": int(observed.size),
        }
    return {
        "resamples": resamples,
        "seed": seed,
        "group": group_key,
        "groups": len(groups),
        "scope": "source-prefix cluster bootstrap; prefixes are not verified patient IDs",
        "metrics": metrics,
    }


def summarize_arm(rows: list[dict]) -> dict:
    """Micro/macro, density, p99, blank, split/merge, per-source, bootstrap CIs.

    Report-only: ``numeric_pass_fail_limit`` is the frozen ``None`` and no
    acceptance rule is applied.
    """
    if not rows:
        raise ValueError("summarize_arm requires at least one row")
    total_tp = sum(int(row.get("tp", 0)) for row in rows)
    total_fp = sum(int(row.get("fp", 0)) for row in rows)
    total_fn = sum(int(row.get("fn", 0)) for row in rows)
    micro_denominator = 2 * total_tp + total_fp + total_fn
    micro_precision = (
        total_tp / (total_tp + total_fp)
        if (total_tp + total_fp) > 0
        else None
    )
    micro_recall = (
        total_tp / (total_tp + total_fn)
        if (total_tp + total_fn) > 0
        else None
    )
    micro_f1 = (
        2.0 * total_tp / micro_denominator if micro_denominator > 0 else None
    )
    input_counts = [row.get("input_count") for row in rows]
    predicted_counts = [row.get("predicted_count") for row in rows]
    density_r = None
    if (
        all(value is not None for value in input_counts)
        and all(value is not None for value in predicted_counts)
    ):
        x = np.array(input_counts, dtype=np.float64)
        y = np.array(predicted_counts, dtype=np.float64)
        if x.size >= 2 and np.std(x) > 0 and np.std(y) > 0:
            density_r = float(np.corrcoef(x, y)[0, 1])
    split_values = [
        row["split"] for row in rows
        if isinstance(row.get("split"), (int, float))
        and math.isfinite(float(row["split"]))
    ]
    merge_values = [
        row["merge"] for row in rows
        if isinstance(row.get("merge"), (int, float))
        and math.isfinite(float(row["merge"]))
    ]
    by_source = []
    for group in sorted({row.get("group_id") for row in rows}):
        group_rows = [row for row in rows if row.get("group_id") == group]
        by_source.append({
            "group_id": group,
            "n": len(group_rows),
            "mean_location_F1": _finite_mean(
                [row.get("location_F1") for row in group_rows]
            ),
            "mean_count_error": _finite_mean(
                [row.get("count_error") for row in group_rows]
            ),
            "mean_p99": _finite_mean([row.get("p99") for row in group_rows]),
            "blank_output_rate": _finite_mean(
                [
                    float(bool(row["blank_output"]))
                    if row.get("blank_output") is not None else None
                    for row in group_rows
                ]
            ),
        })
    bootstrap = grouped_bootstrap(
        rows,
        (
            "location_precision",
            "location_recall",
            "location_F1",
            "count_error",
            "p99",
            "blank_output",
        ),
    )
    return {
        "n": len(rows),
        "total_tp": total_tp,
        "total_fp": total_fp,
        "total_fn": total_fn,
        "micro_location_precision": micro_precision,
        "micro_location_recall": micro_recall,
        "micro_location_F1": micro_f1,
        "mean_location_F1": _finite_mean(
            [row.get("location_F1") for row in rows]
        ),
        "mean_count_error": _finite_mean(
            [row.get("count_error") for row in rows]
        ),
        "count_density_pearson_r": density_r,
        "mean_p99": _finite_mean([row.get("p99") for row in rows]),
        "blank_output_rate": _finite_mean(
            [
                float(bool(row["blank_output"]))
                if row.get("blank_output") is not None else None
                for row in rows
            ]
        ),
        "split": float(np.mean(split_values)) if split_values else "NOT_ASSESSABLE",
        "merge": float(np.mean(merge_values)) if merge_values else "NOT_ASSESSABLE",
        "by_source": by_source,
        "grouped_bootstrap": bootstrap,
        "mode": "report_only",
        "numeric_pass_fail_limit": None,
        "directional_limits": "UNKNOWN_NOT_A_PROMOTION_GATE",
    }


# ---------------------------------------------------------------------------
# Synthetic-only self-check
# ---------------------------------------------------------------------------


def _synthetic_labels(
    size: int = 128,
    count: int = 6,
    start: int = 20,
    spacing: int = 32,
) -> np.ndarray:
    labels = np.zeros((size, size), dtype=np.int32)
    for i in range(count):
        row = start + (i // 3) * spacing
        col = start + (i % 3) * spacing
        labels[row:row + 6, col:col + 6] = i + 1
    return labels


def _synthetic_dapi(labels: np.ndarray) -> np.ndarray:
    size = labels.shape[0]
    dapi = (np.add.outer(np.arange(size), np.arange(size)) % 200).astype(np.uint8)
    for label_id in instance_ids(labels):
        dapi[instance_mask(labels, label_id)] = 10 + 7 * label_id
    return dapi


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise FrozenViolation(message)


def self_check_synthetic() -> dict:
    """Small-array determinism/fail-closed/mask/insertion self-check only."""
    verify_rule()
    rule = load_frozen_rule()
    params = frozen_parameters(rule)
    assert_primary_outputs_absent()
    checks: list[str] = []

    # Frozen values and row selection.
    _check(params["expected_rows"] == 63, "frozen rows are not 63")
    _check(params["indices"] == tuple(range(0, 621, 10)), "frozen row indices changed")
    checks.append("frozen_rule_hash_and_d09_values")

    # Deterministic synthetic fixture.
    labels = _synthetic_labels()
    dapi = _synthetic_dapi(labels)
    checks.append("synthetic_fixture")

    # Blank and shuffle arms.
    blank = blank_dapi(dapi)
    _check(blank.shape == dapi.shape and blank.dtype == dapi.dtype, "blank shape/dtype")
    _check(not np.any(blank), "blank arm is not all-zero")
    shuffled = shuffle_dapi(dapi)
    _check(shuffled.shape == dapi.shape, "shuffle shape changed")
    _check(
        np.array_equal(shuffled, np.roll(dapi, (257, 131), axis=(0, 1))),
        "shuffle differs from frozen np.roll(257,131)",
    )
    checks.extend(["blank_all_zero_identical_pixels", "shuffle_np_roll_257_131"])

    # Eligibility and missing/empty-ring fail-closed behavior.
    eligibility = row_eligibility(labels, params)
    _check(eligibility["eligible"] is True, "synthetic row should be eligible")
    empty_labels = np.zeros_like(labels)
    empty_status = row_eligibility(empty_labels, params)
    _check(
        empty_status["eligible"] is False
        and empty_status["reason"] == "no_instance",
        "missing instance did not fail closed",
    )
    full_labels = np.ones_like(labels)
    full_status = row_eligibility(full_labels, params)
    _check(
        full_status["eligible"] is False
        and full_status["reason"] == "empty_ring",
        "empty ring did not fail closed",
    )
    try:
        delete_instances(dapi, empty_labels, params)
    except IneligibleRow:
        pass
    else:
        raise FrozenViolation("deletion accepted a row with no instance")
    try:
        insert_instance(dapi, empty_labels, params)
    except IneligibleRow:
        pass
    else:
        raise FrozenViolation("insertion accepted a row with no instance")
    try:
        ring_median(dapi, full_labels, 1, params)
    except IneligibleRow:
        pass
    else:
        raise FrozenViolation("empty-ring median did not fail closed")
    checks.append("missing_instance_and_empty_ring_fail_closed")

    # Deletion: every fourth by centroid, ring-median fill, masks, determinism.
    selected = select_deletion_instances(labels)
    _check(selected == [4], f"deletion selection expected [4], got {selected}")
    deleted = delete_instances(dapi, labels, params)
    _check(deleted["selected_labels"] == [4], "deletion plan changed")
    expected_median = np.rint(
        np.median(dapi[ring_mask(labels, 4, params["ring_inner_px"], params["ring_outer_px"])])
    ).astype(dapi.dtype)
    _check(
        np.all(deleted["dapi"][labels == 4] == expected_median),
        "deletion fill is not the original ring median",
    )
    untouched = labels != 4
    _check(
        np.array_equal(deleted["dapi"][untouched], dapi[untouched]),
        "deletion changed unedited pixels",
    )
    _check(
        np.array_equal(deleted["edited_mask"], binary_dilate(labels == 4, 2)),
        "deletion edited mask is not instance union dilate(2)",
    )
    _check(
        np.array_equal(deleted["unchanged_mask"], ~binary_dilate(labels == 4, 6)),
        "deletion unchanged mask is not complement of dilate(6)",
    )
    _check(deleted["border_touching"] is False, "interior deletion flagged at border")
    deleted_again = delete_instances(dapi, labels, params)
    _check(
        np.array_equal(deleted["dapi"], deleted_again["dapi"])
        and deleted["mask_sha256"] == deleted_again["mask_sha256"],
        "deletion is not deterministic",
    )
    checks.extend([
        "deletion_every_fourth_by_centroid",
        "deletion_ring_median_2_6px",
        "deletion_masks_instance_dilate2_and_complement_dilate6",
        "deletion_deterministic",
    ])

    # Border-touching row is reported, not imputed.
    border_labels = _synthetic_labels(size=128, count=3)
    border_labels[122:128, 122:128] = 4
    border_deleted = delete_instances(_synthetic_dapi(border_labels), border_labels, params)
    _check(border_deleted["selected_labels"] == [4], "border deletion selection changed")
    _check(border_deleted["border_touching"] is True, "border-touching row not flagged")
    _check(border_deleted["unchanged_usable"] is False, "border row used for unchanged stats")
    checks.append("border_touching_excluded_from_unchanged_stats")

    # Insertion: referent, grid margin, clearance, masks, determinism.
    insertion_labels = _synthetic_labels(size=256, count=6, start=20, spacing=48)
    insertion_dapi = _synthetic_dapi(insertion_labels)
    inserted = insert_instance(insertion_dapi, insertion_labels, params)
    _check(inserted["referent_label"] == 1, "insertion referent tie-break changed")
    _check(
        inserted["destination"][0] % params["grid_px"] == 0
        and inserted["destination"][1] % params["grid_px"] == 0,
        "insertion anchor is not on the frozen grid",
    )
    inserted_rows, inserted_cols = np.nonzero(inserted["inserted_mask"])
    margin = params["border_margin_px"]
    _check(
        inserted_rows.min() >= margin
        and inserted_rows.max() < insertion_labels.shape[0] - margin
        and inserted_cols.min() >= margin
        and inserted_cols.max() < insertion_labels.shape[1] - margin,
        "insertion violates the frozen border margin",
    )
    clearance = binary_dilate(
        insertion_labels > 0, params["overlap_clearance_px"]
    )
    _check(
        not np.any(inserted["inserted_mask"] & clearance),
        "insertion overlaps existing instances within 2 px clearance",
    )
    _check(
        np.array_equal(
            inserted["edited_mask"],
            inserted["inserted_mask"] | binary_dilate(inserted["inserted_mask"], 2),
        ),
        "insertion edited mask is not instance union dilate(2)",
    )
    _check(
        np.array_equal(
            inserted["unchanged_mask"],
            ~binary_dilate(inserted["inserted_mask"], 6),
        ),
        "insertion unchanged mask is not complement of dilate(6)",
    )
    _check(
        np.array_equal(
            inserted["dapi"][inserted["inserted_mask"]],
            insertion_dapi[insertion_labels == 1],
        ),
        "insertion did not copy referent DAPI values",
    )
    inserted_again = insert_instance(insertion_dapi, insertion_labels, params)
    _check(
        np.array_equal(inserted["dapi"], inserted_again["dapi"])
        and inserted["destination"] == inserted_again["destination"]
        and inserted["mask_sha256"] == inserted_again["mask_sha256"],
        "insertion is not deterministic",
    )
    inserted["inserted_mask"] = None  # keep the JSON report small
    inserted["edited_mask"] = None
    inserted["unchanged_mask"] = None
    inserted["dapi"] = None
    inserted["labels"] = None
    inserted_again = None
    checks.extend([
        "insertion_referent_closest_to_median_area_lowest_label",
        "insertion_32px_grid_border_margin_2px_clearance",
        "insertion_masks_instance_dilate2_and_complement_dilate6",
        "insertion_copies_referent_pixels_and_is_deterministic",
    ])

    # Report-only metric scaffold.
    gt = np.zeros((100, 100), dtype=np.int32)
    for i, (row, col) in enumerate([(10, 10), (30, 30), (50, 50)]):
        gt[row:row + 4, col:col + 4] = i + 1
    pred = np.zeros_like(gt)
    pred[10:14, 10:14] = 1
    pred[32:36, 30:34] = 2
    pred[70:74, 70:74] = 4
    metrics = location_metrics(gt, pred)
    _check(
        (metrics["tp"], metrics["fp"], metrics["fn"]) == (2, 1, 1),
        f"metric matching changed: {metrics['tp'], metrics['fp'], metrics['fn']}",
    )
    _check(
        math.isclose(metrics["location_F1"], 2.0 / 3.0, rel_tol=0, abs_tol=1e-12),
        "metric F1 changed",
    )
    intensity = intensity_metrics(np.array([[255, 0], [0, 0]], dtype=np.uint8))
    _check(
        math.isclose(intensity["saturated_fraction"], 0.25, rel_tol=0, abs_tol=1e-12)
        and math.isclose(intensity["black_fraction"], 0.75, rel_tol=0, abs_tol=1e-12)
        and intensity["blank_output"] is False,
        "intensity scaffold changed",
    )
    _check(
        intensity_metrics(np.zeros((2, 2), dtype=np.uint8))["blank_output"] is True,
        "blank-output scaffold changed",
    )
    synthetic_rows = [
        {
            "group_id": "A", "tp": 2, "fp": 0, "fn": 0,
            "location_precision": 1.0, "location_recall": 1.0,
            "location_F1": 1.0, "count_error": 0.0, "p99": 10.0,
            "blank_output": False, "split": None, "merge": None,
            "input_count": 10, "predicted_count": 10,
        },
        {
            "group_id": "B", "tp": 1, "fp": 1, "fn": 1,
            "location_precision": 0.5, "location_recall": 0.5,
            "location_F1": 0.5, "count_error": 0.0, "p99": 20.0,
            "blank_output": True, "split": None, "merge": None,
            "input_count": 10, "predicted_count": 10,
        },
    ]
    summary = summarize_arm(synthetic_rows)
    summary_again = summarize_arm(synthetic_rows)
    _check(summary == summary_again, "grouped bootstrap is not deterministic")
    _check(summary["numeric_pass_fail_limit"] is None, "a pass/fail limit appeared")
    _check(
        summary["split"] == "NOT_ASSESSABLE"
        and summary["merge"] == "NOT_ASSESSABLE",
        "unfrozen split/merge was not NOT_ASSESSABLE",
    )
    _check(len(summary["by_source"]) == 2, "per-source grouping changed")
    _check(
        summary["grouped_bootstrap"]["resamples"] == BOOTSTRAP_RESAMPLES
        and summary["grouped_bootstrap"]["seed"] == BOOTSTRAP_SEED,
        "bootstrap settings changed",
    )
    checks.extend([
        "hungarian_location_20px",
        "exact_scale_intensity_and_blank",
        "report_only_split_merge_and_bootstrap",
    ])

    heavy = sorted(
        module for module in ("torch", "tensorflow", "h5py") if module in sys.modules
    )
    _check(not heavy, f"self-check imported heavy runtime modules: {heavy}")
    checks.append("no_torch_tensorflow_h5py_import")

    return {
        "status": "R3B_SYNTHETIC_SELF_CHECK_PASS_NO_MODEL_NO_IMAGE_INFERENCE",
        "rule_sha256": RULE_SHA256,
        "frozen_rule_sha256": FROZEN_RULE_SHA256,
        "frozen_d09": {
            name: params[name]
            for name in (
                "ring_inner_px", "ring_outer_px", "ring_width_px", "grid_px",
                "border_margin_px", "overlap_clearance_px", "edited_dilation_px",
                "unchanged_dilation_px", "expected_rows", "numeric_pass_fail_limit",
            )
        },
        "image_arrays_loaded": 0,
        "model_loads": 0,
        "inference": False,
        "synthetic_checks": checks,
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "scipy": __import__("scipy").__version__,
    }


# ---------------------------------------------------------------------------
# Gated execution refusal
# ---------------------------------------------------------------------------


def execute_refusal() -> None:
    """Verify frozen identity, then refuse: inference/preflight/window absent."""
    verified = verify_inputs()
    verify_frozen_rule(FROZEN_RULE)
    frozen_parameters()
    raise ExecutionNotAuthorized(
        "EXECUTION_NOT_AUTHORIZED: frozen perturbations are implemented, but a "
        "fresh dated owner inference window and a SAFE crash_guard preflight are "
        f"still required; {len(verified)} inputs verified without model load"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--self-check-synthetic", action="store_true")
    mode.add_argument("--self-check", action="store_true", help="alias")
    mode.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    try:
        if args.execute:
            execute_refusal()
        if not (args.self_check_synthetic or args.self_check):
            print(
                "R3B: use --self-check-synthetic. --execute is gated and still "
                "refuses until a dated owner window and SAFE preflight exist.",
                file=sys.stderr,
            )
            return 2
        print(json.dumps(self_check_synthetic(), indent=2, sort_keys=True))
        return 0
    except (FrozenViolation, ExecutionNotAuthorized, IneligibleRow) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
