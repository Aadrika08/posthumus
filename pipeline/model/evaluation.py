"""Leakage-safe v0.3 model evaluation helpers."""

from collections.abc import Iterable, Iterator

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from pipeline.model.config import ModelConfig


def leave_one_subject_out_splits(groups: Iterable[str]) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Yield train/test indices with one subject held out per fold."""
    group_array = np.asarray(tuple(groups), dtype=str)
    features = np.zeros((len(group_array), 1), dtype=float)
    yield from LeaveOneGroupOut().split(features, groups=group_array)


def expected_calibration_error(
    y_true: Iterable[int | bool],
    y_prob: Iterable[float],
    *,
    n_bins: int,
) -> float:
    """Compute binary expected calibration error."""
    truth = np.asarray(tuple(y_true), dtype=int)
    probability = np.asarray(tuple(y_prob), dtype=float)
    if truth.shape != probability.shape:
        raise ValueError("y_true and y_prob must have matching shapes")
    if truth.ndim != 1:
        raise ValueError("y_true and y_prob must be one-dimensional")
    if len(truth) == 0:
        raise ValueError("expected calibration error requires at least one sample")
    if n_bins <= 0:
        raise ValueError("n_bins must be positive")
    if not np.all(np.isin(truth, (0, 1))):
        raise ValueError("y_true must contain only binary labels")
    if not np.all(np.isfinite(probability)):
        raise ValueError("y_prob must be finite")
    if np.any((probability < 0.0) | (probability > 1.0)):
        raise ValueError("y_prob must be within [0, 1]")

    ece = 0.0
    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    for index, (lower, upper) in enumerate(zip(bin_edges[:-1], bin_edges[1:], strict=True)):
        if index == 0:
            in_bin = (probability >= lower) & (probability <= upper)
        else:
            in_bin = (probability > lower) & (probability <= upper)
        if not np.any(in_bin):
            continue
        bin_weight = float(np.mean(in_bin))
        bin_accuracy = float(np.mean(truth[in_bin]))
        bin_confidence = float(np.mean(probability[in_bin]))
        ece += bin_weight * abs(bin_accuracy - bin_confidence)
    return float(ece)


def run_loso_logistic_regression(
    features: np.ndarray,
    labels: Iterable[str],
    groups: Iterable[str],
    *,
    c_grid: Iterable[float] = ModelConfig().logistic_c_grid,
) -> dict:
    """Fit/evaluate a balanced logistic regression with subject-level LOSO folds."""
    feature_array, label_array, group_array, c_values = _validate_inputs(
        features,
        labels,
        groups,
        c_grid,
    )
    classes = sorted(np.unique(label_array).tolist())

    predictions = np.empty(len(label_array), dtype=object)
    probabilities: list[dict[str, float] | None] = [None for _ in label_array]
    chosen_c_by_subject: dict[str, float] = {}

    for train_index, test_index in leave_one_subject_out_splits(group_array):
        held_out_subject = str(group_array[test_index][0])
        train_labels = label_array[train_index]
        if len(np.unique(train_labels)) < 2:
            raise ValueError("each LOSO training fold must contain at least two classes")

        chosen_c = _select_c(
            feature_array[train_index],
            train_labels,
            group_array[train_index],
            c_values,
        )
        chosen_c_by_subject[held_out_subject] = chosen_c
        model = _fit_model(feature_array[train_index], train_labels, c_value=chosen_c)

        fold_predictions = model.predict(feature_array[test_index])
        fold_probabilities = model.predict_proba(feature_array[test_index])
        model_classes = tuple(str(label) for label in model.named_steps["logisticregression"].classes_)

        for row, prediction, probability_row in zip(
            test_index,
            fold_predictions,
            fold_probabilities,
            strict=True,
        ):
            predictions[row] = str(prediction)
            probability_by_class = dict.fromkeys(classes, 0.0)
            for class_label, probability in zip(model_classes, probability_row, strict=True):
                probability_by_class[class_label] = float(probability)
            probabilities[row] = probability_by_class

    finalized_probabilities = _finalize_probabilities(probabilities)
    class_ece = {
        class_label: expected_calibration_error(
            label_array == class_label,
            (row[class_label] for row in finalized_probabilities),
            n_bins=ModelConfig().reliability_bins,
        )
        for class_label in classes
    }
    return {
        "folds": len(chosen_c_by_subject),
        "classes": classes,
        "chosen_c_by_subject": chosen_c_by_subject,
        "overall_accuracy": float(accuracy_score(label_array, predictions)),
        "balanced_accuracy": float(balanced_accuracy_score(label_array, predictions)),
        "classification_report": classification_report(
            label_array,
            predictions,
            labels=classes,
            output_dict=True,
            zero_division=0,
        ),
        "confusion_matrix": confusion_matrix(label_array, predictions, labels=classes).tolist(),
        "expected_calibration_error": float(np.mean(tuple(class_ece.values()))),
        "expected_calibration_error_by_class": class_ece,
        "predictions": predictions.tolist(),
        "probabilities": finalized_probabilities,
    }


def _validate_inputs(
    features: np.ndarray,
    labels: Iterable[str],
    groups: Iterable[str],
    c_grid: Iterable[float],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple[float, ...]]:
    feature_array = np.asarray(features, dtype=float)
    label_array = np.asarray(tuple(labels), dtype=str)
    group_array = np.asarray(tuple(groups), dtype=str)
    c_values = tuple(float(value) for value in c_grid)

    if feature_array.ndim != 2:
        raise ValueError("features must be a two-dimensional matrix")
    if label_array.ndim != 1 or group_array.ndim != 1:
        raise ValueError("labels and groups must be one-dimensional")
    if not (
        feature_array.shape[0] == len(label_array)
        and feature_array.shape[0] == len(group_array)
    ):
        raise ValueError("features, labels, and groups must have matching lengths")
    if feature_array.shape[0] == 0:
        raise ValueError("evaluation requires at least one sample")
    if not np.all(np.isfinite(feature_array)):
        raise ValueError("features must be finite")
    if len(np.unique(label_array)) < 2:
        raise ValueError("evaluation requires at least two classes")
    if len(np.unique(group_array)) < 2:
        raise ValueError("evaluation requires at least two subject groups")
    if not c_values:
        raise ValueError("c_grid must not be empty")
    if not all(np.isfinite(value) and value > 0.0 for value in c_values):
        raise ValueError("c_grid values must be positive and finite")
    return feature_array, label_array, group_array, c_values


def _select_c(
    features: np.ndarray,
    labels: np.ndarray,
    groups: np.ndarray,
    c_values: tuple[float, ...],
) -> float:
    if len(c_values) == 1:
        return c_values[0]
    if len(np.unique(groups)) < 3:
        return c_values[0]

    scores_by_c: list[tuple[float, float]] = []
    for c_value in c_values:
        fold_scores: list[float] = []
        for train_index, valid_index in leave_one_subject_out_splits(groups):
            train_labels = labels[train_index]
            if len(np.unique(train_labels)) < 2:
                continue
            model = _fit_model(features[train_index], train_labels, c_value=c_value)
            predictions = model.predict(features[valid_index])
            fold_scores.append(float(accuracy_score(labels[valid_index], predictions)))
        if fold_scores:
            scores_by_c.append((float(np.mean(fold_scores)), c_value))

    if not scores_by_c:
        return c_values[0]
    return max(scores_by_c, key=lambda item: (item[0], -item[1]))[1]


def _fit_model(features: np.ndarray, labels: np.ndarray, *, c_value: float):
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(
            C=c_value,
            class_weight="balanced",
            max_iter=1000,
            random_state=ModelConfig().random_seed,
            solver="lbfgs",
        ),
    )
    return model.fit(features, labels)


def _finalize_probabilities(
    probabilities: list[dict[str, float] | None],
) -> list[dict[str, float]]:
    if any(row is None for row in probabilities):
        raise RuntimeError("not all LOSO folds produced probabilities")
    return [row for row in probabilities if row is not None]
