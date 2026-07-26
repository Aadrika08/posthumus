"""Corpus schema migrations."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

from pipeline.corpus.validator import SCHEMA_VERSION


def subject_corpus_id(subject: Mapping[str, Any]) -> str:
    return f"{subject['cohort']}/{subject['subject_id']}"


def migrate_to_current(document: Mapping[str, Any]) -> dict[str, Any]:
    """Migrate a v1.0 corpus to the current additive v1.1 contract.

    Old edges are discarded because v1.0 endpoints used non-global subject IDs
    and cannot be mapped safely where cohorts share IDs. The caller must rebuild
    edges from prediction distributions.
    """
    version = str(document.get("schema_version", ""))
    if version == SCHEMA_VERSION:
        return deepcopy(dict(document))
    if version != "1.0.0":
        raise ValueError(f"unsupported corpus schema version: {version!r}")
    migrated = deepcopy(dict(document))
    for subject in migrated.get("subjects", []):
        subject["corpus_id"] = subject_corpus_id(subject)
        subject.pop("top_kin", None)
        letter = subject.get("letter")
        if isinstance(letter, dict):
            letter.setdefault("draft_text", None)
            letter.setdefault("text_sha256", None)
            letter.setdefault("reviewed", letter.get("status") != "generated")
            letter.setdefault(
                "publication_ready",
                letter.get("status") in {"published", "double-read"},
            )
    migrated["edges"] = []
    migrated["schema_version"] = SCHEMA_VERSION
    return migrated


__all__ = ["migrate_to_current", "subject_corpus_id"]
