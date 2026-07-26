import pytest
from jsonschema import ValidationError
from pipeline.corpus.validator import validate_corpus, SCHEMA_VERSION

EMOTIONS = ["amusement", "inspiration", "joy", "tenderness", "anger",
            "fear", "disgust", "sadness", "neutral"]


def subject_with_prediction():
    dist = {e: 0.0 for e in EMOTIONS}
    dist["neutral"] = 1.0
    return {
        "corpus_id": "watchers/S-001",
        "subject_id": "S-001", "cohort": "watchers", "dataset": "RSVP",
        "year": 2014, "task": "watching", "duration_seconds": 600,
        "n_channels": 14, "sampling_rate": 128, "provenance": {},
        "prediction": {
            "dominant_emotion": "neutral",
            "distribution": dist,
            "mean_confidence": 0.42,
            "highest_confidence_moment": {"emotion": "neutral", "confidence": 0.8, "t_seconds": 12.0, "recording_id": "S-001"},
            "lowest_confidence_moment": {"emotion": "fear", "confidence": 0.11, "t_seconds": 300.0, "recording_id": "S-001"},
            "epoch_coverage": {"n_epochs": 150, "n_rejected": 8},
        },
        "letter": {
            "status": "generated", "raw_ref": "letters/generated/watchers/S-001.md",
            "draft_text": None, "text_sha256": None,
            "reviewed": False, "publication_ready": False,
            "curated_text": None, "curator": None, "qc_result": None,
            "prompt_version": "v0", "model_version": "claude", "takedown_reason": None,
        },
    }


def doc(subj):
    return {"schema_version": SCHEMA_VERSION, "subjects": [subj], "edges": []}


def test_full_subject_valid():
    validate_corpus(doc(subject_with_prediction()))


def test_distribution_missing_emotion_fails():
    s = subject_with_prediction()
    del s["prediction"]["distribution"]["fear"]
    with pytest.raises(ValidationError):
        validate_corpus(doc(s))


def test_bad_letter_status_fails():
    s = subject_with_prediction()
    s["letter"]["status"] = "draft"
    with pytest.raises(ValidationError):
        validate_corpus(doc(s))


def test_edge_valid():
    d = doc(subject_with_prediction())
    d["edges"] = [{"source": "watchers/S-001", "target": "watchers/S-002", "similarity": 0.91, "edge_id": "e1"}]
    validate_corpus(d)


def test_edge_similarity_out_of_range_fails():
    d = doc(subject_with_prediction())
    d["edges"] = [{"source": "watchers/S-001", "target": "watchers/S-002", "similarity": 1.4, "edge_id": "e1"}]
    with pytest.raises(ValidationError):
        validate_corpus(d)
