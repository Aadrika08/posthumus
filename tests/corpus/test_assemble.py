"""Tests for the v0.4 corpus assembler."""

from __future__ import annotations

import json
from pathlib import Path

from pipeline.corpus.assemble import (
    MODEL_VERSION,
    load_prediction_artifacts,
    write_corpus,
)
from pipeline.corpus.validator import SCHEMA_VERSION, validate_corpus, validate_semantics


def _prediction_record(
    *,
    cohort: str,
    recording_id: str,
    distribution_weights: dict[str, float] | None = None,
    epochs: int = 30,
    t_high: float = 8.0,
    t_low: float = 4.0,
) -> dict:
    weights = distribution_weights or {"neutral": 1.0}
    distribution = {emotion: 0.0 for emotion in [
        "amusement", "inspiration", "joy", "tenderness", "anger",
        "fear", "disgust", "sadness", "neutral",
    ]}
    total = sum(weights.values())
    for key, value in weights.items():
        distribution[key] = value / total
    dominant = max(distribution, key=lambda emotion: distribution[emotion])
    return {
        "dataset_id": cohort,
        "recording_id": recording_id,
        "source_path": f"{cohort}/{recording_id}.edf",
        "source_checksum": "test-checksum",
        "source_duration_seconds": 60.0,
        "retained_duration_seconds": 58.0,
        "model_version": MODEL_VERSION,
        "prediction": {
            "dominant_emotion": dominant,
            "distribution": distribution,
            "mean_confidence": 0.4,
            "highest_confidence_moment": {
                "emotion": dominant, "confidence": 0.7, "t_seconds": t_high,
            },
            "lowest_confidence_moment": {
                "emotion": dominant, "confidence": 0.2, "t_seconds": t_low,
            },
            "epoch_coverage": {"n_epochs": epochs, "n_rejected": 1},
        },
    }


def _write_artifact(path: Path, records: list[dict]) -> None:
    payload = {"model_version": MODEL_VERSION, "records": records}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


def test_write_corpus_assembles_one_subject_per_recording(tmp_path):
    artifact = tmp_path / "listeners-predictions.json"
    _write_artifact(
        artifact,
        [
            _prediction_record(
                cohort="listeners",
                recording_id="ds002722/sub-01/eeg/sub-01_task-run1_eeg",
                distribution_weights={"neutral": 1.0},
            ),
        ],
    )
    repo_root = Path(__file__).resolve().parents[2]
    output_path = tmp_path / "corpus.json"
    report = write_corpus(
        prediction_artifacts=[artifact],
        project_root=repo_root,
        output_path=output_path,
    )
    assert report.schema_valid is True
    assert report.subject_count == 1
    assert report.cohort_counts == {"listeners": 1}
    document = json.loads(output_path.read_text(encoding="utf-8"))
    assert document["schema_version"] == SCHEMA_VERSION
    assert validate_semantics(document) == []
    assert validate_corpus(document) is None
    subject = document["subjects"][0]
    assert subject["subject_id"] == "sub-01"
    assert subject["cohort"] == "listeners"
    assert subject["duration_seconds"] > 0
    assert subject["prediction"]["epoch_coverage"]["n_epochs"] == 30


def test_write_corpus_aggregates_two_recordings_per_counters_subject(tmp_path):
    artifact_a = tmp_path / "counters-predictions.json"
    artifact_b = tmp_path / "imaginers-predictions.json"
    _write_artifact(
        artifact_a,
        [
            _prediction_record(
                cohort="counters",
                recording_id="Subject00_1",
                distribution_weights={"neutral": 6.0, "joy": 4.0},
                epochs=10,
            ),
            _prediction_record(
                cohort="counters",
                recording_id="Subject00_2",
                distribution_weights={"joy": 9.0, "neutral": 1.0},
                epochs=20,
            ),
        ],
    )
    _write_artifact(
        artifact_b,
        [
            _prediction_record(
                cohort="imaginers",
                recording_id="S001R01",
                distribution_weights={"anger": 1.0},
                epochs=40,
            ),
            _prediction_record(
                cohort="imaginers",
                recording_id="S001R02",
                distribution_weights={"anger": 2.0, "fear": 1.0},
                epochs=40,
            ),
        ],
    )
    repo_root = Path(__file__).resolve().parents[2]
    output_path = tmp_path / "corpus.json"
    report = write_corpus(
        prediction_artifacts=[artifact_a, artifact_b],
        project_root=repo_root,
        output_path=output_path,
    )
    assert report.subject_count == 2
    assert report.cohort_counts == {"counters": 1, "imaginers": 1}
    assert report.prediction_record_count == 4
    document = json.loads(output_path.read_text(encoding="utf-8"))
    by_subject = {s["subject_id"]: s for s in document["subjects"]}
    assert by_subject["Subject00"]["cohort"] == "counters"
    assert by_subject["Subject00"]["duration_seconds"] > 0
    assert by_subject["Subject00"]["prediction"]["epoch_coverage"]["n_epochs"] == 30
    assert by_subject["S001"]["cohort"] == "imaginers"
    assert by_subject["S001"]["prediction"]["epoch_coverage"]["n_epochs"] == 80


def test_load_prediction_artifacts_finds_cohort_files(tmp_path):
    artifact_root = tmp_path / "v0.4.0"
    artifact_root.mkdir()
    (artifact_root / "counters-predictions.json").write_text("{}")
    (artifact_root / "listeners-predictions.json").write_text("{}")
    (artifact_root / "ignore.txt").write_text("ignore-me")

    found = load_prediction_artifacts(artifact_root)

    assert {path.name for path in found} == {
        "counters-predictions.json",
        "listeners-predictions.json",
    }
