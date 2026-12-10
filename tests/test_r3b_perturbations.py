"""Focused synthetic tests for the frozen R3B perturbation implementation.

No model, H5 decode, detector, GPU, Kaggle, network, or real inference is used.
"""
import math

import numpy as np

from scripts.research import s4_r3b as r3b


def _labels(size=128, count=6, start=20, spacing=32):
    labels = np.zeros((size, size), dtype=np.int32)
    for i in range(count):
        row = start + (i // 3) * spacing
        col = start + (i % 3) * spacing
        labels[row:row + 6, col:col + 6] = i + 1
    return labels


def _dapi(labels):
    size = labels.shape[0]
    dapi = (np.add.outer(np.arange(size), np.arange(size)) % 200).astype(np.uint8)
    for label_id in r3b.instance_ids(labels):
        dapi[r3b.instance_mask(labels, label_id)] = 10 + 7 * label_id
    return dapi


def test_frozen_rule_values_and_eligibility():
    params = r3b.frozen_parameters()
    assert params["ring_inner_px"] == 2
    assert params["ring_outer_px"] == 6
    assert params["grid_px"] == 32
    assert params["border_margin_px"] == 32
    assert params["overlap_clearance_px"] == 2
    assert params["expected_rows"] == 63
    assert params["numeric_pass_fail_limit"] is None
    assert r3b.verify_frozen_rule() == r3b.FROZEN_RULE_SHA256

    labels = _labels()
    status = r3b.row_eligibility(labels, params)
    assert status["eligible"] is True
    assert status["n_instances"] == 6

    missing = r3b.row_eligibility(np.zeros_like(labels), params)
    assert missing["eligible"] is False
    assert missing["reason"] == "no_instance"

    full = r3b.row_eligibility(np.ones_like(labels), params)
    assert full["eligible"] is False
    assert full["reason"] == "empty_ring"


def test_eligibility_enumeration_never_imputes():
    params = r3b.frozen_parameters()
    good = _labels()
    empty = np.zeros_like(good)
    report = r3b.enumerate_eligibility(
        [{"index": 0, "labels": good}, {"index": 10, "labels": empty}], params
    )
    assert report["n_rows"] == 2
    assert report["eligible_count"] == 1
    assert report["eligible_indices"] == [0]
    assert report["missing_or_ineligible"] == [
        {"index": 10, "reason": "no_instance"}
    ]
    assert report["imputed_rows"] == 0


def test_blank_and_shuffle_are_frozen():
    labels = _labels()
    dapi = _dapi(labels)
    blank = r3b.blank_dapi(dapi)
    assert blank.shape == dapi.shape and blank.dtype == dapi.dtype
    assert not np.any(blank)
    shuffled = r3b.shuffle_dapi(dapi)
    assert np.array_equal(shuffled, np.roll(dapi, (257, 131), axis=(0, 1)))


def test_deletion_uses_every_fourth_and_ring_median():
    params = r3b.frozen_parameters()
    labels = _labels()
    dapi = _dapi(labels)
    assert r3b.select_deletion_instances(labels) == [4]
    result = r3b.delete_instances(dapi, labels, params)
    ring = r3b.ring_mask(
        labels, 4, params["ring_inner_px"], params["ring_outer_px"]
    )
    expected = np.rint(np.median(dapi[ring])).astype(dapi.dtype)
    assert np.all(result["dapi"][labels == 4] == expected)
    untouched = labels != 4
    assert np.array_equal(result["dapi"][untouched], dapi[untouched])
    assert np.all(result["labels"][labels == 4] == 0)
    assert np.array_equal(
        result["edited_mask"], r3b.binary_dilate(labels == 4, 2)
    )
    assert np.array_equal(
        result["unchanged_mask"], ~r3b.binary_dilate(labels == 4, 6)
    )
    again = r3b.delete_instances(dapi, labels, params)
    assert np.array_equal(result["dapi"], again["dapi"])
    assert result["mask_sha256"] == again["mask_sha256"]


def test_deletion_fails_closed_on_missing_instance_or_empty_ring():
    params = r3b.frozen_parameters()
    labels = _labels()
    dapi = _dapi(labels)
    try:
        r3b.delete_instances(dapi, np.zeros_like(labels), params)
    except r3b.IneligibleRow:
        pass
    else:
        raise AssertionError("deletion accepted a row with no instance")
    try:
        r3b.ring_median(dapi, np.ones_like(labels), 1, params)
    except r3b.IneligibleRow:
        pass
    else:
        raise AssertionError("empty ring did not fail closed")


def test_insertion_referent_grid_margin_clearance_and_determinism():
    params = r3b.frozen_parameters()
    labels = _labels(size=256, count=6, start=20, spacing=48)
    dapi = _dapi(labels)
    result = r3b.insert_instance(dapi, labels, params)
    assert result["referent_label"] == 1
    assert result["destination"][0] % 32 == 0
    assert result["destination"][1] % 32 == 0
    rows, cols = np.nonzero(result["inserted_mask"])
    assert rows.min() >= 32
    assert rows.max() < labels.shape[0] - 32
    assert cols.min() >= 32
    assert cols.max() < labels.shape[1] - 32
    clearance = r3b.binary_dilate(labels > 0, 2)
    assert not np.any(result["inserted_mask"] & clearance)
    assert np.array_equal(
        result["dapi"][result["inserted_mask"]], dapi[labels == 1]
    )
    assert np.array_equal(
        result["edited_mask"],
        result["inserted_mask"] | r3b.binary_dilate(result["inserted_mask"], 2),
    )
    assert np.array_equal(
        result["unchanged_mask"], ~r3b.binary_dilate(result["inserted_mask"], 6)
    )
    again = r3b.insert_instance(dapi, labels, params)
    assert np.array_equal(result["dapi"], again["dapi"])
    assert result["destination"] == again["destination"]


def test_insertion_fails_closed_when_no_instance():
    params = r3b.frozen_parameters()
    labels = np.zeros((128, 128), dtype=np.int32)
    try:
        r3b.insert_instance(_dapi(_labels()), labels, params)
    except r3b.IneligibleRow:
        pass
    else:
        raise AssertionError("insertion accepted a row with no instance")


def test_border_touching_rows_are_excluded_from_unchanged_stats():
    params = r3b.frozen_parameters()
    labels = _labels(size=128, count=3)
    labels[122:128, 122:128] = 4
    result = r3b.delete_instances(_dapi(labels), labels, params)
    assert result["selected_labels"] == [4]
    assert result["border_touching"] is True
    assert result["unchanged_usable"] is False


def test_metric_scaffold_is_report_only_and_deterministic():
    gt = np.zeros((100, 100), dtype=np.int32)
    for i, (row, col) in enumerate([(10, 10), (30, 30), (50, 50)]):
        gt[row:row + 4, col:col + 4] = i + 1
    pred = np.zeros_like(gt)
    pred[10:14, 10:14] = 1
    pred[32:36, 30:34] = 2
    pred[70:74, 70:74] = 4
    metrics = r3b.location_metrics(gt, pred)
    assert (metrics["tp"], metrics["fp"], metrics["fn"]) == (2, 1, 1)
    assert math.isclose(metrics["location_F1"], 2.0 / 3.0, rel_tol=0, abs_tol=1e-12)

    intensity = r3b.intensity_metrics(
        np.array([[255, 0], [0, 0]], dtype=np.uint8)
    )
    assert intensity["saturated_fraction"] == 0.25
    assert intensity["black_fraction"] == 0.75
    assert intensity["blank_output"] is False

    row = {
        "group_id": "A", "tp": 1, "fp": 0, "fn": 0,
        "location_precision": 1.0, "location_recall": 1.0,
        "location_F1": 1.0, "count_error": 0.0, "p99": 10.0,
        "blank_output": False, "split": None, "merge": None,
        "input_count": 10, "predicted_count": 10,
    }
    summary = r3b.summarize_arm([row])
    assert summary["numeric_pass_fail_limit"] is None
    assert summary["split"] == "NOT_ASSESSABLE"
    assert summary["merge"] == "NOT_ASSESSABLE"
    assert summary["grouped_bootstrap"]["seed"] == 20261102
    assert summary == r3b.summarize_arm([row])
