"""v0.5 constellation edges and per-subject kin lists.

Implements the deterministic edge policy recorded in
``docs/releases/v0.4.0-edge-policy.md``: cosine similarity on the locked
nine-dimensional distribution, ``threshold >= 0.85``, at most five kin
per subject, ``edge_id = "{low}--{high}"`` from lexically sorted global
corpus IDs, no self-edges, all-zero / fully uniform subjects skipped with
a deterministic order, cross-cohort edges preserved on ties.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from pipeline.corpus.validator import (
    EMOTION_ORDER,
    SCHEMA_VERSION,
    validate_corpus,
    validate_semantics,
)
from pipeline.corpus.migrate import migrate_to_current, subject_corpus_id

DEFAULT_THRESHOLD = 0.85
DEFAULT_MIN_KIN = 3
DEFAULT_MAX_KIN = 5


def _cohort_priority_tie_break(
    left_id: str,
    right_id: str,
    cohort_by_subject: Mapping[str, str],
) -> int:
    """Prefer cross-cohort edges when similarity ties (artistic device)."""
    left_cohort = cohort_by_subject.get(left_id)
    right_cohort = cohort_by_subject.get(right_id)
    if left_cohort is None or right_cohort is None:
        return -1 if left_id < right_id else (1 if left_id > right_id else 0)
    if left_cohort == right_cohort:
        return -1 if left_id < right_id else (1 if left_id > right_id else 0)
    return 0


def _distribution_array(
    distribution: Mapping[str, float],
) -> np.ndarray:
    values = np.asarray([float(distribution[emotion]) for emotion in EMOTION_ORDER])
    if not np.isfinite(values).all():
        raise ValueError("non-finite probability detected in distribution")
    if (values < 0).any():
        raise ValueError("distribution contains negative probabilities")
    total = float(values.sum())
    if total <= 0:
        return values
    return values / total


def _is_degenerate(distribution: Mapping[str, float]) -> bool:
    values = [float(distribution[emotion]) for emotion in EMOTION_ORDER]
    if not all(value == 0.0 for value in values):
        return False
    return True


def _is_uniform(distribution: Mapping[str, float], atol: float = 1e-9) -> bool:
    values = [float(distribution[emotion]) for emotion in EMOTION_ORDER]
    target = sum(values) / len(values)
    return all(abs(value - target) <= atol for value in values) and target > 0


def _candidate_pairs(
    subjects: Iterable[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    candidates: list[dict[str, Any]] = []
    cohort_by_subject: dict[str, str] = {}
    for subject in subjects:
        corpus_id = str(subject.get("corpus_id") or subject_corpus_id(subject))
        cohort_by_subject[corpus_id] = str(subject["cohort"])
        distribution = subject.get("prediction", {}).get("distribution")
        if distribution is None:
            continue
        if _is_degenerate(distribution) or _is_uniform(distribution):
            continue
        candidates.append(
            {
                "corpus_id": corpus_id,
                "cohort": str(subject["cohort"]),
                "vector": _distribution_array(distribution),
            }
        )
    return candidates, cohort_by_subject


def _pair_similarity(left: np.ndarray, right: np.ndarray) -> float:
    norm_left = float(np.linalg.norm(left))
    norm_right = float(np.linalg.norm(right))
    if norm_left <= 0 or norm_right <= 0:
        return 0.0
    return float(np.dot(left, right) / (norm_left * norm_right))


def compute_edges(
    subjects: Iterable[Mapping[str, Any]],
    *,
    threshold: float = DEFAULT_THRESHOLD,
    min_kin: int = DEFAULT_MIN_KIN,
    max_kin: int = DEFAULT_MAX_KIN,
) -> list[dict[str, Any]]:
    """Compute the union of each subject's five strongest eligible edges.

    Returns a deterministic, schema-valid list of edge dicts whose
    ``edge_id`` is the lexically-sorted global endpoint pair joined by
    ``--``. A subject may have fewer than ``min_kin`` threshold-clearing
    candidates; the function never invents an edge to satisfy a quota.
    """
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be within [0, 1]")
    if min_kin < 1 or max_kin < min_kin:
        raise ValueError("min_kin must be >= 1 and max_kin >= min_kin")

    candidates, cohort_by_subject = _candidate_pairs(subjects)
    ordered_ids = [item["corpus_id"] for item in candidates]
    if not ordered_ids:
        return []

    edges_by_id: dict[str, dict[str, Any]] = {}
    for left in candidates:
        scores: list[tuple[float, str]] = []
        for right in candidates:
            if left["corpus_id"] == right["corpus_id"]:
                continue
            similarity = _pair_similarity(left["vector"], right["vector"])
            if similarity < threshold:
                continue
            scores.append((similarity, right["corpus_id"]))
        scores.sort(
            key=lambda item: (
                -item[0],
                _cohort_priority_tie_break(
                    left["corpus_id"],
                    item[1],
                    cohort_by_subject,
                ),
                item[1],
            ),
        )
        if not scores:
            continue
        kept = scores[:max_kin]
        for similarity, right_id in kept:
            low_id, high_id = sorted((left["corpus_id"], right_id))
            edge_id = f"{low_id}--{high_id}"
            edge = {
                "source": low_id,
                "target": high_id,
                "similarity": round(similarity, 6),
                "edge_id": edge_id,
            }
            edges_by_id[edge_id] = edge

    return sorted(edges_by_id.values(), key=lambda edge: edge["edge_id"])


@dataclass(frozen=True)
class KinSummary:
    subject_id: str
    top_kin: tuple[dict[str, Any], ...]


def _attach_kin(
    subjects: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_subject: dict[str, list[dict[str, Any]]] = {
        subject["corpus_id"]: [] for subject in subjects
    }
    for edge in edges:
        by_subject[edge["source"]].append(edge)
        by_subject[edge["target"]].append(edge)

    cohort_by_subject = {
        subject["corpus_id"]: subject["cohort"] for subject in subjects
    }
    display_id_by_corpus_id = {
        subject["corpus_id"]: subject["subject_id"] for subject in subjects
    }
    enriched: list[dict[str, Any]] = []
    for subject in subjects:
        sid = subject["corpus_id"]
        ranked: list[tuple[float, str]] = []
        for edge in by_subject[sid]:
            other = edge["target"] if edge["source"] == sid else edge["source"]
            ranked.append((float(edge["similarity"]), other))
        ranked.sort(
            key=lambda item: (
                -item[0],
                _cohort_priority_tie_break(sid, item[1], cohort_by_subject),
                item[1],
            ),
        )
        top_kin = [
            {
                "corpus_id": other,
                "subject_id": display_id_by_corpus_id[other],
                "cohort": cohort_by_subject[other],
                "similarity": round(score, 6),
            }
            for score, other in ranked[:DEFAULT_MAX_KIN]
        ]
        new_subject = dict(subject)
        new_subject["top_kin"] = top_kin
        enriched.append(new_subject)
    return enriched


def assemble_edged_corpus(
    corpus: Mapping[str, Any],
    *,
    threshold: float = DEFAULT_THRESHOLD,
    min_kin: int = DEFAULT_MIN_KIN,
    max_kin: int = DEFAULT_MAX_KIN,
) -> dict[str, Any]:
    """Compute edges for an existing corpus and return the schema-valid doc."""
    current = migrate_to_current(corpus)
    subjects = list(current.get("subjects", []))
    edges = compute_edges(
        subjects,
        threshold=threshold,
        min_kin=min_kin,
        max_kin=max_kin,
    )
    enriched_subjects = _attach_kin(subjects, edges)
    enriched: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "subjects": enriched_subjects,
        "edges": edges,
    }
    validate_corpus(enriched)
    semantic_errors = validate_semantics(enriched)
    if semantic_errors:
        raise ValueError(
            "edged corpus failed semantic validation: " + "; ".join(semantic_errors),
        )
    return enriched


def write_edged_corpus(
    corpus_path: Path,
    output_path: Path,
    *,
    threshold: float = DEFAULT_THRESHOLD,
    min_kin: int = DEFAULT_MIN_KIN,
    max_kin: int = DEFAULT_MAX_KIN,
) -> dict[str, Any]:
    """Read a corpus JSON, add edges + kin lists, write schema-valid copy."""
    source = json.loads(Path(corpus_path).read_text(encoding="utf-8"))
    edged = assemble_edged_corpus(
        source,
        threshold=threshold,
        min_kin=min_kin,
        max_kin=max_kin,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(edged, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return edged


__all__ = [
    "DEFAULT_MAX_KIN",
    "DEFAULT_MIN_KIN",
    "DEFAULT_THRESHOLD",
    "KinSummary",
    "assemble_edged_corpus",
    "compute_edges",
    "write_edged_corpus",
]
