from pathlib import Path

from pipeline.model.audit_faced_labels import run_label_audit
from pipeline.model.config import MODEL_EMOTION_ORDER


def _complete_stimulus_table() -> str:
    rows = ["video_id,emotion,start_seconds,duration_seconds"]
    for index, emotion in enumerate(MODEL_EMOTION_ORDER, start=1):
        rows.append(f"{index},{emotion},{index * 40.0},30.0")
    return "\n".join(rows) + "\n"


def test_run_label_audit_blocks_missing_verified_table(tmp_path: Path):
    result = run_label_audit(
        stimulus_table=tmp_path / "missing.csv",
        output_path=tmp_path / "audit.md",
    )

    assert result.exit_code == 2
    assert "verified FACED stimulus table is missing" in result.message
    assert not (tmp_path / "audit.md").exists()


def test_run_label_audit_blocks_incomplete_class_coverage(tmp_path: Path):
    table = tmp_path / "stimuli.csv"
    table.write_text(
        "video_id,emotion,start_seconds,duration_seconds\n"
        "1,amusement,10.0,30.0\n"
        "2,neutral,50.0,30.0\n"
    )

    result = run_label_audit(
        stimulus_table=table,
        output_path=tmp_path / "audit.md",
    )

    assert result.exit_code == 2
    assert "FACED stimulus table is missing classes" in result.message
    assert "inspiration" in result.message
    assert not (tmp_path / "audit.md").exists()


def test_run_label_audit_writes_sanitized_report(tmp_path: Path):
    table = tmp_path / "stimuli.csv"
    table.write_text(_complete_stimulus_table())
    output = tmp_path / "audit.md"

    result = run_label_audit(stimulus_table=table, output_path=output)

    assert result.exit_code == 0
    assert result.message == "FACED label audit passed"
    text = output.read_text()
    assert "FACED label audit: PASS" in text
    for emotion in MODEL_EMOTION_ORDER:
        assert f"- {emotion}: 1" in text
    assert "PatientGUID" not in text
    assert "BirthDate" not in text
    assert "ExamGUID" not in text
