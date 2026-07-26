import numpy as np
import pytest
from jsonschema import ValidationError

from pipeline.corpus.validator import SCHEMA_VERSION, validate_corpus, validate_semantics
from pipeline.inference.predictions import (
    build_prediction_record,
    predict_preprocessed_record,
)
from pipeline.model.config import FEATURE_ORDER, MODEL_EMOTION_ORDER
from pipeline.preprocessing.stages import PreprocessingResult


class DeterministicEstimator:
    classes_ = np.asarray(["amusement", "neutral", "sadness"])

    def __init__(self, probabilities: np.ndarray):
        self.probabilities = probabilities

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        assert features.shape[1] == len(FEATURE_ORDER)
        return self.probabilities[: features.shape[0]]


def _preprocessing_result(tensor: np.ndarray) -> PreprocessingResult:
    return PreprocessingResult(
        tensor=tensor,
        epoch_starts_seconds=np.asarray([0.0, 2.0, 4.0]),
        channel_order=tuple(name.split(":", maxsplit=1)[0] for name in FEATURE_ORDER[::5]),
        sfreq=128.0,
        unit="uV",
        reference="common-average",
        l_freq=0.5,
        h_freq=45.0,
        candidate_epochs=5,
        retained_epochs=3,
        rejected_epochs=2,
        rejection_fraction=0.4,
        source_duration_seconds=10.0,
        retained_coverage_seconds=8.0,
    )


def test_build_prediction_record_is_schema_and_semantic_valid():
    probabilities = np.asarray(
        [
            [0.85, 0.10, 0.05],
            [0.10, 0.55, 0.35],
            [0.20, 0.20, 0.60],
        ]
    )

    record = build_prediction_record(
        probabilities=probabilities,
        classes=("amusement", "neutral", "sadness"),
        epoch_starts_seconds=np.asarray([0.0, 2.0, 4.0]),
        candidate_epochs=5,
        rejected_epochs=2,
    )

    assert record["dominant_emotion"] == "amusement"
    assert record["mean_confidence"] == pytest.approx((0.85 + 0.55 + 0.60) / 3)
    assert record["highest_confidence_moment"] == {
        "emotion": "amusement",
        "confidence": pytest.approx(0.85),
        "t_seconds": 0.0,
    }
    assert record["lowest_confidence_moment"] == {
        "emotion": "neutral",
        "confidence": pytest.approx(0.55),
        "t_seconds": 2.0,
    }
    assert record["epoch_coverage"] == {"n_epochs": 3, "n_rejected": 2}
    assert set(record["distribution"]) == set(MODEL_EMOTION_ORDER)
    assert sum(record["distribution"].values()) == pytest.approx(1.0)
    for moment in (
        record["highest_confidence_moment"],
        record["lowest_confidence_moment"],
    ):
        moment["recording_id"] = "listeners-001_recording-01"

    subject = {
        "corpus_id": "listeners/listeners-001",
        "subject_id": "listeners-001",
        "cohort": "listeners",
        "dataset": "OpenNeuro ds002722",
        "year": 2020,
        "task": "music listening",
        "duration_seconds": 10.0,
        "n_channels": 14,
        "sampling_rate": 128.0,
        "provenance": {},
        "prediction": record,
    }
    doc = {"schema_version": SCHEMA_VERSION, "subjects": [subject], "edges": []}
    validate_corpus(doc)
    assert validate_semantics(doc) == []


def test_build_prediction_record_rejects_missing_emotion_class():
    probabilities = np.asarray([[0.5, 0.5]])

    with pytest.raises(ValueError, match="unknown model class"):
        build_prediction_record(
            probabilities=probabilities,
            classes=("amusement", "not-an-emotion"),
            epoch_starts_seconds=np.asarray([0.0]),
            candidate_epochs=1,
            rejected_epochs=0,
        )


def test_build_prediction_record_rejects_empty_epoch_set():
    with pytest.raises(ValueError, match="at least one retained epoch"):
        build_prediction_record(
            probabilities=np.empty((0, len(MODEL_EMOTION_ORDER))),
            classes=MODEL_EMOTION_ORDER,
            epoch_starts_seconds=np.asarray([]),
            candidate_epochs=0,
            rejected_epochs=0,
        )


def test_predict_preprocessed_record_uses_frozen_feature_order():
    probabilities = np.asarray(
        [
            [0.85, 0.10, 0.05],
            [0.10, 0.55, 0.35],
            [0.20, 0.20, 0.60],
        ]
    )
    bundle = {
        "model_version": "v0.3.0",
        "estimator": DeterministicEstimator(probabilities),
        "feature_order": FEATURE_ORDER,
        "class_order": ("amusement", "neutral", "sadness"),
    }
    tensor = np.ones((3, 14, 512), dtype=np.float32)

    record = predict_preprocessed_record(_preprocessing_result(tensor), bundle)

    assert record["dominant_emotion"] == "amusement"


def test_predict_preprocessed_record_rejects_bundle_feature_mismatch():
    bundle = {
        "model_version": "v0.3.0",
        "estimator": DeterministicEstimator(np.asarray([[1.0, 0.0, 0.0]])),
        "feature_order": ("wrong:feature",),
        "class_order": ("amusement", "neutral", "sadness"),
    }
    tensor = np.ones((1, 14, 512), dtype=np.float32)

    with pytest.raises(ValueError, match="feature order"):
        predict_preprocessed_record(_preprocessing_result(tensor), bundle)


def test_prediction_record_is_rejected_by_schema_if_required_field_is_removed():
    record = build_prediction_record(
        probabilities=np.asarray([[1.0, 0.0, 0.0]]),
        classes=("amusement", "neutral", "sadness"),
        epoch_starts_seconds=np.asarray([0.0]),
        candidate_epochs=1,
        rejected_epochs=0,
    )
    del record["mean_confidence"]

    subject = {
        "corpus_id": "listeners/listeners-001",
        "subject_id": "listeners-001",
        "cohort": "listeners",
        "dataset": "OpenNeuro ds002722",
        "year": 2020,
        "task": "music listening",
        "duration_seconds": 10.0,
        "n_channels": 14,
        "sampling_rate": 128.0,
        "provenance": {},
        "prediction": record,
    }
    doc = {"schema_version": SCHEMA_VERSION, "subjects": [subject], "edges": []}

    with pytest.raises(ValidationError):
        validate_corpus(doc)
