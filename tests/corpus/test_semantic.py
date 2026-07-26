# tests/corpus/test_semantic.py
from pipeline.corpus.validator import validate_semantics, SCHEMA_VERSION

EMOTIONS = ["amusement", "inspiration", "joy", "tenderness", "anger",
            "fear", "disgust", "sadness", "neutral"]


def subj(dist, dominant, duration=600, hi_t=12.0):
    return {
        "corpus_id": "watchers/S-001",
        "subject_id": "S-001", "cohort": "watchers", "dataset": "RSVP",
        "year": 2014, "task": "watching", "duration_seconds": duration,
        "n_channels": 14, "sampling_rate": 128, "provenance": {},
        "prediction": {
            "dominant_emotion": dominant, "distribution": dist, "mean_confidence": 0.4,
            "highest_confidence_moment": {"emotion": dominant, "confidence": 0.8, "t_seconds": hi_t},
            "lowest_confidence_moment": {"emotion": "fear", "confidence": 0.1, "t_seconds": 5.0},
            "epoch_coverage": {"n_epochs": 100, "n_rejected": 2},
        },
    }


def good_dist():
    d = {e: 0.0 for e in EMOTIONS}
    d["neutral"] = 1.0
    return d


def test_clean_doc_has_no_errors():
    doc = {"schema_version": SCHEMA_VERSION, "subjects": [subj(good_dist(), "neutral")], "edges": []}
    assert validate_semantics(doc) == []


def test_distribution_not_summing_to_one_flagged():
    d = good_dist()
    d["joy"] = 0.5  # now sums to 1.5
    errs = validate_semantics({"schema_version": SCHEMA_VERSION, "subjects": [subj(d, "neutral")], "edges": []})
    assert any("sum" in e for e in errs)


def test_dominant_not_argmax_flagged():
    errs = validate_semantics({"schema_version": SCHEMA_VERSION, "subjects": [subj(good_dist(), "joy")], "edges": []})
    assert any("dominant" in e for e in errs)


def test_self_edge_flagged():
    doc = {"schema_version": SCHEMA_VERSION, "subjects": [subj(good_dist(), "neutral")],
           "edges": [{"source": "watchers/S-001", "target": "watchers/S-001", "similarity": 0.9, "edge_id": "watchers/S-001--watchers/S-001"}]}
    assert any("self-edge" in e for e in validate_semantics(doc))


def test_edge_to_missing_subject_flagged():
    doc = {"schema_version": SCHEMA_VERSION, "subjects": [subj(good_dist(), "neutral")],
           "edges": [{"source": "watchers/S-001", "target": "watchers/S-999", "similarity": 0.9, "edge_id": "watchers/S-001--watchers/S-999"}]}
    assert any("unknown" in e for e in validate_semantics(doc))


def test_moment_past_duration_flagged():
    doc = {"schema_version": SCHEMA_VERSION, "subjects": [subj(good_dist(), "neutral", duration=10, hi_t=99.0)], "edges": []}
    assert any("duration" in e for e in validate_semantics(doc))
