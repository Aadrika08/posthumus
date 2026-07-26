"""Tests for v0.4 subject-id and metadata extraction helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

from pipeline.metadata.extract import (
    DATASET_NICKS,
    PROJECTION_DATASETS,
    TASK_DESCRIPTIONS,
    aggregate_subject,
    citation_for,
    cohort_metadata,
    load_cohort_metadata,
    subject_dict,
    subject_id_for_recording,
)


@pytest.mark.parametrize(
    "cohort, recording_id, expected",
    [
        ("counters", "Subject00_1", "Subject00"),
        ("counters", "Subject36_2", "Subject36"),
        ("imaginers", "S001R01", "S001"),
        ("imaginers", "S109R14", "S109"),
        ("listeners", "ds002722/sub-01/eeg/sub-01_task-run1_eeg", "sub-01"),
        (
            "listeners",
            "ds002723/sub-08/eeg/sub-08_task-cognitive_2022_eeg",
            "sub-08",
        ),
        ("lonely", "ds007827/sub-01/eeg/sub-01_task-roving_eeg", "sub-01"),
        ("lonely", "ds007827/sub-99/eeg/sub-99_task-passive_eeg", "sub-99"),
    ],
)
def test_subject_id_for_recording_maps_stably(cohort, recording_id, expected):
    assert subject_id_for_recording(cohort, recording_id) == expected


def test_subject_id_for_recording_rejects_unknown_cohort():
    with pytest.raises(ValueError, match="unknown projection cohort"):
        subject_id_for_recording("sleepers", "anything")


def test_subject_id_for_recording_rejects_empty_input():
    with pytest.raises(ValueError, match="empty recording_id"):
        subject_id_for_recording("counters", "")


def test_subject_id_for_recording_rejects_malformed_inputs():
    with pytest.raises(ValueError, match="cannot derive"):
        subject_id_for_recording("listeners", "no-subject-here")


def test_load_cohort_metadata_loads_all_four_projection_cohorts():
    metas = load_cohort_metadata(project_root=Path(__file__).resolve().parents[2])
    assert set(metas) == set(PROJECTION_DATASETS)
    for cohort in PROJECTION_DATASETS:
        meta = metas[cohort]
        assert meta.cohort == cohort
        assert meta.dataset
        assert meta.task == TASK_DESCRIPTIONS[cohort]
        assert meta.year is None
        assert meta.institution is None
        assert meta.city is None
        assert meta.country is None
        assert meta.n_channels == 14
        assert meta.sampling_rate == 128.0
        assert meta.provenance["task"].startswith(meta.task[:20])


def test_cohort_metadata_uses_registry_source_name(tmp_path):
    repo_root = Path(__file__).resolve().parents[2]
    meta = cohort_metadata(
        dataset_id="listeners",
        registry_path=repo_root / "pipeline/data/datasets.toml",
        inventory_path=repo_root / "pipeline/data/inventory_report.toml",
        compatibility_path=repo_root / "pipeline/data/channel_compatibility.toml",
        ledger_path=repo_root / "pipeline/data/rights_ledger.toml",
    )
    assert meta.cohort == "listeners"
    assert "BCMI-MIdAS" in meta.dataset
    assert "music listening" in meta.task.lower()


def _prediction(
    *,
    emotion: str = "neutral",
    weights: dict[str, float] | None = None,
    epochs: int = 30,
    t_high: float = 12.0,
    t_low: float = 4.0,
) -> dict:
    weights = weights or {"neutral": 1.0}
    distribution = {emotion: 0.0 for emotion in [
        "amusement", "inspiration", "joy", "tenderness", "anger",
        "fear", "disgust", "sadness", "neutral",
    ]}
    total = sum(weights.values())
    for key, value in weights.items():
        distribution[key] = value / total
    return {
        "dominant_emotion": emotion,
        "distribution": distribution,
        "mean_confidence": 0.4,
        "highest_confidence_moment": {
            "emotion": emotion,
            "confidence": 0.8,
            "t_seconds": t_high,
        },
        "lowest_confidence_moment": {
            "emotion": emotion,
            "confidence": 0.2,
            "t_seconds": t_low,
        },
        "epoch_coverage": {"n_epochs": epochs, "n_rejected": 1},
    }


def test_aggregate_subject_combines_distributions_by_epoch_weight():
    pred_a = _prediction(weights={"neutral": 6.0, "joy": 4.0}, epochs=10, t_high=8.0, t_low=2.0)
    pred_b = _prediction(weights={"joy": 4.0, "neutral": 1.0}, epochs=20, t_high=20.0, t_low=4.0)
    profile = aggregate_subject(
        subject_id="Subject00",
        cohort="counters",
        predictions=[pred_a, pred_b],
        source_recordings=["Subject00_1", "Subject00_2"],
        source_durations_seconds=[60.0, 60.0],
    )
    assert profile.recording_count == 2
    assert profile.epoch_coverage_total == 30
    assert profile.epoch_coverage_rejected == 2
    pred_a_neutral = 6.0 / 10.0
    pred_a_joy = 4.0 / 10.0
    pred_b_neutral = 1.0 / 5.0
    pred_b_joy = 4.0 / 5.0
    weight_total = 10 + 20
    expected_neutral = (
        pred_a_neutral * (10 / weight_total)
        + pred_b_neutral * (20 / weight_total)
    )
    expected_joy = (
        pred_a_joy * (10 / weight_total) + pred_b_joy * (20 / weight_total)
    )
    assert profile.distribution["neutral"] == pytest.approx(expected_neutral, abs=1e-6)
    assert profile.distribution["joy"] == pytest.approx(expected_joy, abs=1e-6)
    assert abs(sum(profile.distribution.values()) - 1.0) < 1e-6
    assert profile.dominant_emotion() == "joy"
    assert profile.source_recordings == ("Subject00_1", "Subject00_2")
    assert profile.duration_seconds == 120.0
    assert profile.highest_confidence_moment["recording_id"] == "Subject00_1"


def test_aggregate_subject_skips_recordings_with_no_retained_epochs():
    pred_empty = _prediction(epochs=0)
    pred_good = _prediction(weights={"anger": 5.0})
    profile = aggregate_subject(
        subject_id="S001",
        cohort="imaginers",
        predictions=[pred_empty, pred_good],
        source_recordings=["S001R10", "S001R11"],
        source_durations_seconds=[60.0, 60.0],
    )
    assert profile.recording_count == 1
    assert profile.source_recordings == ("S001R11",)


def test_aggregate_subject_raises_when_no_usable_recording():
    with pytest.raises(ValueError, match="no usable recording predictions"):
        aggregate_subject(
            subject_id="x",
            cohort="listeners",
            predictions=[_prediction(epochs=0)],
            source_recordings=["run-1"],
            source_durations_seconds=[60.0],
        )


def test_subject_dict_renders_schema_valid_subject():
    from pipeline.metadata.extract import CohortMetadata, SubjectProfile

    meta = CohortMetadata(
        cohort="listeners",
        dataset="OpenNeuro ds002722",
        year=None,
        task="music listening",
        n_channels=14,
        sampling_rate=128.0,
        institution=None,
        city=None,
        country=None,
        provenance={"task": "music listening"},
    )
    profile = SubjectProfile(
        subject_id="sub-01",
        cohort="listeners",
        duration_seconds=600.0,
        recording_count=1,
        distribution={
            "amusement": 0.1, "inspiration": 0.1, "joy": 0.1,
            "tenderness": 0.1, "anger": 0.1, "fear": 0.1,
            "disgust": 0.1, "sadness": 0.1, "neutral": 0.2,
        },
        mean_confidence=0.42,
        epoch_coverage_total=150,
        epoch_coverage_rejected=8,
        highest_confidence_moment={
            "emotion": "neutral",
            "confidence": 0.8,
            "t_seconds": 12.0,
            "recording_id": "ds002722/sub-01/eeg/sub-01_task-run1_eeg",
        },
        lowest_confidence_moment={
            "emotion": "fear",
            "confidence": 0.11,
            "t_seconds": 300.0,
            "recording_id": "ds002722/sub-01/eeg/sub-01_task-run1_eeg",
        },
        source_recordings=("ds002722/sub-01/eeg/sub-01_task-run1_eeg",),
    )
    subject = subject_dict(
        profile, meta, citation=citation_for("listeners"),
    )
    from pipeline.corpus.validator import validate_corpus, validate_semantics

    document = {"schema_version": "1.1.0", "subjects": [subject], "edges": []}
    validate_corpus(document)
    assert validate_semantics(document) == []
    assert subject["provenance"]["source_recordings"][0].startswith("ds002722/")
    assert subject["provenance"]["dataset_nick"] == DATASET_NICKS["listeners"]
