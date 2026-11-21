"""Tests for the M2 nuclei-utility proxy and blinded review helpers."""
import numpy as np
import pytest

from src.models.eval_nuclear import (
    _blind_pair,
    _he_foreground_stats,
    _label_stats,
    _match_centroids,
    _match_objects,
    _predict,
    _review_indices,
    detector_metadata,
    segment_nuclei,
)
from src.models.eval_offline import _cluster_bootstrap


def _discs(shape=(128, 128)) -> np.ndarray:
    image = np.zeros(shape, dtype=np.uint8)
    yy, xx = np.ogrid[:shape[0], :shape[1]]
    for y, x in ((25, 25), (25, 90), (88, 55)):
        image[(yy - y) ** 2 + (xx - x) ** 2 <= 11 ** 2] = 180
    return image


def test_classical_segmenter_finds_well_separated_nuclei():
    labels = segment_nuclei(_discs())
    assert labels.max() == 3
    assert len(np.unique(labels)) - 1 == 3


def test_object_matching_is_one_to_one_at_iou_half():
    gt = np.zeros((64, 64), dtype=np.int32)
    pred = np.zeros((64, 64), dtype=np.int32)
    gt[5:20, 5:20] = 1
    gt[35:50, 35:50] = 2
    pred[5:20, 5:20] = 1
    pred[35:50, 35:50] = 2
    pred[55:62, 55:62] = 3
    result = _match_objects(gt, pred)
    assert result["gt_count"] == 2
    assert result["pred_count"] == 3
    assert (result["tp"], result["fp"], result["fn"]) == (2, 1, 0)
    assert result["precision"] == pytest.approx(2 / 3)
    assert result["recall"] == 1.0
    assert result["F1"] == pytest.approx(0.8)
    with pytest.raises(ValueError, match="shapes differ"):
        _match_objects(gt, pred[:-1])


def test_object_matching_reports_split_merge_and_centroid_error():
    gt = np.zeros((64, 64), dtype=np.int32)
    pred = np.zeros((64, 64), dtype=np.int32)
    gt[5:25, 5:25] = 1
    pred[5:15, 5:25] = 1
    pred[15:25, 5:25] = 2
    gt[40:55, 40:55] = 2
    pred[40:55, 40:55] = 3
    result = _match_objects(gt, pred)
    assert result["split_gt"] == 1
    assert result["split_rate"] == 0.5
    assert result["merge_pred"] == 0
    assert result["mean_centroid_error_px"] is not None
    assert result["median_centroid_dx_px"] == pytest.approx(0.0)


def test_centroid_matching_is_cross_modality_distance_not_iou():
    gt = np.zeros((64, 64), dtype=np.int32)
    pred = np.zeros((64, 64), dtype=np.int32)
    gt[10:20, 10:20] = 1
    pred[12:22, 11:21] = 1
    result = _match_centroids(gt, pred, max_distance=5.0)
    assert result["tp"] == 1
    assert result["location_F1"] == 1.0
    assert result["median_centroid_distance_px"] == pytest.approx(np.sqrt(5))
    far = _match_centroids(gt, pred, max_distance=0.5)
    assert far["tp"] == 0
    assert far["location_F1"] == 0.0


def test_label_stats_centroids_and_he_saturation_metrics():
    labels = np.zeros((8, 8), dtype=np.int32)
    labels[2:4, 2:4] = 1
    centroids, areas = _label_stats(labels, 1)
    assert np.allclose(centroids[0], [2.5, 2.5])
    assert areas[0] == 4
    he = np.zeros((8, 8, 3), dtype=np.uint8)
    he[:2] = 255
    stats = _he_foreground_stats(he)
    assert stats["saturated_fraction"] == pytest.approx(0.25)
    assert stats["black_fraction"] == pytest.approx(0.75)
    assert stats["blank_output"] is False


def test_detector_metadata_marks_stardist_as_manual_review_pending():
    meta = detector_metadata("stardist")
    assert meta["name"] == "stardist_2D_versatile_fluo"
    assert "MANUAL_REVIEW_PENDING" in meta["status"]
    with pytest.raises(ValueError, match="unknown nuclei detector"):
        detector_metadata("magic")


def test_empty_objects_are_explicit_not_nan():
    empty = np.zeros((16, 16), dtype=np.int32)
    result = _match_objects(empty, empty)
    assert result["F1"] == 1.0
    assert result["precision"] == 1.0
    assert result["recall"] == 1.0


