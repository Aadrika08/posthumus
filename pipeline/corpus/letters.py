"""Merge automatically checked drafts into a sanitized private-preview corpus."""

from __future__ import annotations

import argparse
import csv
import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable, Mapping

from letters.inputs import build_input_packet
from letters.qc import _packet_fact_vocabulary, corpus_similarity_violations
from pipeline.corpus.edges import assemble_edged_corpus
from pipeline.corpus.validator import validate_corpus, validate_semantics


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_preview(
    base_corpus: Mapping[str, Any],
    *,
    generated_root: Path,
    qc_root: Path,
    require_all_generated: bool = True,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Build a preview corpus containing only sanitized generation fields."""
    current = assemble_edged_corpus(base_corpus)
    preview = deepcopy(current)
    queue: list[dict[str, Any]] = []
    errors: list[str] = []
    packet_fact_vocabularies: dict[str, set[str]] = {}
    for subject in preview["subjects"]:
        corpus_id = subject["corpus_id"]
        cohort = subject["cohort"]
        subject_id = subject["subject_id"]
        packet = build_input_packet(subject)
        expected_input_hash = packet["input_hash"]
        packet_fact_vocabularies[corpus_id] = _packet_fact_vocabulary(packet)
        draft_path = generated_root / cohort / f"{subject_id}.json"
        qc_path = qc_root / cohort / f"{subject_id}.json"
        if not draft_path.exists() or not qc_path.exists():
            errors.append(f"{corpus_id}: missing generated draft or QC report")
            continue
        draft = _load_json(draft_path)
        qc = _load_json(qc_path)
        if draft.get("cohort") != cohort or draft.get("subject_id") != subject_id:
            errors.append(f"{corpus_id}: generated draft identity mismatch")
            continue
        if draft.get("input_hash") != expected_input_hash:
            errors.append(f"{corpus_id}: generated draft input hash mismatch")
            continue
        provenance = subject.get("provenance")
        if isinstance(provenance, dict):
            provenance.pop("source_recordings", None)
        if draft.get("text_hash") != qc.get("text_hash"):
            errors.append(f"{corpus_id}: generated/QC hash mismatch")
            continue
        qc_passed = qc.get("passed") is True
        qc_errors = qc.get("errors", [])
        if not qc_passed and (
            not isinstance(qc_errors, list)
            or not qc_errors
            or not all(isinstance(error, str) and error for error in qc_errors)
        ):
            errors.append(f"{corpus_id}: failed QC report has no actionable errors")
            continue
        text = draft.get("letter")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{corpus_id}: generated draft text is empty")
            continue
        subject["letter"] = {
            "status": "generated",
            "draft_text": text,
            "text_sha256": draft["text_hash"],
            "reviewed": False,
            "publication_ready": False,
            "raw_ref": None,
            "curated_text": None,
            "curator": None,
            "qc_result": {
                "passed": qc_passed,
                "word_count": int(qc["word_count"]),
                "errors": list(qc_errors),
                "warnings": list(qc.get("warnings", [])),
            },
            "prompt_version": "v1",
            "model_version": str(draft["model"]),
            "takedown_reason": None,
        }
        queue.append(
            {
                "corpus_id": corpus_id,
                "cohort": cohort,
                "subject_id": subject_id,
                "text_sha256": draft["text_hash"],
                "qc_status": "pass" if qc_passed else "needs-human",
                "review_status": "unreviewed",
                "primary_reviewer": "",
                "secondary_reviewer": "",
                "second_read_required": cohort == "lonely",
            }
        )
    embedded = {
        subject["corpus_id"]: subject["letter"]["draft_text"]
        for subject in preview["subjects"]
        if isinstance(subject.get("letter"), dict)
        and isinstance(subject["letter"].get("draft_text"), str)
    }
    fact_vocabularies = {
        corpus_id: packet_fact_vocabularies[corpus_id]
        for corpus_id in embedded
    }
    similarity = corpus_similarity_violations(
        embedded,
        fact_vocabularies=fact_vocabularies,
    )
    similarity_errors: dict[str, list[str]] = {
        corpus_id: [
            f"similarity:shared exact 12-word span: {phrase}"
            for phrase in phrases
        ]
        for corpus_id, phrases in similarity["exact_twelve_word_reuse"].items()
    }
    for pair in similarity["similar_pairs"]:
        message = (
            "similarity:five-gram Jaccard "
            f"{pair['five_gram_jaccard']} with "
        )
        similarity_errors.setdefault(pair["left"], []).append(
            message + pair["right"]
        )
        similarity_errors.setdefault(pair["right"], []).append(
            message + pair["left"]
        )
    queue_by_id = {row["corpus_id"]: row for row in queue}
    subject_by_id = {
        subject["corpus_id"]: subject
        for subject in preview["subjects"]
        if isinstance(subject.get("letter"), dict)
    }
    for corpus_id, corpus_errors in similarity_errors.items():
        qc_result = subject_by_id[corpus_id]["letter"]["qc_result"]
        qc_result["passed"] = False
        qc_result["errors"].extend(corpus_errors)
        queue_by_id[corpus_id]["qc_status"] = "needs-human"
    if errors and require_all_generated:
        raise ValueError("preview corpus is incomplete: " + "; ".join(errors[:20]))
    validate_corpus(preview)
    semantic_errors = validate_semantics(preview)
    if semantic_errors:
        raise ValueError("preview corpus failed semantics: " + "; ".join(semantic_errors[:20]))
    return preview, queue


REVIEW_COLUMNS = ("review_status", "primary_reviewer", "secondary_reviewer")

#: Letter status once a human has read it. The schema's enum already models the
#: progression `generated -> curated -> double-read -> published`; `published`
#: means actually deployed and is deliberately not set here.
CURATED_STATUS = "curated"
DOUBLE_READ_STATUS = "double-read"


def review_blockers(queue_path: Path, drafts: Mapping[str, str]) -> list[str]:
    """Reasons the recorded review does not yet authorise a publication merge.

    `drafts` maps corpus_id to the draft's current `text_sha256`. Approval is
    bound to an exact text: a row whose hash no longer matches the draft is a
    stale approval for writing that has since changed, and must not unlock
    anything. Returns an empty list when publication is authorised.
    """
    if not queue_path.exists():
        return [f"review queue is missing: {queue_path}"]

    blockers: list[str] = []
    seen: set[str] = set()
    with queue_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            corpus_id = row.get("corpus_id") or "<unknown>"
            seen.add(corpus_id)
            primary = (row.get("primary_reviewer") or "").strip()
            secondary = (row.get("secondary_reviewer") or "").strip()

            if not primary:
                blockers.append(f"{corpus_id}: no primary reviewer")
            if row.get("second_read_required") == "True":
                if not secondary:
                    blockers.append(f"{corpus_id}: second read required but not recorded")
                elif secondary == primary:
                    blockers.append(
                        f"{corpus_id}: second reader must be distinct from the primary"
                    )
            expected = drafts.get(corpus_id)
            if expected is None:
                blockers.append(f"{corpus_id}: reviewed but absent from the corpus")
            elif row.get("text_sha256") != expected:
                blockers.append(
                    f"{corpus_id}: approval is for different text than the current draft"
                )

    for corpus_id in sorted(set(drafts) - seen):
        blockers.append(f"{corpus_id}: no review recorded")
    return blockers


def _existing_review_state(path: Path) -> dict[tuple[str, str], dict[str, str]]:
    """Read review columns already recorded in a queue, keyed by id and hash.

    Human review is the one artifact in this pipeline that a rerun cannot
    reproduce, so a regenerated queue has to carry it forward. The key includes
    `text_sha256` on purpose: a draft whose text changed is a different draft,
    and the project's rule is that any edit invalidates prior QC and review
    evidence. Such a row simply misses the lookup and resets to unreviewed.
    """
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not set(REVIEW_COLUMNS) <= set(reader.fieldnames):
            return {}
        return {
            (row["corpus_id"], row["text_sha256"]): {
                column: (row.get(column) or "") for column in REVIEW_COLUMNS
            }
            for row in reader
            if row.get("corpus_id") and row.get("text_sha256")
        }


def promote_to_publication(corpus: dict[str, Any], queue_path: Path) -> dict[str, Any]:
    """Record the completed human review on an already-built preview corpus.

    Only two fields move. The draft text and its hash are untouched, because
    the review and the QC evidence are both bound to that exact hash.

    `publication_ready` is set only where the automated checks also passed. A
    reader approving a flagged draft records that a human read it; it does not
    clear writing the project's own policy says cannot advance as written.
    """
    second_read = {}
    with queue_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            second_read[row["corpus_id"]] = row.get("second_read_required") == "True"

    for subject in corpus["subjects"]:
        letter = subject.get("letter")
        if not isinstance(letter, dict):
            continue
        letter["status"] = (
            DOUBLE_READ_STATUS if second_read.get(subject["corpus_id"]) else CURATED_STATUS
        )
        letter["reviewed"] = True
        letter["publication_ready"] = letter.get("qc_result", {}).get("passed") is True
    return corpus


def write_review_queue(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "corpus_id",
        "cohort",
        "subject_id",
        "text_sha256",
        "qc_status",
        "review_status",
        "primary_reviewer",
        "secondary_reviewer",
        "second_read_required",
    ]
    carried = _existing_review_state(path)
    for row in rows:
        recorded = carried.get((row["corpus_id"], row["text_sha256"]))
        if recorded:
            row.update(recorded)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: row["corpus_id"]))


def write_preview(
    *,
    base_path: Path,
    generated_root: Path,
    qc_root: Path,
    output_path: Path,
    queue_path: Path,
    require_all_generated: bool,
    publication: bool = False,
) -> dict[str, Any]:
    preview, queue = build_preview(
        _load_json(base_path),
        generated_root=generated_root,
        qc_root=qc_root,
        require_all_generated=require_all_generated,
    )
    if publication:
        drafts = {
            subject["corpus_id"]: subject["letter"]["text_sha256"]
            for subject in preview["subjects"]
            if isinstance(subject.get("letter"), dict)
        }
        blockers = review_blockers(queue_path, drafts)
        if blockers:
            raise SystemExit(
                "publication merge is locked; the recorded review does not "
                "authorise it:\n  " + "\n  ".join(blockers[:20])
            )
        preview = promote_to_publication(preview, queue_path)
        validate_corpus(preview)
        semantic_errors = validate_semantics(preview)
        if semantic_errors:
            raise SystemExit(
                "publication corpus failed semantics: " + "; ".join(semantic_errors[:20])
            )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(preview, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_review_queue(queue, queue_path)
    return preview


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode",
        choices=("private-preview", "publication"),
        default="private-preview",
    )
    parser.add_argument(
        "--base",
        type=Path,
        default=Path("pipeline/corpus/out/v0.4.0/edged-corpus.json"),
    )
    parser.add_argument("--generated-root", type=Path, default=Path("letters/generated"))
    parser.add_argument("--qc-root", type=Path, default=Path("letters/qc-results"))
    parser.add_argument("--output", type=Path, default=Path("web/public/corpus.json"))
    parser.add_argument(
        "--queue",
        type=Path,
        default=Path("letters/review/queue.csv"),
    )
    parser.add_argument("--require-all-generated", action="store_true")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    publication = args.mode == "publication"
    preview = write_preview(
        base_path=args.base,
        generated_root=args.generated_root,
        qc_root=args.qc_root,
        output_path=args.output,
        queue_path=args.queue,
        require_all_generated=args.require_all_generated,
        publication=publication,
    )
    if publication:
        letters = [s["letter"] for s in preview["subjects"] if isinstance(s.get("letter"), dict)]
        cleared = sum(1 for letter in letters if letter["publication_ready"])
        print(
            f"publication: subjects={len(preview['subjects'])} "
            f"reviewed={sum(1 for letter in letters if letter['reviewed'])} "
            f"cleared={cleared} held={len(letters) - cleared} "
            f"edges={len(preview['edges'])}"
        )
        return 0
    print(
        f"private preview: subjects={len(preview['subjects'])} "
        f"letters={sum('letter' in subject for subject in preview['subjects'])} "
        f"edges={len(preview['edges'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
