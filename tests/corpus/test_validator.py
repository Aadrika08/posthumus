import pytest
from jsonschema import ValidationError
from pipeline.corpus.validator import validate_corpus, SCHEMA_VERSION

EMOTIONS = [
    "amusement", "inspiration", "joy", "tenderness", "anger",
    "fear", "disgust", "sadness", "neutral",
]


def minimal_subject():
    return {
        "corpus_id": "watchers/S-001",
        "subject_id": "S-001",
        "cohort": "watchers",
        "dataset": "RSVP",
        "year": 2014,
        "institution": None,
        "city": None,
        "country": None,
        "task": "watching rapid image streams",
        "duration_seconds": 600,
        "n_channels": 14,
        "sampling_rate": 128,
        "provenance": {"task": "manual", "year": "dataset-readme"},
    }


def minimal_doc():
    return {"schema_version": SCHEMA_VERSION, "subjects": [minimal_subject()], "edges": []}


def test_minimal_doc_is_valid():
    validate_corpus(minimal_doc())  # must not raise


def test_missing_schema_version_fails():
    doc = minimal_doc()
    del doc["schema_version"]
    with pytest.raises(ValidationError):
        validate_corpus(doc)


def test_unknown_cohort_fails():
    doc = minimal_doc()
    doc["subjects"][0]["cohort"] = "martians"
    with pytest.raises(ValidationError):
        validate_corpus(doc)
