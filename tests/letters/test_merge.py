import csv
import json

import pytest

from letters.inputs import build_input_packet, sha256_text
from pipeline.corpus.letters import (
    build_preview,
    promote_to_publication,
    review_blockers,
    write_review_queue,
)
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


def _queue_rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_regenerating_the_queue_preserves_recorded_review(tmp_path):
    """Human review survives a rerun. It is the one thing a rerun cannot redo."""
    queue_path = tmp_path / "queue.csv"
    rows = [
        {
            "corpus_id": "lonely/sub-01",
            "cohort": "lonely",
            "subject_id": "sub-01",
            "text_sha256": "a" * 64,
            "qc_status": "pass",
            "review_status": "unreviewed",
            "primary_reviewer": "",
            "secondary_reviewer": "",
            "second_read_required": True,
        }
    ]
    write_review_queue([dict(row) for row in rows], queue_path)

    # A reviewer records their read directly in the queue.
    recorded = _queue_rows(queue_path)
    recorded[0]["review_status"] = "primary-reviewed"
    recorded[0]["primary_reviewer"] = "a reviewer"
    with queue_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(recorded[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(recorded)

    # Merging again must not silently erase that.
    write_review_queue([dict(row) for row in rows], queue_path)
    after = _queue_rows(queue_path)
    assert after[0]["review_status"] == "primary-reviewed"
    assert after[0]["primary_reviewer"] == "a reviewer"
    assert after[0]["qc_status"] == "pass"


def test_regenerating_the_queue_resets_review_when_the_text_changed(tmp_path):
    """An edited draft is a different draft, so its approval does not carry."""
    queue_path = tmp_path / "queue.csv"
    base = {
        "corpus_id": "lonely/sub-01",
        "cohort": "lonely",
        "subject_id": "sub-01",
        "text_sha256": "a" * 64,
        "qc_status": "pass",
        "review_status": "reviewed",
        "primary_reviewer": "a reviewer",
        "secondary_reviewer": "another reviewer",
        "second_read_required": True,
    }
    write_review_queue([dict(base)], queue_path)

    # What a real regeneration supplies: same subject, new text hash, and the
    # unreviewed defaults that build_preview always emits.
    regenerated = dict(
        base,
        text_sha256="b" * 64,
        review_status="unreviewed",
        primary_reviewer="",
        secondary_reviewer="",
    )
    write_review_queue([regenerated], queue_path)

    after = _queue_rows(queue_path)
    assert after[0]["text_sha256"] == "b" * 64
    assert after[0]["review_status"] == "unreviewed"
    assert after[0]["primary_reviewer"] == ""
    assert after[0]["secondary_reviewer"] == ""


def _queue_file(tmp_path, rows):
    path = tmp_path / "queue.csv"
    fields = [
        "corpus_id", "cohort", "subject_id", "text_sha256", "qc_status",
        "review_status", "primary_reviewer", "secondary_reviewer",
        "second_read_required",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def _row(**overrides):
    row = {
        "corpus_id": "lonely/sub-01", "cohort": "lonely", "subject_id": "sub-01",
        "text_sha256": "a" * 64, "qc_status": "pass", "review_status": "reviewed",
        "primary_reviewer": "reader one", "secondary_reviewer": "reader two",
        "second_read_required": "True",
    }
    row.update(overrides)
    return row


def test_publication_gate_opens_when_every_read_is_recorded(tmp_path):
    queue = _queue_file(tmp_path, [_row()])
    assert review_blockers(queue, {"lonely/sub-01": "a" * 64}) == []


def test_publication_gate_requires_a_second_read_for_lonely(tmp_path):
    queue = _queue_file(tmp_path, [_row(secondary_reviewer="")])
    blockers = review_blockers(queue, {"lonely/sub-01": "a" * 64})
    assert any("second read required" in blocker for blocker in blockers)


def test_publication_gate_requires_the_second_reader_to_be_distinct(tmp_path):
    """The commitment is a second *reader*, not a second signature."""
    queue = _queue_file(tmp_path, [_row(secondary_reviewer="reader one")])
    blockers = review_blockers(queue, {"lonely/sub-01": "a" * 64})
    assert any("distinct" in blocker for blocker in blockers)


def test_publication_gate_rejects_an_approval_for_different_text(tmp_path):
    """Approval is bound to an exact hash; edited text voids it."""
    queue = _queue_file(tmp_path, [_row()])
    blockers = review_blockers(queue, {"lonely/sub-01": "b" * 64})
    assert any("different text" in blocker for blocker in blockers)


def test_publication_gate_rejects_an_unreviewed_subject(tmp_path):
    queue = _queue_file(tmp_path, [_row()])
    blockers = review_blockers(queue, {"lonely/sub-01": "a" * 64, "counters/S0": "c" * 64})
    assert any("no review recorded" in blocker for blocker in blockers)


def test_promotion_clears_only_drafts_that_also_passed_qc(tmp_path):
    """A human approving a flagged draft is a read, not a waiver."""
    queue = _queue_file(tmp_path, [
        _row(),
        _row(corpus_id="counters/S0", cohort="counters", subject_id="S0",
             second_read_required="False", secondary_reviewer=""),
    ])
    corpus = {"subjects": [
        {"corpus_id": "lonely/sub-01",
         "letter": {"status": "generated", "reviewed": False,
                    "publication_ready": False, "qc_result": {"passed": False}}},
        {"corpus_id": "counters/S0",
         "letter": {"status": "generated", "reviewed": False,
                    "publication_ready": False, "qc_result": {"passed": True}}},
    ]}
    promoted = promote_to_publication(corpus, queue)
    flagged, clean = (s["letter"] for s in promoted["subjects"])

    assert flagged["status"] == "double-read"      # both reads happened
    assert flagged["reviewed"] is True
    assert flagged["publication_ready"] is False   # but the finding stands

    assert clean["status"] == "curated"
    assert clean["reviewed"] is True
    assert clean["publication_ready"] is True
