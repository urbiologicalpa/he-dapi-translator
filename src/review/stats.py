"""Small, dependency-light statistics for blinded reader studies.

These are screening/analysis helpers, not a replacement for a validated MRMC
package. They are deliberately explicit so the protocol and the numbers can be
audited.
"""
from __future__ import annotations

from collections import Counter
from typing import Callable, Sequence

import numpy as np


def _as_2d(values: Sequence[Sequence[float]], name: str) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    if array.ndim != 2:
        raise ValueError(f"{name} must be a 2D array (rows x raters)")
    if array.shape[1] < 2:
        raise ValueError(f"{name} needs at least two raters")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} contains missing/non-finite values")
    return array


def fleiss_kappa(
    ratings: Sequence[Sequence[int]] | Sequence[Sequence[float]],
    categories: Sequence[int] | None = None,
) -> float:
    """Fleiss' kappa for a complete items x raters integer rating matrix."""
    array = np.asarray(ratings)
    if array.ndim != 2:
        raise ValueError("ratings must be a 2D items x raters matrix")
    n_items, n_raters = array.shape
    if n_items < 1 or n_raters < 2:
        raise ValueError("need at least one item and two raters")
    if array.dtype.kind not in "iu":
        if not np.all(np.equal(np.mod(array, 1), 0)):
            raise ValueError("ratings must be integer category codes")
        array = array.astype(int)

    if categories is None:
        categories = sorted(int(value) for value in np.unique(array))
    categories = list(categories)
    if not categories:
        raise ValueError("categories must be non-empty")
    index = {value: i for i, value in enumerate(categories)}
    counts = np.zeros((n_items, len(categories)), dtype=float)
    for row, ratings_row in enumerate(array):
        for value in ratings_row:
            if int(value) not in index:
                raise ValueError(f"rating {value!r} is not in categories")
            counts[row, index[int(value)]] += 1

    p_item = (np.sum(counts * counts, axis=1) - n_raters) / (n_raters * (n_raters - 1))
    p_bar = float(np.mean(p_item))
    p_category = np.sum(counts, axis=0) / (n_items * n_raters)
    p_expected = float(np.sum(p_category * p_category))
    if np.isclose(p_expected, 1.0):
        return 1.0
    return (p_bar - p_expected) / (1.0 - p_expected)


def cohen_kappa(a: Sequence[int], b: Sequence[int]) -> float:
    """Cohen's kappa for two complete rating vectors."""
    left = np.asarray(a)
    right = np.asarray(b)
    if left.shape != right.shape or left.ndim != 1:
        raise ValueError("a and b must be 1D vectors of equal length")
    if left.size == 0:
        raise ValueError("rating vectors must be non-empty")
    categories = sorted({int(value) for value in np.concatenate([left, right])})
    index = {value: i for i, value in enumerate(categories)}
    confusion = np.zeros((len(categories), len(categories)), dtype=float)
    for first, second in zip(left, right):
        confusion[index[int(first)], index[int(second)]] += 1
    total = confusion.sum()
    observed = float(np.trace(confusion) / total)
    expected = float(np.sum(confusion.sum(axis=0) * confusion.sum(axis=1)) / (total * total))
    if np.isclose(expected, 1.0):
        return 1.0
    return (observed - expected) / (1.0 - expected)


def icc_2_1(matrix: Sequence[Sequence[float]]) -> float:
    """ICC(2,1): two-way random effects, absolute agreement, single rater."""
    array = _as_2d(matrix, "matrix")
    n_targets, n_raters = array.shape
    if n_targets < 2 or n_raters < 2:
        raise ValueError("ICC(2,1) needs at least two targets and two raters")
    grand = float(array.mean())
    row_means = array.mean(axis=1)
    col_means = array.mean(axis=0)
    ss_rows = n_raters * float(np.sum((row_means - grand) ** 2))
    ss_cols = n_targets * float(np.sum((col_means - grand) ** 2))
    residual = array - row_means[:, None] - col_means[None, :] + grand
    ss_error = float(np.sum(residual ** 2))
    ms_rows = ss_rows / (n_targets - 1)
    ms_cols = ss_cols / (n_raters - 1)
    ms_error = ss_error / ((n_targets - 1) * (n_raters - 1))
    denominator = ms_rows + (n_raters - 1) * ms_error + n_raters * (ms_cols - ms_error) / n_targets
    if np.isclose(denominator, 0.0):
        return 1.0 if np.isclose(ms_rows, ms_error) else 0.0
    return float((ms_rows - ms_error) / denominator)


