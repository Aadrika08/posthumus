import pickle
from pathlib import Path

import numpy as np
import pytest

from pipeline.inference.run import (
    PredictionArtifact,
    load_verified_bundle,
    predict_recording,
    write_prediction_artifact,
)
from pipeline.model.bundle import bundle_sha256
from pipeline.model.config import FEATURE_ORDER
from pipeline.preprocessing.artifacts import no_ocular_artifact_outcome
from pipeline.preprocessing.qa import RecordingQA
from pipeline.preprocessing.stages import PreprocessingResult


class FixedEstimator:
    classes_ = np.asarray(["amusement", "neutral", "sadness"])

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        return np.asarray(
            [
                [0.85, 0.10, 0.05],
                [0.10, 0.55, 0.35],
                [0.20, 0.20, 0.60],
            ],
        )[: features.shape[0]]


def _bundle() -> dict:
    return {
        "model_version": "v0.3.0",
        "estimator": FixedEstimator(),
        "feature_order": FEATURE_ORDER,
        "class_order": ("amusement", "neutral", "sadness"),
    }


def _preprocessing_result() -> PreprocessingResult:
    return PreprocessingResult(
        tensor=np.ones((3, 14, 512), dtype=np.float32),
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


def _qa() -> RecordingQA:
    return RecordingQA(
        dataset_id="listeners",
        recording_id="ds002722/sub-01/eeg/sub-01_task-run1_eeg",
        adapter_version="listeners-v1",
        source_path="listeners/ds002722/sub-01/eeg/sub-01_task-run1_eeg.edf",
        source_checksum="abc123",
        original_channels=("Fp1",),
        normalized_channels=("Fp1",),
        aliases={},
        dropped_channels=(),
        original_sfreq=500.0,
        final_sfreq=128.0,
        original_reference="FCz-acquisition-reference",
        final_reference="common-average",
        original_unit="µV",
        final_unit="uV",
        l_freq=0.5,
        h_freq=45.0,
        artifact=no_ocular_artifact_outcome("listeners"),
        bad_channels=(),
        candidate_epochs=5,
        retained_epochs=3,
        rejected_epochs=2,
        reject_peak_to_peak_uv=1000.0,
        rejection_reasons={"peak_to_peak_amplitude": 2},
        rejection_fraction=0.4,
        source_duration_seconds=10.0,
        retained_duration_seconds=8.0,
        coverage_fraction=0.8,
        tensor_shape=(3, 14, 512),
        tensor_dtype="float32",
        warnings=(),
        failures=(),
    )


def test_load_verified_bundle_rejects_manifest_hash_mismatch(tmp_path):
    bundle_path = tmp_path / "model.pkl"
    bundle_path.write_bytes(pickle.dumps(_bundle()))
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        '{"model_version":"v0.3.0","sha256":"wrong"}\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="bundle hash"):
        load_verified_bundle(bundle_path, manifest_path)


def test_load_verified_bundle_returns_pickle_when_manifest_matches(tmp_path):
    bundle_path = tmp_path / "model.pkl"
    bundle_path.write_bytes(pickle.dumps(_bundle()))
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        (
            '{"model_version":"v0.3.0",'
            f'"sha256":"{bundle_sha256(bundle_path)}"}}\n'
        ),
        encoding="utf-8",
    )

    loaded = load_verified_bundle(bundle_path, manifest_path)

    assert loaded["model_version"] == "v0.3.0"


def test_predict_recording_wraps_preprocessing_and_prediction():
    def processor(path: Path, raw_root: Path) -> tuple[PreprocessingResult, RecordingQA]:
        assert path == Path("sample.edf")
        assert raw_root == Path("raw")
        return _preprocessing_result(), _qa()

    artifact = predict_recording(
        path=Path("sample.edf"),
        raw_root=Path("raw"),
        bundle=_bundle(),
        processor=processor,
    )

    assert artifact.dataset_id == "listeners"
    assert artifact.recording_id == "ds002722/sub-01/eeg/sub-01_task-run1_eeg"
    assert artifact.model_version == "v0.3.0"
    assert artifact.prediction["dominant_emotion"] == "amusement"


def test_write_prediction_artifact_is_deterministic(tmp_path):
    artifact = PredictionArtifact(
        dataset_id="listeners",
        recording_id="sub-01",
        source_path="listeners/sub-01.edf",
        source_checksum="abc123",
        source_duration_seconds=10.0,
        retained_duration_seconds=8.0,
        model_version="v0.3.0",
        prediction={
            "dominant_emotion": "amusement",
            "distribution": {
                "amusement": 1.0,
                "inspiration": 0.0,
                "joy": 0.0,
                "tenderness": 0.0,
                "anger": 0.0,
                "fear": 0.0,
                "disgust": 0.0,
                "sadness": 0.0,
                "neutral": 0.0,
            },
            "mean_confidence": 1.0,
            "highest_confidence_moment": {
                "emotion": "amusement",
                "confidence": 1.0,
                "t_seconds": 0.0,
            },
            "lowest_confidence_moment": {
                "emotion": "amusement",
                "confidence": 1.0,
                "t_seconds": 0.0,
            },
            "epoch_coverage": {"n_epochs": 1, "n_rejected": 0},
        },
    )

    output_path = write_prediction_artifact(
        [artifact],
        tmp_path / "listeners-predictions.json",
    )

    assert output_path.read_text(encoding="utf-8").startswith(
        '{\n  "model_version": "v0.3.0",\n  "records": [',
    )
