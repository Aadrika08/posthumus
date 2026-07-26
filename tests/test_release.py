from copy import deepcopy

from letters.inputs import sha256_text
from pipeline.corpus.fixtures.fake_corpus import build_fake_corpus
from pipeline.release import validate_private_preview


def _preview_fixture():
    corpus = build_fake_corpus()
    for subject in corpus["subjects"]:
        text = f"generated draft for {subject['corpus_id']}"
        subject.pop("waveform_ref", None)
        subject["letter"] = {
            "status": "generated",
            "draft_text": text,
            "text_sha256": sha256_text(text),
            "reviewed": False,
            "publication_ready": False,
            "raw_ref": None,
            "curated_text": None,
            "curator": None,
            "qc_result": {"passed": True, "word_count": 180, "warnings": []},
            "prompt_version": "v1",
            "model_version": "minimax/MiniMax-M3",
            "takedown_reason": None,
        }
    return corpus


def test_private_preview_validator_accepts_sanitized_generated_letters():
    assert validate_private_preview(_preview_fixture(), expected_subjects=3) == []


def test_private_preview_validator_rejects_review_or_waveform_leaks():
    corpus = _preview_fixture()
    broken = deepcopy(corpus)
    broken["subjects"][0]["letter"]["reviewed"] = True
    broken["subjects"][1]["waveform_ref"] = {"path": "x", "checksum": "y"}
    errors = validate_private_preview(broken, expected_subjects=3)
    assert any("unreviewed" in error for error in errors)
    assert any("waveform" in error for error in errors)


def test_private_preview_accepts_explicit_qc_exception_for_review():
    corpus = _preview_fixture()
    corpus["subjects"][0]["letter"]["qc_result"] = {
        "passed": False,
        "word_count": 149,
        "errors": ["word_count:149 not in [150,220]"],
        "warnings": [],
    }

    assert validate_private_preview(corpus, expected_subjects=3) == []


def test_private_preview_rejects_failed_qc_without_error_metadata():
    corpus = _preview_fixture()
    corpus["subjects"][0]["letter"]["qc_result"] = {
        "passed": False,
        "word_count": 149,
        "errors": [],
        "warnings": [],
    }

    errors = validate_private_preview(corpus, expected_subjects=3)
    assert any("actionable error metadata" in error for error in errors)