def bootstrap_ci(
    values: Sequence[float],
    statistic: Callable[[np.ndarray], float] = np.mean,
    n_boot: int = 2000,
    alpha: float = 0.05,
    seed: int | None = None,
) -> dict:
    """Percentile bootstrap CI for a 1D statistic."""
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or array.size == 0:
        raise ValueError("values must be a non-empty 1D vector")
    if n_boot < 100:
        raise ValueError("n_boot must be >= 100")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be between 0 and 1")
    rng = np.random.default_rng(seed)
    samples = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        draw = rng.choice(array, size=array.size, replace=True)
        samples[i] = statistic(draw)
    low, high = np.percentile(samples, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {
        "estimate": float(statistic(array)),
        "ci_low": float(low),
        "ci_high": float(high),
        "alpha": alpha,
        "n_boot": n_boot,
        "n": int(array.size),
    }


def paired_reader_effect(
    real: Sequence[Sequence[float]],
    synth: Sequence[Sequence[float]],
    n_boot: int = 2000,
    alpha: float = 0.05,
    seed: int | None = None,
) -> dict:
    """Paired reader-average effect with a two-way (readers x cases) bootstrap.

    Positive values mean the synthetic score is higher than the real score. The
    bootstrap resamples both readers and cases, which is the minimum honest
    uncertainty model for an MRMC-style comparison.
    """
    real_array = _as_2d(real, "real")
    synth_array = _as_2d(synth, "synth")
    if real_array.shape != synth_array.shape:
        raise ValueError("real and synth must have the same shape")
    if n_boot < 100:
        raise ValueError("n_boot must be >= 100")
    difference = synth_array - real_array
    n_readers, n_cases = difference.shape
    rng = np.random.default_rng(seed)
    samples = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        reader_idx = rng.integers(0, n_readers, size=n_readers)
        case_idx = rng.integers(0, n_cases, size=n_cases)
        draw = difference[np.ix_(reader_idx, case_idx)]
        samples[i] = float(draw.mean())
    low, high = np.percentile(samples, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {
        "estimate": float(difference.mean()),
        "ci_low": float(low),
        "ci_high": float(high),
        "n_readers": int(n_readers),
        "n_cases": int(n_cases),
        "alpha": alpha,
        "n_boot": n_boot,
        "direction": "synth_minus_real",
    }


def delphi_summary(values: Sequence[float], agreement_window: float = 1.0) -> dict:
    """Median/IQR and percent within +/- window for a Likert item."""
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or array.size == 0:
        raise ValueError("values must be a non-empty 1D vector")
    median = float(np.median(array))
    q1, q3 = np.percentile(array, [25, 75])
    within = np.abs(array - median) <= agreement_window
    counts = Counter(float(value) for value in array)
    return {
        "n": int(array.size),
        "median": median,
        "q1": float(q1),
        "q3": float(q3),
        "iqr": float(q3 - q1),
        "percent_within_window": float(within.mean()),
        "agreement_window": float(agreement_window),
        "distribution": {str(key): int(value) for key, value in sorted(counts.items())},
    }


def hierarchical_cluster_consensus(
    score_matrix: Sequence[Sequence[float]],
    distance_threshold: float = 0.5,
) -> dict:
    """Average-linkage clustering of raters by normalized score-profile distance.

    Simple majority vote can dilute clinically relevant judgments; clustering
    raters with similar profiles and summarizing within clusters is more robust
    in heterogeneous expert panels. Distance is normalized RMSE, not
    correlation: a constant severity offset is a real disagreement and should
    not be hidden by perfect rank correlation.
    """
    array = np.asarray(score_matrix, dtype=float)
    if array.ndim != 2:
        raise ValueError("score_matrix must be raters x items")
    if not np.isfinite(array).all():
        raise ValueError("score_matrix contains missing/non-finite values")
    n_raters, n_items = array.shape
    if n_raters < 1:
        raise ValueError("score_matrix needs at least one rater")
    if n_raters == 1 or n_items < 2:
        consensus = np.median(array, axis=0).tolist()
        return {
            "n_raters": n_raters,
            "n_items": n_items,
            "clusters": [[0]] if n_raters else [],
            "cluster_labels": [0] * n_raters,
            "cluster_consensus": [consensus] if n_raters else [],
            "consensus": consensus,
            "n_clusters": 1 if n_raters else 0,
        }

    scale = max(1.0, float(np.std(array)))
    distance = np.zeros((n_raters, n_raters), dtype=float)
    for i in range(n_raters):
        for j in range(i + 1, n_raters):
            rmse = float(np.sqrt(np.mean((array[i] - array[j]) ** 2)))
            value = rmse / scale
            distance[i, j] = value
            distance[j, i] = value

    clusters: list[list[int]] = [[i] for i in range(n_raters)]
    while len(clusters) > 1:
        best: tuple[float, int, int] | None = None
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                members_i = clusters[i]
                members_j = clusters[j]
                pair = distance[np.ix_(members_i, members_j)]
                average = float(pair.mean())
                if best is None or average < best[0]:
                    best = (average, i, j)
        if best is None or best[0] > distance_threshold:
            break
        _, i, j = best
        clusters[i] = sorted(clusters[i] + clusters[j])
        del clusters[j]

    clusters = sorted(clusters, key=lambda members: members[0])
    labels = [0] * n_raters
    for label, members in enumerate(clusters):
        for member in members:
            labels[member] = label
    cluster_consensus = [
        np.median(array[members], axis=0).tolist() for members in clusters
    ]
    consensus = np.median(np.asarray(cluster_consensus), axis=0).tolist()
    return {
        "n_raters": n_raters,
        "n_items": n_items,
        "clusters": clusters,
        "cluster_labels": labels,
        "cluster_consensus": cluster_consensus,
        "consensus": consensus,
        "n_clusters": len(clusters),
    }