def test_review_sampling_and_blinding_are_deterministic():
    indices = _review_indices(630, 16)
    assert len(indices) == 16
    assert indices[0] == 0 and indices[-1] == 629
    assert indices == sorted(set(indices))
    first = [_blind_pair(20261102, index) for index in indices]
    second = [_blind_pair(20261102, index) for index in indices]
    assert first == second
    assert {tuple(roles) for _, roles in first} == {
        ("ground_truth", "prediction"),
        ("prediction", "ground_truth"),
    }


def test_custom_bootstrap_metric_selection_reuses_source_groups():
    rows = [
        {"index": 0, "group_id": "A", "F1": 0.0, "L1": 99.0},
        {"index": 1, "group_id": "A", "F1": 1.0, "L1": 99.0},
        {"index": 2, "group_id": "B", "F1": 1.0, "L1": 99.0},
    ]
    result = _cluster_bootstrap(
        rows, resamples=100, seed=7, metric_names=("F1",)
    )
    assert set(result["metrics"]) == {"F1"}
    assert result["metrics"]["F1"]["mean"] == pytest.approx(2 / 3)
    assert result["groups"] == 2


def test_predict_keeps_generator_0_to_1_range():
    import torch

    class Constant(torch.nn.Module):
        def forward(self, x, *args):
            shape = (1, 3, 4, 4) if x.shape[1] == 1 else (1, 1, 4, 4)
            return torch.full(shape, 0.5)

    forward = _predict(np.zeros((4, 4, 3), dtype=np.uint8),
                       np.zeros((4, 4), dtype=np.uint8),
                       "he2dapi", Constant(), False)
    reverse = _predict(np.zeros((4, 4, 3), dtype=np.uint8),
                       np.zeros((4, 4), dtype=np.uint8),
                       "dapi2he", Constant(), False)
    assert forward.shape == (4, 4) and np.all(forward == 127)
    assert reverse.shape == (4, 4, 3) and np.all(reverse == 127)


def test_predict_appends_normalized_prior_channel():
    import torch

    class Capture(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.channels = None
            self.values = None

        def forward(self, x, *args):
            self.channels = x.shape[1]
            self.values = x.detach().clone()
            return torch.full((1, 1, 4, 4), 0.5)

    generator = Capture()
    prior = np.zeros((4, 4), dtype=np.uint8)
    prior[:, 2:] = 255
    _predict(np.zeros((4, 4, 3), dtype=np.uint8),
             np.zeros((4, 4), dtype=np.uint8),
             "he2dapi", generator, False, source_extra=[prior])
    assert generator.channels == 4
    assert torch.allclose(generator.values[0, 3, 0, :2],
                          torch.full((2,), -1.0))
    assert torch.allclose(generator.values[0, 3, 0, 2:],
                          torch.full((2,), 1.0))


def test_predict_center_pads_smaller_prior_without_rescaling():
    import torch

    class Capture(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.channels = None
            self.values = None

        def forward(self, x, *args):
            self.channels = x.shape[1]
            self.values = x.detach().clone()
            return torch.full((1, 1, 8, 8), 0.5)

    generator = Capture()
    prior = np.zeros((4, 4), dtype=np.uint8)
    prior[1:3, 1:3] = 255
    _predict(np.zeros((8, 8, 3), dtype=np.uint8),
             np.zeros((8, 8), dtype=np.uint8),
             "he2dapi", generator, False, source_extra=[prior])
    assert generator.channels == 4
    channel = generator.values[0, 3]
    assert torch.allclose(channel[:3, :], torch.full((3, 8), -1.0))
    assert torch.allclose(channel[3:5, 3:5], torch.full((2, 2), 1.0))
    assert torch.allclose(channel[5:, :], torch.full((3, 8), -1.0))


def test_safe_segment_nuclei_he_short_circuits_flat_output():
    from src.models.eval_nuclear import safe_segment_nuclei_he

    flat = np.full((32, 32, 3), 254, dtype=np.uint8)
    labels = safe_segment_nuclei_he(flat)
    assert labels.shape == (32, 32)
    assert labels.max() == 0


def test_safe_segment_nuclei_stardist_short_circuits_flat_output():
    from src.models.eval_nuclear import safe_segment_nuclei_stardist

    flat = np.full((32, 32), 7, dtype=np.uint8)
    labels = safe_segment_nuclei_stardist(flat)
    assert labels.shape == (32, 32)
    assert labels.max() == 0


def test_segment_nuclei_he_short_circuits_zero_contrast_before_tf():
    from src.models.eval_nuclear import segment_nuclei_he

    image = np.full((64, 64, 3), 255, dtype=np.uint8)
    image[0, 0] = 0
    labels = segment_nuclei_he(image, prob_thresh=0.05)
    assert labels.shape == (64, 64)
    assert labels.max() == 0
