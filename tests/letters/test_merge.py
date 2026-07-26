import json

import pytest

from letters.inputs import build_input_packet, sha256_text
from pipeline.corpus.letters import build_preview
from pipeline.corpus.validator import SCHEMA_VERSION, validate_semantics


def _subject(cohort="listeners", subject_id="sub-01"):
    distribution = {
        "amusement": 0.0,
        "inspiration": 0.0,
        "joy": 0.0,
        "tenderness": 0.0,
        "anger": 0.0,
        "fear": 0.0,
        "disgust": 0.0,
        "sadness": 0.2,
        "neutral": 0.8,
    }
    return {
        "corpus_id": f"{cohort}/{subject_id}",
        "subject_id": subject_id,
        "cohort": cohort,
        "dataset": "dataset",
        "year": None,
        "task": "task",
        "duration_seconds": 60,
        "n_channels": 14,
        "sampling_rate": 128,
        "provenance": {},
        "prediction": {
            "dominant_emotion": "neutral",
            "distribution": distribution,
            "mean_confidence": 0.3,
            "highest_confidence_moment": {
                "emotion": "neutral",
                "confidence": 0.4,
                "t_seconds": 4,
                "recording_id": f"{subject_id}-recording",
            },
            "lowest_confidence_moment": {
                "emotion": "sadness",
                "confidence": 0.2,
                "t_seconds": 8,
                "recording_id": f"{subject_id}-recording",
            },
            "epoch_coverage": {"n_epochs": 10, "n_rejected": 0},
        },
    }


def _write_generation(
    tmp_path,
    subject,
    text="a valid generated letter",
    *,
    passed=True,
    errors=None,
):
    cohort = subject["cohort"]
    subject_id = subject["subject_id"]
    digest = sha256_text(text)
    generated = tmp_path / "generated" / cohort / f"{subject_id}.json"
    qc = tmp_path / "qc" / cohort / f"{subject_id}.json"
    generated.parent.mkdir(parents=True)
    qc.parent.mkdir(parents=True)
    generated.write_text(
        json.dumps(
            {
                "cohort": cohort,
                "subject_id": subject_id,
                "input_hash": build_input_packet(subject)["input_hash"],
                "model": "minimax/MiniMax-M3",
                "letter": text,
                "text_hash": digest,
            }
        )
    )
    qc.write_text(
        json.dumps(
            {
                "passed": passed,
                "text_hash": digest,
                "word_count": 180,
                "errors": errors or [],
                "warnings": [],
            }
        )
    )
    return tmp_path / "generated", tmp_path / "qc"


def test_preview_merge_is_sanitized_and_unreviewed(tmp_path):
    subject = _subject()
    generated, qc = _write_generation(tmp_path, subject)
    preview, queue = build_preview(
        {"schema_version": SCHEMA_VERSION, "subjects": [subject], "edges": []},
        generated_root=generated,
        qc_root=qc,
    )
    letter = preview["subjects"][0]["letter"]
    assert letter["status"] == "generated"
    assert letter["reviewed"] is False
    assert letter["publication_ready"] is False
    assert letter["raw_ref"] is None
    assert letter["curator"] is None
    assert validate_semantics(preview) == []
    assert queue[0]["second_read_required"] is False


def test_preview_merge_distinguishes_duplicate_display_ids(tmp_path):
    subjects = [_subject("listeners"), _subject("lonely")]
    for subject in subjects:
        _write_generation(tmp_path, subject, text=f"draft for {subject['corpus_id']}")
    preview, queue = build_preview(
        {"schema_version": SCHEMA_VERSION, "subjects": subjects, "edges": []},
        generated_root=tmp_path / "generated",
        qc_root=tmp_path / "qc",
    )
    assert {row["corpus_id"] for row in queue} == {
        "listeners/sub-01",
        "lonely/sub-01",
    }
    assert len(preview["subjects"]) == 2


def test_preview_merge_rejects_missing_generation(tmp_path):
    subject = _subject()
    with pytest.raises(ValueError, match="missing generated"):
        build_preview(
            {"schema_version": SCHEMA_VERSION, "subjects": [subject], "edges": []},
            generated_root=tmp_path / "generated",
            qc_root=tmp_path / "qc",
        )


def test_preview_merge_includes_failed_qc_for_human_review(tmp_path):
    subject = _subject()
    generated, qc = _write_generation(
        tmp_path,
        subject,
        passed=False,
        errors=["word_count:149 not in [150,220]"],
    )

    preview, queue = build_preview(
        {"schema_version": SCHEMA_VERSION, "subjects": [subject], "edges": []},
        generated_root=generated,
        qc_root=qc,
    )

    assert preview["subjects"][0]["letter"]["qc_result"]["passed"] is False
    assert queue[0]["qc_status"] == "needs-human"


def test_preview_merge_marks_shared_twelve_word_span_for_review(tmp_path):
    subjects = [_subject("listeners"), _subject("lonely")]
    phrase = "one two three four five six seven eight nine ten eleven twelve"
    for subject in subjects:
        _write_generation(
            tmp_path,
            subject,
            text=f"{phrase} unique {subject['corpus_id']}",
        )

    preview, queue = build_preview(
        {"schema_version": SCHEMA_VERSION, "subjects": subjects, "edges": []},
        generated_root=tmp_path / "generated",
        qc_root=tmp_path / "qc",
    )

    assert all(
        subject["letter"]["qc_result"]["passed"] is False
        for subject in preview["subjects"]
    )
    assert all(row["qc_status"] == "needs-human" for row in queue)
