"""Feature-drift and OOD diagnostics for the v0.4 projection cohorts."""

from __future__ import annotations

import json
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import ks_2samp

from pipeline.model.config import FEATURE_ORDER

FACED_REFERENCE_FILENAME = "faced_reference_features.json"
FACED_REFERENCE_FEATURES = len(FEATURE_ORDER)
DRIFT_REJECT_THRESHOLD = 0.05
OOD_REJECT_THRESHOLD = 0.05


@dataclass(frozen=True)
class FeatureStatistic:
    mean: float
    std: float
    n_samples: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "mean": float(self.mean),
            "std": float(self.std),
            "n_samples": int(self.n_samples),
        }


@dataclass(frozen=True)
class CohortFeatureStats:
    cohort: str
    n_recordings: int
    n_epochs: int
    feature_stats: tuple[FeatureStatistic, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "cohort": self.cohort,
            "n_recordings": self.n_recordings,
            "n_epochs": self.n_epochs,
            "feature_stats": [stat.to_dict() for stat in self.feature_stats],
            "feature_order": list(FEATURE_ORDER),
        }


def _validate_finite(name: str, value: float) -> float:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    return float(value)


def feature_mean_std(features: np.ndarray) -> FeatureStatistic:
    """Summarize one [epochs, features] matrix as mean/std/n."""
    if features.ndim != 2:
        raise ValueError(f"features must be 2D, got shape {features.shape}")
    if features.shape[1] != len(FEATURE_ORDER):
        raise ValueError(
            f"feature width {features.shape[1]} != expected {len(FEATURE_ORDER)}"
        )
    n_samples = int(features.shape[0])
    if n_samples == 0:
        raise ValueError("cannot compute feature stats for an empty epoch matrix")
    mean = float(np.mean(features, axis=0).mean())
    std = float(np.std(features, axis=0).mean())
    return FeatureStatistic(
        mean=_validate_finite("mean", mean),
        std=_validate_finite("std", std),
        n_samples=n_samples,
    )


def per_feature_mean_std(features: np.ndarray) -> tuple[float, ...]:
    """Return per-feature mean along [epochs, features] (must have shape [n, F])."""
    if features.ndim != 2 or features.shape[1] != len(FEATURE_ORDER):
        raise ValueError(
            f"features must be shape [epochs, {len(FEATURE_ORDER)}], got {features.shape}"
        )
    if features.shape[0] == 0:
        raise ValueError("cannot compute per-feature stats for an empty matrix")
    means = np.mean(features, axis=0)
    if not np.isfinite(means).all():
        raise ValueError("non-finite means detected in feature matrix")
    return tuple(float(value) for value in means)


def feature_drift_score(
    reference: Sequence[float],
    candidate: Sequence[float],
) -> dict[str, Any]:
    """Compute standardized mean-shift drift per feature and an aggregate score."""
    if len(reference) != len(FEATURE_ORDER) or len(candidate) != len(FEATURE_ORDER):
        raise ValueError(
            f"reference/candidate must align with FEATURE_ORDER ({len(FEATURE_ORDER)})"
        )
    deltas = [candidate[i] - reference[i] for i in range(len(reference))]
    abs_deltas = [abs(value) for value in deltas]
    mean_abs = sum(abs_deltas) / len(abs_deltas)
    return {
        "mean_abs_drift": float(mean_abs),
        "max_abs_drift": float(max(abs_deltas)),
        "max_drift_feature": str(FEATURE_ORDER[abs_deltas.index(max(abs_deltas))]),
        "per_feature_delta": dict(zip(FEATURE_ORDER, deltas, strict=True)),
    }


def ks_summary(
    reference: np.ndarray,
    candidate: np.ndarray,
) -> dict[str, Any]:
    """Run per-feature two-sample KS tests against the FACED reference."""
    if reference.ndim != 2 or candidate.ndim != 2:
        raise ValueError("KS inputs must be 2D matrices")
    if reference.shape[1] != len(FEATURE_ORDER) or candidate.shape[1] != len(FEATURE_ORDER):
        raise ValueError(
            f"KS inputs must share feature width {len(FEATURE_ORDER)}"
        )
    if reference.shape[0] == 0 or candidate.shape[0] == 0:
        raise ValueError("KS inputs require at least one epoch each")
    feature_pvalues: dict[str, float] = {}
    rejected_features = 0
    for index, name in enumerate(FEATURE_ORDER):
        result = ks_2samp(reference[:, index], candidate[:, index])
        p_value = float(result.pvalue)
        feature_pvalues[name] = p_value
        if not math.isfinite(p_value) or p_value < DRIFT_REJECT_THRESHOLD:
            rejected_features += 1
    return {
        "pvalues": feature_pvalues,
        "rejected_features_at_0_05": int(rejected_features),
        "rejected_fraction": rejected_features / len(FEATURE_ORDER),
    }


