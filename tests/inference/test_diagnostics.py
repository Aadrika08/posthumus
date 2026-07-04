import json

import pytest

from pipeline.inference.diagnostics import (
    cohort_diagnostics,
    load_prediction_artifact,
    write_diagnostics_report,
)


def _record(
    recording_id: str,
    dominant: str,
    confidence: float,
    amusement: float,
    neutral: float,
) -> dict:
    distribution = {
        "amusement": amusement,
        "inspiration": 0.0,
        "joy": 0.0,
        "tenderness": 0.0,
        "anger": 0.0,
        "fear": 0.0,
        "disgust": 0.0,
        "sadness": 0.0,
        "neutral": neutral,
    }
    return {
        "dataset_id": "listeners",
        "recording_id": recording_id,
        "source_path": f"listeners/{recording_id}.edf",
        "model_version": "v0.3.0",
        "prediction": {
            "dominant_emotion": dominant,
            "distribution": distribution,
            "mean_confidence": confidence,
            "highest_confidence_moment": {
                "emotion": dominant,
                "confidence": confidence,
                "t_seconds": 0.0,
            },
            "lowest_confidence_moment": {
                "emotion": dominant,
                "confidence": confidence,
                "t_seconds": 0.0,
            },
            "epoch_coverage": {"n_epochs": 10, "n_rejected": 2},
        },
    }


def test_cohort_diagnostics_summarizes_confidence_and_distributions():
    summary = cohort_diagnostics(
        "listeners",
        [
            _record("sub-01", "amusement", 0.7, 0.8, 0.2),
            _record("sub-02", "neutral", 0.3, 0.1, 0.9),
        ],
    )

    assert summary["cohort"] == "listeners"
    assert summary["record_count"] == 2
    assert summary["mean_confidence"]["mean"] == pytest.approx(0.5)
    assert summary["mean_confidence"]["min"] == pytest.approx(0.3)
    assert summary["mean_confidence"]["max"] == pytest.approx(0.7)
    assert summary["low_confidence_fraction_below_0_35"] == pytest.approx(0.5)
    assert summary["dominant_emotion_counts"] == {"amusement": 1, "neutral": 1}
    assert summary["mean_distribution"]["amusement"] == pytest.approx(0.45)
    assert summary["mean_distribution"]["neutral"] == pytest.approx(0.55)
    assert summary["epoch_coverage"]["total_retained_epochs"] == 20
    assert summary["epoch_coverage"]["total_rejected_epochs"] == 4


def test_cohort_diagnostics_rejects_empty_records():
    with pytest.raises(ValueError, match="no prediction records"):
        cohort_diagnostics("listeners", [])


def test_load_prediction_artifact_reads_records(tmp_path):
    path = tmp_path / "listeners-predictions.json"
    path.write_text(
        json.dumps({"model_version": "v0.3.0", "records": [_record("sub-01", "neutral", 0.4, 0.3, 0.7)]}),
        encoding="utf-8",
    )

    cohort, records = load_prediction_artifact(path)

    assert cohort == "listeners"
    assert records[0]["recording_id"] == "sub-01"


def test_write_diagnostics_report_is_deterministic(tmp_path):
    input_path = tmp_path / "listeners-predictions.json"
    input_path.write_text(
        json.dumps(
            {
                "model_version": "v0.3.0",
                "records": [_record("sub-01", "neutral", 0.4, 0.3, 0.7)],
            },
        ),
        encoding="utf-8",
    )

    output_path = write_diagnostics_report(
        [input_path],
        tmp_path / "diagnostics.json",
    )

    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert payload["model_version"] == "v0.3.0"
    assert payload["cohorts"][0]["cohort"] == "listeners"
