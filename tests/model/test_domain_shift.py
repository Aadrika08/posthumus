"""Tests for the deterministic feature-drift / OOD module."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from pipeline.model.config import FEATURE_ORDER
from pipeline.model.domain_shift import (
    DRIFT_REJECT_THRESHOLD,
    FACED_REFERENCE_FEATURES,
    OOD_REJECT_THRESHOLD,
    collect_cohort_features,
    drift_payload_from_reference,
    feature_drift_score,
    feature_mean_std,
    ks_summary,
    ood_score,
    per_feature_mean_std,
    write_reference_stats,
)


def _tensor(n_epochs: int, mean: float, std: float) -> np.ndarray:
    rng = np.random.default_rng(seed=hash((mean, std)) & 0xFFFFFFFF)
    return rng.normal(loc=mean, scale=std, size=(n_epochs, 14, 512)).astype(np.float32)


def test_feature_mean_std_uses_one_summary_number():
    features = np.random.default_rng(0).normal(size=(40, len(FEATURE_ORDER)))
    summary = feature_mean_std(features)
    assert summary.n_samples == 40
    assert summary.mean == pytest.approx(
        float(np.mean(features, axis=0).mean()), rel=1e-6, abs=1e-6
    )
    assert summary.std == pytest.approx(
        float(np.std(features, axis=0).mean()), rel=1e-6, abs=1e-6
    )
    assert summary.to_dict() == {
        "mean": summary.mean,
        "std": summary.std,
        "n_samples": 40,
    }


def test_feature_mean_std_rejects_wrong_width():
    bad = np.zeros((10, len(FEATURE_ORDER) - 1))
    with pytest.raises(ValueError, match="feature width"):
        feature_mean_std(bad)


def test_per_feature_mean_std_returns_one_value_per_feature():
    features = np.random.default_rng(1).normal(size=(20, len(FEATURE_ORDER)))
    means = per_feature_mean_std(features)
    assert len(means) == len(FEATURE_ORDER)
    assert tuple(round(value, 6) for value in means[:3]) == tuple(
        round(float(features[:, index].mean()), 6) for index in range(3)
    )


def test_per_feature_mean_std_rejects_empty():
    with pytest.raises(ValueError, match="empty matrix"):
        per_feature_mean_std(np.empty((0, len(FEATURE_ORDER))))


def test_feature_drift_score_returns_per_feature_deltas():
    reference = [0.0] * len(FEATURE_ORDER)
    candidate = [0.0] * len(FEATURE_ORDER)
    candidate[3] = 0.5
    summary = feature_drift_score(reference, candidate)
    assert summary["max_abs_drift"] == pytest.approx(0.5)
    assert summary["max_drift_feature"] == FEATURE_ORDER[3]
    assert summary["mean_abs_drift"] == pytest.approx(0.5 / len(FEATURE_ORDER))


def test_ks_summary_flags_distributed_shift_on_synthetic_features():
    rng = np.random.default_rng(2)
    reference = rng.normal(loc=0.0, scale=1.0, size=(300, len(FEATURE_ORDER)))
    candidate = rng.normal(loc=2.0, scale=1.0, size=(300, len(FEATURE_ORDER)))
    summary = ks_summary(reference, candidate)
    assert summary["rejected_features_at_0_05"] == len(FEATURE_ORDER)
    assert summary["rejected_fraction"] == pytest.approx(1.0)
    assert all(
        value <= DRIFT_REJECT_THRESHOLD
        for value in summary["pvalues"].values()
    )


def test_ks_summary_accepts_null_shift_on_identical_distributions():
    rng = np.random.default_rng(3)
    reference = rng.normal(loc=0.0, scale=1.0, size=(200, len(FEATURE_ORDER)))
    candidate = rng.normal(loc=0.0, scale=1.0, size=(200, len(FEATURE_ORDER)))
    summary = ks_summary(reference, candidate)
    assert summary["rejected_fraction"] < 0.5


def test_ood_score_quantifies_mean_shift():
    reference = [0.0] * len(FEATURE_ORDER)
    candidate = [0.0] * len(FEATURE_ORDER)
    candidate[0] = 1.0
    assert ood_score(reference, candidate) == pytest.approx(1.0 / len(FEATURE_ORDER))


def test_collect_cohort_features_stacks_one_bucket_per_cohort():
    cohort_a = _tensor(8, mean=0.0, std=1.0)
    cohort_b = _tensor(5, mean=0.0, std=1.0)
    buckets = collect_cohort_features([("counters", cohort_a), ("lonely", cohort_b)])
    assert set(buckets) == {"counters", "lonely"}
    assert buckets["counters"].shape == (8, 14, 512)
    assert buckets["lonely"].shape == (5, 14, 512)


def test_collect_cohort_features_rejects_wrong_tensor_shape():
    bad = np.zeros((4, 12, 128), dtype=np.float32)
    with pytest.raises(ValueError, match="shape"):
        collect_cohort_features([("counters", bad)])


def test_write_and_load_reference_roundtrip(tmp_path):
    means = [0.1] * len(FEATURE_ORDER)
    overall = feature_mean_std(np.full((20, len(FEATURE_ORDER)), 0.1))
    destination = write_reference_stats(
        feature_means=means,
        overall=overall,
        output_path=tmp_path / "faced_reference_features.json",
    )
    payload = json.loads(Path(destination).read_text(encoding="utf-8"))
    assert payload["feature_count"] == FACED_REFERENCE_FEATURES
    assert payload["model_version"] == "v0.3.0"
    assert payload["feature_means"] == means


def test_drift_payload_aggregates_per_cohort_summaries():
    rng = np.random.default_rng(4)
    reference = {
        "model_version": "v0.3.0",
        "feature_order": list(FEATURE_ORDER),
        "feature_means": [0.0] * len(FEATURE_ORDER),
        "overall": {
            "mean": 0.0, "std": 1.0, "n_samples": 123,
        },
        "n_recordings": 123,
    }
    reference_features = rng.normal(0.0, 1.0, (400, len(FEATURE_ORDER)))
    counters = rng.normal(loc=2.0, scale=1.0, size=(400, len(FEATURE_ORDER)))
    lonely = rng.normal(loc=-2.0, scale=1.0, size=(400, len(FEATURE_ORDER)))
    payload = drift_payload_from_reference(
        reference,
        cohorts=("counters", "lonely"),
        cohort_means={
            "counters": per_feature_mean_std(counters),
            "lonely": per_feature_mean_std(lonely),
        },
        cohort_feature_buckets={
            "counters": counters,
            "lonely": lonely,
        },
        reference_features=reference_features,
    )
    assert payload["feature_count"] == FACED_REFERENCE_FEATURES
    assert payload["ood_reject_threshold"] == OOD_REJECT_THRESHOLD
    assert {item["cohort"] for item in payload["cohorts"]} == {"counters", "lonely"}
    for item in payload["cohorts"]:
        assert item["ks_rejected_features_at_0_05"] >= 70 // 4
        assert item["drift_mean_abs"] > 0.0
        assert isinstance(item["ood_score"], float)