def ood_score(
    reference_means: Sequence[float],
    candidate_means: Sequence[float],
) -> float:
    """Mean absolute standardized mean-shift between reference and candidate."""
    if len(reference_means) != len(FEATURE_ORDER) or len(candidate_means) != len(FEATURE_ORDER):
        raise ValueError(
            f"mean vectors must align with FEATURE_ORDER ({len(FEATURE_ORDER)})"
        )
    diffs = [
        abs(candidate_means[i] - reference_means[i])
        for i in range(len(reference_means))
    ]
    return float(sum(diffs) / len(diffs))


@dataclass(frozen=True)
class CohortDriftSummary:
    cohort: str
    n_recordings: int
    n_epochs: int
    drift: dict[str, Any]
    ks: dict[str, Any]
    ood: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "cohort": self.cohort,
            "n_recordings": self.n_recordings,
            "n_epochs": self.n_epochs,
            "drift": self.drift,
            "ks_rejected_features_at_0_05": self.ks["rejected_features_at_0_05"],
            "ks_rejected_fraction": self.ks["rejected_fraction"],
            "ood_score": self.ood,
            "drift_mean_abs": self.drift["mean_abs_drift"],
            "drift_max_abs": self.drift["max_abs_drift"],
            "drift_max_feature": self.drift["max_drift_feature"],
        }


def summarize_drift(
    *,
    reference_means: Sequence[float],
    reference_features: np.ndarray,
    candidate_means: Sequence[float],
    candidate_features: np.ndarray,
    cohort: str,
    n_recordings: int,
) -> CohortDriftSummary:
    drift = feature_drift_score(reference_means, candidate_means)
    ks = ks_summary(reference_features, candidate_features)
    ood = ood_score(reference_means, candidate_means)
    return CohortDriftSummary(
        cohort=cohort,
        n_recordings=n_recordings,
        n_epochs=int(candidate_features.shape[0]),
        drift=drift,
        ks=ks,
        ood=ood,
    )


def write_reference_stats(
    *,
    feature_means: Sequence[float],
    overall: FeatureStatistic,
    output_path: Path,
) -> Path:
    payload = {
        "model_version": "v0.3.0",
        "feature_count": len(FEATURE_ORDER),
        "feature_order": list(FEATURE_ORDER),
        "feature_means": list(feature_means),
        "overall": overall.to_dict(),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return output_path


def load_reference_stats(path: Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("feature_count") != len(FEATURE_ORDER):
        raise ValueError(
            f"reference feature_count {payload.get('feature_count')} != "
            f"{len(FEATURE_ORDER)}"
        )
    return payload


def collect_cohort_features(
    tensors_with_weights: Iterable[tuple[str, np.ndarray]],
) -> dict[str, np.ndarray]:
    """Stack tensors per cohort label; preserves ([epochs], [features]) shape."""
    buckets: dict[str, list[np.ndarray]] = {}
    for label, tensor in tensors_with_weights:
        if tensor.ndim != 3 or tensor.shape[1:] != (14, 512):
            raise ValueError(
                f"tensor for cohort {label!r} must be shape [n,14,512], got "
                f"{tensor.shape}"
            )
        buckets.setdefault(label, []).append(tensor)
    if not buckets:
        raise ValueError("no tensors supplied for drift computation")
    return {label: np.vstack(states) for label, states in buckets.items()}


def drift_payload_from_reference(
    reference: Mapping[str, Any],
    cohorts: Iterable[str],
    cohort_means: Mapping[str, Sequence[float]],
    cohort_feature_buckets: Mapping[str, np.ndarray],
    *,
    reference_features: np.ndarray | None = None,
) -> dict[str, Any]:
    """Aggregate feature-mean stats for all cohorts in one deterministic payload.

    ``reference_features`` should be an [epochs, F] matrix used as the
    KS reference.  When omitted the function falls back to the first available
    cohort's feature matrix (operator convenience only).
    """
    reference_means: list[float] = [float(value) for value in reference["feature_means"]]
    if reference_features is None:
        reference_features = next(iter(cohort_feature_buckets.values()))
    summaries: list[dict[str, Any]] = []
    n_recordings = int(reference.get("n_recordings", 1) or 1)
    for cohort in cohorts:
        if cohort not in cohort_means:
            continue
        candidate_features = cohort_feature_buckets[cohort]
        summary = summarize_drift(
            reference_means=reference_means,
            reference_features=reference_features,
            candidate_means=cohort_means[cohort],
            candidate_features=candidate_features,
            cohort=cohort,
            n_recordings=n_recordings,
        )
        summaries.append(summary.to_dict())
    return {
        "model_version": reference.get("model_version", "v0.3.0"),
        "feature_count": len(FEATURE_ORDER),
        "feature_order": list(FEATURE_ORDER),
        "reference_overall": reference.get("overall", {}),
        "ood_reject_threshold": OOD_REJECT_THRESHOLD,
        "drift_reject_threshold": DRIFT_REJECT_THRESHOLD,
        "cohorts": sorted(summaries, key=lambda item: item["cohort"]),
    }
