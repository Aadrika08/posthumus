"""Assemble a schema-valid corpus JSON from v0.4 projection prediction artifacts."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pipeline.corpus.validator import SCHEMA_VERSION, validate_corpus, validate_semantics
from pipeline.inference.diagnostics import load_prediction_artifact
from pipeline.metadata.extract import (
    DATASET_NICKS,
    PROJECTION_DATASETS,
    aggregate_subject,
    citation_for,
    cohort_metadata,
    load_cohort_metadata,
    subject_dict,
    subject_id_for_recording,
)

MODEL_VERSION = "v0.3.0"


@dataclass(frozen=True)
class AssembleReport:
    corpus_path: Path
    subject_count: int
    cohort_counts: dict[str, int]
    prediction_record_count: int
    schema_valid: bool
    semantic_errors: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "corpus_path": str(self.corpus_path),
            "subject_count": int(self.subject_count),
            "cohort_counts": dict(self.cohort_counts),
            "prediction_record_count": int(self.prediction_record_count),
            "schema_valid": bool(self.schema_valid),
            "semantic_errors": list(self.semantic_errors),
        }


def _group_by_subject(records: Iterable[Mapping[str, Any]]) -> dict[str, list[Mapping[str, Any]]]:
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for record in records:
        cohort = str(record["dataset_id"])
        subject_id = subject_id_for_recording(cohort, str(record["recording_id"]))
        grouped.setdefault(subject_id, []).append(record)
    return grouped


def _cohort_record_groups(
    cohort: str,
    records: Iterable[Mapping[str, Any]],
) -> dict[str, list[Mapping[str, Any]]]:
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for record in records:
        if str(record["dataset_id"]) != cohort:
            raise ValueError(
                f"artifact mix: expected cohort {cohort!r}, got {record['dataset_id']!r}"
            )
        subject_id = subject_id_for_recording(cohort, str(record["recording_id"]))
        grouped.setdefault(subject_id, []).append(record)
    return grouped


def _cohort_meta(
    project_root: Path,
    cohort: str,
) -> Any:
    metas = load_cohort_metadata(project_root=project_root)
    if cohort not in metas:
        raise ValueError(
            f"{cohort!r} is not a v0.4-eligible projection cohort; "
            f"expected one of {list(DATASET_NICKS)}"
        )
    return metas[cohort]


def write_corpus(
    *,
    prediction_artifacts: Iterable[Path],
    project_root: Path,
    output_path: Path,
) -> AssembleReport:
    """Build a single corpus JSON from one prediction artifact per cohort."""
    prediction_record_count = 0
    grouped_records: dict[str, list[Mapping[str, Any]]] = {}
    for path in prediction_artifacts:
        cohort, records = load_prediction_artifact(path)
        grouped_records[cohort] = list(records)
        prediction_record_count += len(records)
    subjects: list[dict[str, Any]] = []
    cohort_counts: dict[str, int] = {}
    for cohort in PROJECTION_DATASETS:
        if cohort not in grouped_records:
            continue
        meta = _cohort_meta(project_root, cohort)
        by_subject = _cohort_record_groups(cohort, grouped_records[cohort])
        for subject_id in sorted(by_subject):
            subject_records = by_subject[subject_id]
            profile = aggregate_subject(
                subject_id=subject_id,
                cohort=cohort,
                predictions=(record["prediction"] for record in subject_records),
                source_recordings=[
                    str(record["recording_id"]) for record in subject_records
                ],
                source_durations_seconds=[
                    float(record["source_duration_seconds"])
                    for record in subject_records
                ],
            )
            subject = subject_dict(
                profile,
                meta,
                citation=citation_for(cohort),
            )
            subjects.append(subject)
        cohort_counts[cohort] = len(by_subject)
    corpus_doc = {
        "schema_version": SCHEMA_VERSION,
        "subjects": subjects,
        "edges": [],
    }
    validate_corpus(corpus_doc)
    semantic_errors = validate_semantics(corpus_doc)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(corpus_doc, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return AssembleReport(
        corpus_path=output_path,
        subject_count=len(subjects),
        cohort_counts=cohort_counts,
        prediction_record_count=prediction_record_count,
        schema_valid=not semantic_errors,
        semantic_errors=tuple(semantic_errors),
    )


def load_prediction_artifacts(artifact_root: Path) -> list[Path]:
    """Find all v0.4 prediction artifacts under a directory."""
    return sorted(Path(artifact_root).glob("*-predictions.json"))


__all__ = [
    "AssembleReport",
    "MODEL_VERSION",
    "cohort_metadata",
    "load_prediction_artifacts",
    "write_corpus",
]
