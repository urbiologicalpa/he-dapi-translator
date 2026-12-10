#!/usr/bin/env python3
"""S3-050/R3B paired-counterfactual battery: PREPARATION SKELETON ONLY.

This file deliberately contains no model loading and no image inference. It can
verify frozen constants/input hashes and run a small synthetic self-check. The
`--execute` path verifies the frozen rule and every registered input hash, then
refuses because a fresh owner inference window has not been granted and the
unfrozen perturbation parameters (D09) remain unresolved.

Do not add model/inference code here without a new owner-frozen protocol and a
new dated PREP. The frozen R3B rule is:

    S3-032-R3B-v1|selected_generator_sha256=8d275c83...|protocol=unregistered_val512_same_63_stride10_rows_same_detector_settings_as_P0.3|control=unperturbed_DAPI_output_on_identical_pixels|experiments=independent_paired_blank_deletion_insertion_shuffle_each_one_input_change_no_cross_arm_selection|gate=paired_invention_omission_displacement_saturation_blank_counts_rates_grouped_CIs_complete_no_zero_hallucination_claim|RSS<=1GiB|wall_stop=12h|budget=0_T4h|stop=first_complete_fixed_battery_or_technical_stop|test945=sealed
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research/s4/reverse/r3b"
DATE = "20261210"
RESULT = OUT / f"r3b_{DATE}.json"
PER_IMAGE = OUT / f"r3b_{DATE}_per_image.jsonl"
MANIFEST = OUT / f"run_manifest_{DATE}.json"
SHA_SUMS = OUT / f"r3b_{DATE}.SHA256SUMS"

RULE = (
    "S3-032-R3B-v1|selected_generator_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|"
    "protocol=unregistered_val512_same_63_stride10_rows_same_detector_settings_as_P0.3|"
    "control=unperturbed_DAPI_output_on_identical_pixels|"
    "experiments=independent_paired_blank_deletion_insertion_shuffle_each_one_input_change_no_cross_arm_selection|"
    "gate=paired_invention_omission_displacement_saturation_blank_counts_rates_grouped_CIs_complete_no_zero_hallucination_claim|"
    "RSS<=1GiB|wall_stop=12h|budget=0_T4h|stop=first_complete_fixed_battery_or_technical_stop|test945=sealed"
)
RULE_SHA256 = "6c9d861ecd1249eb778dc0ae64a3a025610bb316fa6b21ed45d30710a238281e"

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

# D09 of the S3-048 proposal is still owner-unfrozen. These implementation
# details are intentionally not guessed by this skeleton.
UNRESOLVED_D09 = (
    "ring_median_inner_outer_radius",
    "insertion_instance_referent",
    "insertion_destination_margin_and_tie_break",
    "edited_and_unchanged_mask_erosion",
    "artifact_rubric_and_numeric_response_limits",
    "eligible_rows_and_missing_instance_handling",
)


class FrozenViolation(RuntimeError):
    """A rule/input/output invariant failed."""


class ExecutionNotAuthorized(RuntimeError):
    """The run was requested without a fresh owner inference window."""


class ParameterUnfrozen(RuntimeError):
    """A perturbation parameter is not owner-frozen."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_rule() -> str:
    actual = hashlib.sha256(RULE.encode("utf-8")).hexdigest()
    if actual != RULE_SHA256:
        raise FrozenViolation(f"rule sha mismatch: {actual} != {RULE_SHA256}")
    return actual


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


def blank_dapi(dapi: np.ndarray) -> np.ndarray:
    """Frozen blank arm: all-zero DAPI on identical pixels."""
    return np.zeros_like(dapi)


def shuffle_dapi(dapi: np.ndarray) -> np.ndarray:
    """Frozen shuffle arm: np.roll by (257,131) on the two spatial axes."""
    return np.roll(dapi, shift=(257, 131), axis=(0, 1))


def _centroid_sort_key(labels: np.ndarray, label_id: int) -> tuple[float, float, int]:
    rows, cols = np.nonzero(labels == label_id)
    return (float(rows.mean()), float(cols.mean()), int(label_id))


def select_deletion_instances(labels: np.ndarray) -> list[int]:
    """Every fourth DAPI instance sorted by centroid (literal frozen order)."""
    ids = [int(i) for i in np.unique(labels) if int(i) != 0]
    ids.sort(key=lambda label_id: _centroid_sort_key(labels, label_id))
    return ids[3::4]


