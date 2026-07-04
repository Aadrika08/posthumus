"""Prediction-record builders for frozen v0.3 model inference."""

from collections.abc import Mapping
from typing import Any

import numpy as np

from pipeline.model.config import FEATURE_ORDER, MODEL_EMOTION_ORDER
from pipeline.model.features import differential_entropy_features
from pipeline.preprocessing.stages import PreprocessingResult


def _as_probability_matrix(probabilities: np.ndarray) -> np.ndarray:
    matrix = np.asarray(probabilities, dtype=np.float64)
    if matrix.ndim != 2:
        raise ValueError(f"probabilities must be a 2D matrix, got {matrix.shape}")
    if matrix.shape[0] == 0:
        raise ValueError("prediction record requires at least one retained epoch")
    if not np.isfinite(matrix).all():
        raise ValueError("probabilities contain non-finite values")
    if (matrix < 0.0).any() or (matrix > 1.0).any():
        raise ValueError("probabilities must be bounded between 0 and 1")
    row_sums = matrix.sum(axis=1)
    if not np.allclose(row_sums, 1.0, atol=1e-6):
        raise ValueError("each probability row must sum to 1")
    return matrix


def _validate_classes(classes: tuple[str, ...], probability_count: int) -> None:
    if len(classes) != probability_count:
        raise ValueError(
            f"class count {len(classes)} does not match probability columns "
            f"{probability_count}",
        )
    if len(set(classes)) != len(classes):
        raise ValueError("model classes must be unique")
    unknown = sorted(set(classes) - set(MODEL_EMOTION_ORDER))
    if unknown:
        raise ValueError(f"unknown model class in probability matrix: {unknown[0]}")


def _validate_epoch_starts(
    epoch_starts_seconds: np.ndarray,
    epoch_count: int,
) -> np.ndarray:
    starts = np.asarray(epoch_starts_seconds, dtype=np.float64)
    if starts.ndim != 1:
        raise ValueError("epoch_starts_seconds must be a 1D array")
    if len(starts) != epoch_count:
        raise ValueError(
            f"epoch starts count {len(starts)} does not match probabilities "
            f"{epoch_count}",
        )
    if not np.isfinite(starts).all() or (starts < 0.0).any():
        raise ValueError("epoch starts must be finite non-negative seconds")
    return starts


def _moment(probabilities: np.ndarray, classes: tuple[str, ...], starts: np.ndarray, index: int) -> dict[str, object]:
    row = probabilities[index]
    class_index = int(np.argmax(row))
    return {
        "emotion": classes[class_index],
        "confidence": float(row[class_index]),
        "t_seconds": float(starts[index]),
    }


def build_prediction_record(
    *,
    probabilities: np.ndarray,
    classes: tuple[str, ...],
    epoch_starts_seconds: np.ndarray,
    candidate_epochs: int,
    rejected_epochs: int,
) -> dict[str, object]:
    """Build a schema-compatible subject prediction block from epoch probabilities."""
    matrix = _as_probability_matrix(probabilities)
    _validate_classes(classes, matrix.shape[1])
    starts = _validate_epoch_starts(epoch_starts_seconds, matrix.shape[0])

    mean_by_class = dict.fromkeys(MODEL_EMOTION_ORDER, 0.0)
    for class_name, mean_probability in zip(classes, matrix.mean(axis=0), strict=True):
        mean_by_class[class_name] = float(mean_probability)
    distribution_total = sum(mean_by_class.values())
    if distribution_total <= 0.0:
        raise ValueError("prediction distribution is empty")
    distribution = {
        emotion: float(mean_by_class[emotion] / distribution_total)
        for emotion in MODEL_EMOTION_ORDER
    }
    confidences = matrix.max(axis=1)
    highest_index = int(np.argmax(confidences))
    lowest_index = int(np.argmin(confidences))
    dominant = max(MODEL_EMOTION_ORDER, key=lambda emotion: distribution[emotion])
    return {
        "dominant_emotion": dominant,
        "distribution": distribution,
        "mean_confidence": float(confidences.mean()),
        "highest_confidence_moment": _moment(matrix, classes, starts, highest_index),
        "lowest_confidence_moment": _moment(matrix, classes, starts, lowest_index),
        "epoch_coverage": {
            "n_epochs": int(candidate_epochs - rejected_epochs),
            "n_rejected": int(rejected_epochs),
        },
    }


def _bundle_classes(bundle: Mapping[str, Any]) -> tuple[str, ...]:
    if "class_order" in bundle:
        return tuple(str(item) for item in bundle["class_order"])
    estimator = bundle.get("estimator")
    if estimator is None or not hasattr(estimator, "classes_"):
        raise ValueError("bundle must provide class_order or estimator.classes_")
    return tuple(str(item) for item in estimator.classes_)


def predict_preprocessed_record(
    result: PreprocessingResult,
    bundle: Mapping[str, Any],
) -> dict[str, object]:
    """Run frozen model inference and return a schema-compatible prediction block."""
    if tuple(bundle.get("feature_order", ())) != FEATURE_ORDER:
        raise ValueError("bundle feature order does not match v0.3 feature order")
    estimator = bundle.get("estimator")
    if estimator is None or not hasattr(estimator, "predict_proba"):
        raise ValueError("bundle estimator must provide predict_proba")
    features, feature_order = differential_entropy_features(result.tensor, result.sfreq)
    if feature_order != FEATURE_ORDER:
        raise ValueError("computed feature order does not match v0.3 feature order")
    probabilities = estimator.predict_proba(features)
    return build_prediction_record(
        probabilities=probabilities,
        classes=_bundle_classes(bundle),
        epoch_starts_seconds=result.epoch_starts_seconds,
        candidate_epochs=result.candidate_epochs,
        rejected_epochs=result.rejected_epochs,
    )
