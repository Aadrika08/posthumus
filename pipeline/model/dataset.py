"""Build model-ready rows from v0.2 preprocessing outputs."""

from dataclasses import dataclass

import numpy as np

from pipeline.model.faced_labels import (
    StimulusInterval,
    assign_epoch_labels,
    sanitized_label_audit,
)
from pipeline.model.features import differential_entropy_features
from pipeline.preprocessing.stages import PreprocessingResult


@dataclass(frozen=True)
class LabeledFeatureRows:
    features: np.ndarray
    labels: tuple[str, ...]
    groups: tuple[str, ...]
    audit: dict


def build_labeled_feature_rows(
    subject_id: str,
    result: PreprocessingResult,
    intervals: tuple[StimulusInterval, ...],
) -> LabeledFeatureRows:
    if len(result.epoch_starts_seconds) != result.tensor.shape[0]:
        raise ValueError("epoch start count does not match tensor rows")
    labels_with_missing = assign_epoch_labels(
        result.epoch_starts_seconds,
        epoch_seconds=4.0,
        intervals=intervals,
    )
    keep = np.array([label is not None for label in labels_with_missing], dtype=bool)
    labels = tuple(label for label in labels_with_missing if label is not None)
    if not labels:
        raise ValueError(f"{subject_id} has no labeled retained epochs")
    features, _ = differential_entropy_features(result.tensor[keep], result.sfreq)
    return LabeledFeatureRows(
        features=features,
        labels=labels,
        groups=tuple(subject_id for _ in labels),
        audit=sanitized_label_audit(
            subject_id=subject_id,
            candidate_epochs=result.retained_epochs,
            labeled_epochs=labels,
            unlabeled_epochs=int((~keep).sum()),
        ),
    )
