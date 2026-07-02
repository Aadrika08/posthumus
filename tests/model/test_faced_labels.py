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


@pytest.mark.parametrize(
    "header",
    [
        "video_id,emotion,start_seconds\n",
        "video_id,emotion,start_seconds,duration_seconds,subject_sidecar\n",
    ],
)
def test_load_stimulus_table_rejects_malformed_schema(
    tmp_path: Path, header: str
):
    table = tmp_path / "stimuli.csv"
    table.write_text(f"{header}1,amusement,10.0,30.0,secret-sidecar-id\n")

    with pytest.raises(ValueError, match="invalid FACED stimulus table schema"):
        load_stimulus_table(table)


@pytest.mark.parametrize(
    ("start_seconds", "duration_seconds", "field"),
    [
        ("-1.0", "30.0", "start_seconds"),
        ("10.0", "0.0", "duration_seconds"),
        ("10.0", "-1.0", "duration_seconds"),
        ("nan", "30.0", "start_seconds"),
        ("10.0", "inf", "duration_seconds"),
    ],
)
def test_load_stimulus_table_rejects_invalid_timing_with_sanitized_error(
    tmp_path: Path, start_seconds: str, duration_seconds: str, field: str
):
    table = tmp_path / "stimuli.csv"
    table.write_text(
        "video_id,emotion,start_seconds,duration_seconds\n"
        f"1,amusement,{start_seconds},{duration_seconds}\n"
    )

    with pytest.raises(
        ValueError, match=f"invalid FACED interval timing at row 2: {field}"
    ) as exc_info:
        load_stimulus_table(table)

    assert "amusement" not in str(exc_info.value)
    assert "video_id" not in str(exc_info.value)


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


@pytest.mark.parametrize("epoch_seconds", [0.0, -1.0, float("nan"), float("inf")])
def test_assign_epoch_labels_requires_positive_finite_epoch_seconds(
    epoch_seconds: float,
):
    with pytest.raises(ValueError, match="epoch_seconds must be positive and finite"):
        assign_epoch_labels(
            np.array([10.0]),
            epoch_seconds=epoch_seconds,
            intervals=(StimulusInterval(1, "joy", 10.0, 20.0),),
        )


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
