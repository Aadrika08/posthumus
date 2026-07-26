"""Tests for v0.5 constellation edges and kin lists."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline.corpus.edges import (
    DEFAULT_MAX_KIN,
    assemble_edged_corpus,
    compute_edges,
    write_edged_corpus,
)
from pipeline.corpus.validator import (
    SCHEMA_VERSION,
    validate_corpus,
    validate_semantics,
)


def _subject(
    subject_id: str,
    *,
    cohort: str = "counters",
    distribution: dict[str, float] | None = None,
) -> dict:
    base_distribution = {
        "amusement": 0.0, "inspiration": 0.0, "joy": 0.0,
        "tenderness": 0.0, "anger": 0.0, "fear": 0.0,
        "disgust": 0.0, "sadness": 0.0, "neutral": 1.0,
    }
    if distribution:
        base_distribution.update(distribution)
        total = sum(base_distribution.values())
        if total > 0:
            base_distribution = {
                k: v / total for k, v in base_distribution.items()
            }
    return {
        "corpus_id": f"{cohort}/{subject_id}",
        "subject_id": subject_id,
        "cohort": cohort,
        "dataset": f"{cohort}-dataset",
        "year": 2020,
        "institution": None,
        "city": None,
        "country": None,
        "task": f"{cohort}-task",
        "duration_seconds": 60.0,
        "n_channels": 14,
        "sampling_rate": 128.0,
        "provenance": {"task": "test-fixture"},
        "prediction": {
            "dominant_emotion": max(
                base_distribution, key=lambda emotion: base_distribution[emotion]
            ),
            "distribution": base_distribution,
            "mean_confidence": 0.5,
            "highest_confidence_moment": {
                "emotion": "neutral", "confidence": 0.7, "t_seconds": 0.0,
                "recording_id": f"{subject_id}-recording",
            },
            "lowest_confidence_moment": {
                "emotion": "neutral", "confidence": 0.2, "t_seconds": 4.0,
                "recording_id": f"{subject_id}-recording",
            },
            "epoch_coverage": {"n_epochs": 5, "n_rejected": 0},
        },
    }


def test_compute_edges_self_pairs_are_excluded():
    subjects = [_subject("S001"), _subject("S002")]
    edges = compute_edges(subjects)
    edge_endpoints = [(edge["source"], edge["target"]) for edge in edges]
    assert all(a != b for a, b in edge_endpoints)
    assert edge_endpoints == [("counters/S001", "counters/S002")]
    # Two identical neutral distributions → cosine 1.0 → 1 edge.
    assert len(edges) == 1
    assert edges[0]["edge_id"] == "counters/S001--counters/S002"
    assert edges[0]["similarity"] == pytest.approx(1.0, abs=1e-6)


def test_compute_edges_respects_threshold():
    subjects = [
        _subject("S001"),
        _subject(
            "S002",
            distribution={
                "neutral": 0.1, "joy": 0.9,
                "amusement": 0.0, "inspiration": 0.0, "tenderness": 0.0,
                "anger": 0.0, "fear": 0.0, "disgust": 0.0, "sadness": 0.0,
            },
        ),
    ]
    edges = compute_edges(subjects, threshold=0.85)
    assert edges == []


def test_compute_edges_is_deterministic_across_runs():
    subjects = [
        _subject(f"S{i:03d}", distribution={
            "amusement": (i + 1) / 45.0, "neutral": (9 - i) / 45.0,
        })
        for i in range(9)
    ]
    first = compute_edges(subjects)
    second = compute_edges(subjects)
    assert first == second


def test_compute_edges_caps_top_kin_per_subject():
    # 9 subjects with near-identical neutral-heavy distributions → each subject
    # should keep at most DEFAULT_MAX_KIN kin in their top_kin list.
    subjects = [_subject(f"S{i:03d}", cohort="counters" if i < 5 else "imaginers")
                for i in range(9)]
    edged = assemble_edged_corpus({"schema_version": SCHEMA_VERSION, "subjects": subjects})
    for subject in edged["subjects"]:
        assert 0 <= len(subject["top_kin"]) <= DEFAULT_MAX_KIN


def test_compute_edges_skips_all_zero_and_uniform_distributions():
    zero_subject = _subject("S000", distribution={
        "amusement": 0.0, "inspiration": 0.0, "joy": 0.0,
        "tenderness": 0.0, "anger": 0.0, "fear": 0.0,
        "disgust": 0.0, "sadness": 0.0, "neutral": 0.0,
    })
    uniform_subject = _subject("S001", distribution={
        "amusement": 1.0, "inspiration": 1.0, "joy": 1.0,
        "tenderness": 1.0, "anger": 1.0, "fear": 1.0,
        "disgust": 1.0, "sadness": 1.0, "neutral": 1.0,
    })
    real_subject = _subject("S002")
    edges = compute_edges([zero_subject, uniform_subject, real_subject])
    edge_subjects = {edge["source"] for edge in edges} | {edge["target"] for edge in edges}
    assert "counters/S000" not in edge_subjects
    assert "counters/S001" not in edge_subjects
    assert "counters/S002" not in edge_subjects


def test_compute_edges_uses_lexical_id_for_edge_id():
    subjects = [
        _subject("S010", cohort="imaginers"),
        _subject("S002", cohort="counters"),
    ]
    edges = compute_edges(subjects)
    assert edges[0]["edge_id"] == "counters/S002--imaginers/S010"
    assert edges[0]["source"] == "counters/S002"
    assert edges[0]["target"] == "imaginers/S010"


def test_assemble_edged_corpus_attaches_top_kin():
    subjects = [
        _subject("S001", cohort="counters"),
        _subject("S002", cohort="imaginers"),
        _subject("S003", cohort="lonely"),
        _subject("S004", cohort="listeners"),
        _subject("S005", cohort="counters"),
    ]
    enriched = assemble_edged_corpus({"schema_version": SCHEMA_VERSION, "subjects": subjects})
    validate_corpus(enriched)
    assert validate_semantics(enriched) == []
    by_subject = {s["corpus_id"]: s for s in enriched["subjects"]}
    for subject in by_subject.values():
        assert "top_kin" in subject
        assert 0 <= len(subject["top_kin"]) <= DEFAULT_MAX_KIN
        for kin in subject["top_kin"]:
            assert kin["corpus_id"] in by_subject
            assert kin["cohort"]
            assert 0.0 <= kin["similarity"] <= 1.0


def test_assemble_edged_corpus_round_trips_with_validator():
    subjects = [
        _subject("S001", cohort="counters"),
        _subject("S002", cohort="listeners"),
    ]
    enriched = assemble_edged_corpus({"schema_version": SCHEMA_VERSION, "subjects": subjects})
    doc = {
        "schema_version": enriched["schema_version"],
        "subjects": enriched["subjects"],
        "edges": enriched["edges"],
    }
    validate_corpus(doc)
    assert validate_semantics(doc) == []


def test_write_edged_corpus_writes_valid_json(tmp_path):
    corpus = {
        "schema_version": SCHEMA_VERSION,
        "subjects": [
            _subject("S001", cohort="counters"),
            _subject("S002", cohort="imaginers"),
        ],
    }
    source_path = tmp_path / "corpus.json"
    source_path.write_text(json.dumps(corpus, indent=2), encoding="utf-8")
    out_path = tmp_path / "edged-corpus.json"
    write_edged_corpus(source_path, out_path)
    payload = json.loads(out_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == SCHEMA_VERSION
    assert len(payload["subjects"]) == 2
    assert len(payload["edges"]) >= 1
    validate_corpus(payload)
    assert validate_semantics(payload) == []


def test_compute_edges_rejects_invalid_threshold():
    with pytest.raises(ValueError, match="threshold"):
        compute_edges([_subject("S001")], threshold=1.5)


def test_compute_edges_rejects_invalid_kin_window():
    with pytest.raises(ValueError, match="min_kin"):
        compute_edges([_subject("S001")], min_kin=0, max_kin=5)


def test_assemble_real_corpus_kin_lists_below_cap():
    real_path = Path("pipeline/corpus/out/v0.4.0/corpus.json")
    if not real_path.exists():
        return
    source = json.loads(real_path.read_text(encoding="utf-8"))
    enriched = assemble_edged_corpus(source)
    for subject in enriched["subjects"]:
        assert 0 <= len(subject["top_kin"]) <= DEFAULT_MAX_KIN
    assert len(enriched["edges"]) >= 1
