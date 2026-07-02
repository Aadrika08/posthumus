from pathlib import Path

import numpy as np
import pytest

from pipeline.model.faced_labels import (
    StimulusInterval,
    assign_epoch_labels,
    load_stimulus_table,
    sanitized_label_audit,
)


def test_load_stimulus_table_accepts_only_fixed_emotions(tmp_path: Path):
    table = tmp_path / "stimuli.csv"
    table.write_text(
        "video_id,emotion,start_seconds,duration_seconds\n"
        "1,amusement,10.0,30.0\n"
        "2,neutral,50.0,30.0\n"
    )

    intervals = load_stimulus_table(table)

    assert intervals == (
        StimulusInterval(1, "amusement", 10.0, 40.0),
        StimulusInterval(2, "neutral", 50.0, 80.0),
    )


def test_load_stimulus_table_rejects_unknown_emotion(tmp_path: Path):
    table = tmp_path / "stimuli.csv"
    table.write_text(
        "video_id,emotion,start_seconds,duration_seconds\n"
        "1,curiosity,10.0,30.0\n"
    )

    with pytest.raises(ValueError, match="unknown FACED emotion"):
        load_stimulus_table(table)


def test_assign_epoch_labels_requires_full_epoch_inside_interval():
    intervals = (
        StimulusInterval(1, "joy", 10.0, 20.0),
        StimulusInterval(2, "sadness", 30.0, 40.0),
    )

    labels = assign_epoch_labels(
        np.array([8.0, 10.0, 16.0, 18.0, 30.0, 38.0]),
        epoch_seconds=4.0,
        intervals=intervals,
    )

    assert labels == (None, "joy", "joy", None, "sadness", None)


def test_sanitized_label_audit_contains_no_subject_sidecar_identifiers():
    audit = sanitized_label_audit(
        subject_id="sub000",
        candidate_epochs=6,
        labeled_epochs=("joy", "joy", "sadness"),
        unlabeled_epochs=3,
    )

    assert audit == {
        "subject_id": "sub000",
        "candidate_epochs": 6,
        "labeled_epochs": 3,
        "unlabeled_epochs": 3,
        "class_counts": {"joy": 2, "sadness": 1},
    }
