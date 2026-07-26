# pipeline/corpus/fixtures/fake_corpus.py
"""Hand-built 3-subject corpus that proves the data contract end-to-end."""
import json
from pathlib import Path

from pipeline.corpus.validator import SCHEMA_VERSION, EMOTION_ORDER


def _dist(weights: dict) -> dict:
    d = {e: 0.0 for e in EMOTION_ORDER}
    d.update(weights)
    total = sum(d.values())
    return {e: v / total for e, v in d.items()}


def _subject(sid, cohort, dataset, year, task, dominant, weights, with_letter=False):
    dist = _dist(weights)
    dominant = max(EMOTION_ORDER, key=lambda e: dist[e])
    subj = {
        "corpus_id": f"{cohort}/{sid}",
        "subject_id": sid, "cohort": cohort, "dataset": dataset, "year": year,
        "institution": None, "city": None, "country": None, "task": task,
        "duration_seconds": 600, "n_channels": 14, "sampling_rate": 128,
        "provenance": {"task": "dataset-readme", "year": "dataset-readme"},
        "prediction": {
            "dominant_emotion": dominant, "distribution": dist, "mean_confidence": 0.4,
            "highest_confidence_moment": {
                "emotion": dominant, "confidence": 0.71, "t_seconds": 120.0,
                "recording_id": f"{sid}-fixture",
            },
            "lowest_confidence_moment": {
                "emotion": "fear", "confidence": 0.12, "t_seconds": 300.0,
                "recording_id": f"{sid}-fixture",
            },
            "epoch_coverage": {"n_epochs": 150, "n_rejected": 6},
        },
    }
    if with_letter:
        subj["letter"] = {
            "status": "curated",
            "draft_text": None,
            "text_sha256": None,
            "reviewed": True,
            "publication_ready": False,
            "raw_ref": f"letters/generated/{cohort}/{sid}.md",
            "curated_text": ("This is a placeholder letter proving the contract. "
                             "The model believes you felt something; it cannot know. "
                             f"— {sid}"),
            "curator": "fixture", "qc_result": {"banned_terms": 0, "hedge_ok": True},
            "prompt_version": "v0", "model_version": "fixture", "takedown_reason": None,
        }
        subj["waveform_ref"] = {"path": f"waveforms/{cohort}/{sid}.json", "checksum": "deadbeef"}
    return subj


def build_fake_corpus() -> dict:
    subjects = [
        _subject("S-001", "watchers", "RSVP", 2014, "watching rapid image streams",
                 "neutral", {"neutral": 4, "sadness": 2, "tenderness": 1}, with_letter=True),
        _subject("S-002", "sleepers", "Sleep-EDF", 1989, "whole-night polysomnography",
                 "fear", {"fear": 3, "neutral": 3, "sadness": 2}),
        _subject("S-003", "counters", "EEG-Mental-Arithmetic", 2017, "timed subtraction",
                 "anger", {"anger": 3, "neutral": 2, "disgust": 2}),
    ]
    edges = [{
        "source": "sleepers/S-002",
        "target": "watchers/S-001",
        "similarity": 0.88,
        "edge_id": "sleepers/S-002--watchers/S-001",
    }]
    return {"schema_version": SCHEMA_VERSION, "subjects": subjects, "edges": edges}


def write_fake_corpus(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(build_fake_corpus(), indent=2))
