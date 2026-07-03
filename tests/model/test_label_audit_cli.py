from pathlib import Path

import pytest

from pipeline.model import audit_faced_labels
from pipeline.model.audit_faced_labels import run_label_audit
from pipeline.model.config import MODEL_EMOTION_ORDER
from pipeline.model.faced_labels import StimulusInterval


def _complete_subject_intervals() -> tuple[StimulusInterval, ...]:
    intervals: list[StimulusInterval] = []
    video_id = 1
    for emotion in (
        "anger",
        "anger",
        "anger",
        "disgust",
        "disgust",
        "disgust",
        "fear",
        "fear",
        "fear",
        "sadness",
        "sadness",
        "sadness",
        "neutral",
        "neutral",
        "neutral",
        "neutral",
        "amusement",
        "amusement",
        "amusement",
        "inspiration",
        "inspiration",
        "inspiration",
        "joy",
        "joy",
        "joy",
        "tenderness",
        "tenderness",
        "tenderness",
    ):
        start = float(video_id * 40)
        intervals.append(StimulusInterval(video_id, emotion, start, start + 30.0))
        video_id += 1
    return tuple(intervals)


def test_run_label_audit_blocks_missing_data_zip(tmp_path: Path):
    code_zip = tmp_path / "Code.zip"
    code_zip.write_bytes(b"fake")

    result = run_label_audit(
        raw_root=tmp_path / "raw",
        code_zip=code_zip,
        output_path=tmp_path / "audit.md",
    )

    assert result.exit_code == 2
    assert "FACED Data.zip is missing" in result.message
    assert not (tmp_path / "audit.md").exists()


def test_run_label_audit_blocks_missing_code_zip(tmp_path: Path):
    data_zip = tmp_path / "raw" / "faced" / "Data.zip"
    data_zip.parent.mkdir(parents=True)
    data_zip.write_bytes(b"fake")

    result = run_label_audit(
        raw_root=tmp_path / "raw",
        code_zip=tmp_path / "missing-Code.zip",
        output_path=tmp_path / "audit.md",
    )

    assert result.exit_code == 2
    assert "FACED Code.zip is missing" in result.message
    assert not (tmp_path / "audit.md").exists()


def test_run_label_audit_blocks_incomplete_class_coverage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    data_zip = tmp_path / "raw" / "faced" / "Data.zip"
    code_zip = tmp_path / "Code.zip"
    data_zip.parent.mkdir(parents=True)
    data_zip.write_bytes(b"fake")
    code_zip.write_bytes(b"fake")
    incomplete = (StimulusInterval(1, "amusement", 10.0, 40.0),)

    monkeypatch.setattr(audit_faced_labels, "verify_official_code_zip", lambda path: None)
    monkeypatch.setattr(audit_faced_labels, "discover_faced_subject_ids", lambda path: ("sub000",))
    monkeypatch.setattr(
        audit_faced_labels,
        "load_faced_subject_intervals",
        lambda path, subject_id: incomplete,
    )

    result = run_label_audit(
        raw_root=tmp_path / "raw",
        code_zip=code_zip,
        output_path=tmp_path / "audit.md",
    )

    assert result.exit_code == 2
    assert "FACED event labels are missing classes" in result.message
    assert "inspiration" in result.message
    assert not (tmp_path / "audit.md").exists()


def test_run_label_audit_writes_sanitized_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    data_zip = tmp_path / "raw" / "faced" / "Data.zip"
    code_zip = tmp_path / "Code.zip"
    data_zip.parent.mkdir(parents=True)
    data_zip.write_bytes(b"fake")
    code_zip.write_bytes(b"fake")
    output = tmp_path / "audit.md"

    monkeypatch.setattr(audit_faced_labels, "verify_official_code_zip", lambda path: None)
    monkeypatch.setattr(
        audit_faced_labels,
        "discover_faced_subject_ids",
        lambda path: ("sub000", "sub001"),
    )
    monkeypatch.setattr(
        audit_faced_labels,
        "load_faced_subject_intervals",
        lambda path, subject_id: _complete_subject_intervals(),
    )

    result = run_label_audit(
        raw_root=tmp_path / "raw",
        code_zip=code_zip,
        output_path=output,
    )

    assert result.exit_code == 0
    assert result.message == "FACED label audit passed"
    text = output.read_text()
    assert "FACED label audit: PASS" in text
    assert "Subjects: 2" in text
    assert "Video intervals: 56" in text
    for emotion in MODEL_EMOTION_ORDER:
        assert f"- {emotion}:" in text
    assert "PatientGUID" not in text
    assert "BirthDate" not in text
    assert "ExamGUID" not in text