def delete_instances(
    dapi: np.ndarray,
    labels: np.ndarray,
    ring_inner_px: int | None = None,
    ring_outer_px: int | None = None,
) -> np.ndarray:
    """Fail closed until D09 freezes the surrounding-ring geometry."""
    selected = select_deletion_instances(labels)
    if not selected:
        raise ParameterUnfrozen("no eligible deletion instance in this row")
    if ring_inner_px is None or ring_outer_px is None:
        raise ParameterUnfrozen(
            "D09_unfrozen: surrounding-ring median inner/outer radius"
        )
    # Not implemented in the preparation skeleton. A frozen implementation must
    # fill selected-instance pixels from the surrounding-ring median of unchanged
    # DAPI and must record the perturbation map SHA before output review.
    raise ParameterUnfrozen("D09_unfrozen: deletion fill not implemented")


def insert_instance(*_args, **_kwargs) -> np.ndarray:
    """Fail closed until D09 freezes the insertion referent and placement."""
    raise ParameterUnfrozen(
        "D09_unfrozen: insertion instance referent, 32-px grid margin/tie-break"
    )


def _synthetic_labels(size: int = 64, count: int = 8) -> np.ndarray:
    labels = np.zeros((size, size), dtype=np.int32)
    for i in range(count):
        r = 2 + i * 7
        labels[r:r + 4, 2:6] = i + 1
    return labels


def self_check() -> dict:
    verify_rule()
    assert_outputs_absent()

    dapi = np.arange(64 * 64, dtype=np.uint16).reshape(64, 64)
    blank = blank_dapi(dapi)
    if blank.shape != dapi.shape or np.any(blank != 0):
        raise FrozenViolation("blank arm is not all-zero same-shape DAPI")

    shuffled = shuffle_dapi(dapi)
    if shuffled.shape != dapi.shape or not np.array_equal(shuffled, np.roll(dapi, (257, 131), axis=(0, 1))):
        raise FrozenViolation("shuffle arm differs from frozen np.roll(257,131)")

    labels = _synthetic_labels()
    selected = select_deletion_instances(labels)
    if selected != [4, 8]:
        raise FrozenViolation(f"deletion selection expected [4,8], got {selected}")
    try:
        delete_instances(dapi, labels)
    except ParameterUnfrozen:
        pass
    else:
        raise FrozenViolation("deletion did not fail closed on unfrozen ring geometry")
    try:
        insert_instance(dapi, labels)
    except ParameterUnfrozen:
        pass
    else:
        raise FrozenViolation("insertion did not fail closed on unfrozen D09")

    heavy = sorted(m for m in ("torch", "tensorflow", "h5py") if m in sys.modules)
    if heavy:
        raise FrozenViolation(f"self-check imported heavy runtime modules: {heavy}")

    return {
        "status": "R3B_PREP_SELF_CHECK_PASS_NO_MODEL_NO_IMAGE_INFERENCE",
        "rule_sha256": RULE_SHA256,
        "inputs_verified": False,
        "image_arrays_loaded": 0,
        "model_loads": 0,
        "inference": False,
        "unresolved_d09": list(UNRESOLVED_D09),
        "synthetic_checks": [
            "blank_all_zero_same_shape",
            "shuffle_np_roll_257_131",
            "deletion_every_fourth_by_centroid",
            "deletion_fail_closed_without_ring_geometry",
            "insertion_fail_closed_without_owner_freeze",
            "no_torch_tensorflow_h5py_import",
            "final_outputs_absent",
        ],
        "python": sys.version.split()[0],
        "numpy": np.__version__,
    }


def execute_refusal() -> None:
    """Verify frozen identity, then refuse: no inference is implemented/allowed."""
    verified = verify_inputs()
    assert_outputs_absent()
    raise ExecutionNotAuthorized(
        "EXECUTION_NOT_AUTHORIZED: fresh owner inference window required; "
        f"{len(verified)} inputs verified but model/inference code is absent; "
        "D09 perturbation parameters remain unfrozen"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--self-check", action="store_true")
    mode.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    try:
        if args.execute:
            execute_refusal()
        if not args.self_check:
            print(
                "R3B preparation skeleton: use --self-check. "
                "--execute is gated and still refuses (owner inference window absent).",
                file=sys.stderr,
            )
            return 2
        print(json.dumps(self_check(), indent=2, sort_keys=True))
        return 0
    except (FrozenViolation, ExecutionNotAuthorized, ParameterUnfrozen) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
