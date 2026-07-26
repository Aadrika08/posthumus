"""Deterministic, conservative checks for generated letter drafts."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Iterable, Mapping

from letters.inputs import sha256_text
MIN_WORDS = 150
MAX_WORDS = 220

_WORD_RE = re.compile(r"\b[\w’'-]+\b", re.UNICODE)
_NUMBER_RE = re.compile(r"(?<![\w-])\d+(?:\.\d+)?%?")
_INTERNAL_STATE_RE = re.compile(
    r"\b(feel|feels|felt|feeling|wanted|wants|remembered|remembers|"
    r"believed|believes|hoped|hopes|knew|knows|was lonely|were lonely)\b",
    re.IGNORECASE,
)
_HEDGE_RE = re.compile(
    r"\b(perhaps|maybe|might|may|could|whether|"
    r"cannot (?:know|tell|infer|establish|say|show|reveal|disclose|"
    r"conclude|confirm|determine)|"
    r"can't (?:know|tell|infer|say|show|reveal)|(?:does|did) not|"
    r"do not know|don't know|model (?:believes|guesses|suggests)|"
    r"guess(?:ed|es|ing)?|should not pretend|refuse to pretend|not a feeling|"
    r"not (?:a )?verified (?:account|claim|description)|"
    r"cannot recover|not a window|do not open|far from|is not|it is possible|"
    r"as if|seems?|appears?|"
    r"not access|not evidence|not proof|not because)\b",
    re.IGNORECASE,
)
_BANNED_RE = re.compile(
    r"\b(diagnos(?:is|ed)|your (?:mother|father|wife|husband|children|family)|"
    r"your hometown|you succeeded|you failed|you were ashamed|"
    r"you are depressed|you were depressed|waveforms?|"
    r"(?:better|above) than (?:a )?coin|graduate student|headphones?|"
    r"childhood|kitchen|moods? they could not name)\b",
    re.IGNORECASE,
)
_ABSOLUTE_BANNED_RE = re.compile(r"\bwaveforms?\b", re.IGNORECASE)
_EPOCH_CLAIM_RE = re.compile(
    r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|"
    r"twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|"
    r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)"
    r"(?:[\s-]+(?:and|one|two|three|four|five|six|seven|eight|nine|ten|"
    r"eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|"
    r"nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"hundred|thousand)){0,5}[\s-]+(?:short[\s-]+)?(?:windows?|epochs?)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class QCReport:
    subject_id: str
    text_hash: str
    word_count: int
    passed: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalized_words(text: str) -> list[str]:
    return [word.casefold() for word in _WORD_RE.findall(text)]


def _fact_paths(packet: Mapping[str, Any]) -> set[str]:
    paths: set[str] = set()

    def visit(value: Any, prefix: str) -> None:
        if isinstance(value, Mapping):
            for key, child in value.items():
                child_prefix = f"{prefix}.{key}" if prefix else str(key)
                paths.add(child_prefix)
                visit(child, child_prefix)
            return
        paths.add(prefix)

    visit(packet.get("facts", {}), "facts")
    return paths


def validate_fact_claims(
    claimed_fact_ids: Any,
    packet: Mapping[str, Any],
) -> tuple[list[str], list[str], list[str]]:
    """Normalize model fact claims and return known, unknown, and QC errors."""
    if isinstance(claimed_fact_ids, str):
        raw_items = [claimed_fact_ids]
    elif isinstance(claimed_fact_ids, list):
        raw_items = [item for item in claimed_fact_ids if isinstance(item, str)]
    else:
        raw_items = []
    split_items = [
        part.strip()
        for item in raw_items
        for part in re.split(r"\s*[,;|]\s*", item)
        if part.strip()
    ]
    normalized = [
        item if item.startswith("facts.") else f"facts.{item.removeprefix('facts.')}"
        for item in split_items
    ]
    normalized = [
        item
        for item in normalized
        if not item.startswith(("facts.contract.", "facts.variation."))
        and item
        not in {
            "facts.cadence",
            "facts.opening_mode",
            "facts.structure_mode",
        }
    ]
    known_paths = _fact_paths(packet)
    known = sorted(set(normalized) & known_paths)
    unknown = sorted(set(normalized) - known_paths)
    errors: list[str] = []
    if not known:
        errors.append("provenance:no known packet fact IDs were claimed")
    if unknown:
        errors.append(
            "provenance:unknown fact IDs "
            + ", ".join(unknown[:8])
            + (" ..." if len(unknown) > 8 else "")
        )
    return known, unknown, errors


def _allowed_number_strings(packet: Mapping[str, Any]) -> set[str]:
    allowed: set[str] = set()

    def visit(value: Any) -> None:
        if isinstance(value, bool) or value is None:
            return
        if isinstance(value, int):
            allowed.add(str(value))
            return
        if isinstance(value, float):
            allowed.add(str(value))
            allowed.add(f"{value:.6f}".rstrip("0").rstrip("."))
            allowed.add(f"{value:.3f}")
            allowed.add(f"{value:.2f}")
            allowed.add(f"{value * 100:.1f}%")
            return
        if isinstance(value, str):
            allowed.update(_NUMBER_RE.findall(value))
            return
        if isinstance(value, Mapping):
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(packet.get("facts", {}))
    return allowed


def check_letter(
    *,
    subject_id: str,
    text: str,
    packet: Mapping[str, Any],
    min_words: int = MIN_WORDS,
    max_words: int = MAX_WORDS,
) -> QCReport:
    """Run deterministic pre-review checks on one draft."""
    errors: list[str] = []
    warnings: list[str] = []
    words = normalized_words(text)
    if not min_words <= len(words) <= max_words:
        errors.append(f"word_count:{len(words)} not in [{min_words},{max_words}]")

    stripped = text.rstrip()
    if not stripped.endswith(subject_id):
        errors.append("ending:letter must end with the exact subject_id")

    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
        if _BANNED_RE.search(sentence) and not re.search(
            r"\b(no|nothing|without|not|never|wasn't|weren't|isn't|aren't|"
            r"cannot|can't|don't|doesn't|does not|did not|neither)\b",
            sentence,
            re.IGNORECASE,
        ):
            errors.append("biography:banned unsupported claim pattern")
            break
    if _ABSOLUTE_BANNED_RE.search(text):
        errors.append("scope:waveform material must not be mentioned")

    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    for index, sentence in enumerate(sentences, start=1):
        attributes_to_subject = re.search(
            r"\b(you|your|participant|subject)\b",
            sentence,
            re.IGNORECASE,
        )
        if (
            attributes_to_subject
            and _INTERNAL_STATE_RE.search(sentence)
            and not _HEDGE_RE.search(sentence)
        ):
            errors.append(f"hedge:sentence {index} attributes internal state without uncertainty")

    allowed_numbers = _allowed_number_strings(packet)
    numeric_claims = _NUMBER_RE.findall(text)
    for number in numeric_claims:
        if number not in allowed_numbers:
            errors.append(f"fact:number {number!r} is not in the subject packet")
    if len(numeric_claims) > 4:
        errors.append("shape:letter contains more than four numeric claims")
    if _EPOCH_CLAIM_RE.search(text):
        errors.append("fact:letter must not enumerate model windows or epochs")

    emotion_like = {
        "happy",
        "happiness",
        "bored",
        "calm",
        "distracted",
        "irritated",
        "patient",
        "shame",
        "loneliness",
        "lonely",
        "depression",
        "depressed",
    }
    found = emotion_like.intersection(words)
    for label in tuple(found):
        explicitly_retracted = re.search(
            rf"\b(?:first instinct|initial impulse)\b[^.!?]*\b{label}\b"
            r"[^.!?]*[.!?]\s*(?:it|that)\s+is\s+not\b",
            text,
            re.IGNORECASE,
        )
        occurrences = [
            sentence
            for sentence in sentences
            if re.search(rf"\b{label}\b", sentence, re.IGNORECASE)
        ]
        if explicitly_retracted or (occurrences and all(
            re.search(
                r"\b(no|not|never|cannot|can't|does not|did not|isn't|wasn't)\b",
                sentence,
                re.IGNORECASE,
            )
            for sentence in occurrences
        )):
            found.remove(label)
    for label in ("lonely", "loneliness"):
        if label not in found:
            continue
        occurrences = [
            sentence
            for sentence in sentences
            if re.search(rf"\b{label}\b", sentence, re.IGNORECASE)
        ]
        if occurrences and all(
            re.search(
                r"\b(dataset|cohort|title|label|archive|not|no|cannot|does not)\b"
                r"|Loneliness EEG",
                sentence,
                re.IGNORECASE,
            )
            for sentence in occurrences
        ):
            found.remove(label)
    if found:
        errors.append(f"emotion:unsupported labels {sorted(found)}")

    if subject_id.casefold() not in {word.casefold() for word in words}:
        warnings.append("address:subject_id appears only in punctuation or is missing")

    return QCReport(
        subject_id=subject_id,
        text_hash=sha256_text(text),
        word_count=len(words),
        passed=not errors,
        errors=tuple(errors),
        warnings=tuple(warnings),
    )


def shared_ngram_violations(
    drafts: Mapping[str, str],
    *,
    n: int = 12,
    fact_vocabularies: Mapping[str, set[str]] | None = None,
) -> dict[str, list[str]]:
    """Return exact normalized n-grams shared by more than one draft."""
    owners: dict[tuple[str, ...], set[str]] = {}
    for subject_id, text in drafts.items():
        words = normalized_words(text)
        for index in range(max(0, len(words) - n + 1)):
            ngram = tuple(words[index : index + n])
            owners.setdefault(ngram, set()).add(subject_id)
    violations: dict[str, list[str]] = {}
    for ngram, subject_ids in owners.items():
        if len(subject_ids) < 2:
            continue
        if fact_vocabularies and all(
            sum(word in fact_vocabularies.get(subject_id, set()) for word in ngram)
            / len(ngram)
            >= 2 / 3
            for subject_id in subject_ids
        ):
            continue
        phrase = " ".join(ngram)
        for subject_id in subject_ids:
            violations.setdefault(subject_id, []).append(phrase)
    return {key: sorted(value) for key, value in sorted(violations.items())}


def corpus_similarity_violations(
    drafts: Mapping[str, str],
    *,
    jaccard_threshold: float = 0.18,
    fact_vocabularies: Mapping[str, set[str]] | None = None,
) -> dict[str, Any]:
    """Find exact 12-word reuse and unusually similar five-gram sets."""
    exact = shared_ngram_violations(
        drafts,
        n=12,
        fact_vocabularies=fact_vocabularies,
    )
    five_grams: dict[str, set[tuple[str, ...]]] = {}
    for corpus_id, text in drafts.items():
        words = normalized_words(text)
        five_grams[corpus_id] = {
            tuple(words[index : index + 5])
            for index in range(max(0, len(words) - 4))
        }
    similar_pairs: list[dict[str, Any]] = []
    ordered = sorted(five_grams)
    for index, left_id in enumerate(ordered):
        left = five_grams[left_id]
        for right_id in ordered[index + 1 :]:
            right = five_grams[right_id]
            union = left | right
            score = len(left & right) / len(union) if union else 0.0
            if score > jaccard_threshold:
                similar_pairs.append(
                    {
                        "left": left_id,
                        "right": right_id,
                        "five_gram_jaccard": round(score, 6),
                    }
                )
    return {
        "exact_twelve_word_reuse": exact,
        "similar_pairs": similar_pairs,
        "jaccard_threshold": jaccard_threshold,
        "passed": not exact and not similar_pairs,
    }


def audit_generated(
    generated_dir: Path,
    inputs_dir: Path,
    report_dir: Path,
) -> dict[str, QCReport]:
    """Audit generated JSON drafts and persist one report per subject."""
    reports: dict[str, QCReport] = {}
    for draft_path in sorted(generated_dir.glob("*/*.json")):
        draft = json.loads(draft_path.read_text(encoding="utf-8"))
        subject_id = str(draft["subject_id"])
        if draft_path.stem != subject_id:
            raise ValueError(
                f"{draft_path}: filename does not match subject_id {subject_id!r}"
            )
        cohort = draft_path.parent.name
        packet_path = inputs_dir / cohort / f"{subject_id}.json"
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
        report = check_letter(
            subject_id=subject_id,
            text=str(draft["letter"]),
            packet=packet,
        )
        if draft.get("input_hash") != packet.get("input_hash"):
            report = replace(
                report,
                passed=False,
                errors=tuple(report.errors)
                + ("provenance:generated draft input_hash does not match packet",),
            )
        claimed = list(draft.get("used_fact_ids", [])) + list(
            draft.get("unknown_used_fact_ids", [])
        )
        _, _, claim_errors = validate_fact_claims(claimed, packet)
        if claim_errors:
            report = replace(
                report,
                passed=False,
                errors=tuple(report.errors) + tuple(claim_errors),
            )
        target = report_dir / cohort / f"{subject_id}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(report.as_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        reports[f"{cohort}/{subject_id}"] = report
    return reports


def _packet_fact_vocabulary(packet: Mapping[str, Any]) -> set[str]:
    words: set[str] = set()

    def visit(value: Any) -> None:
        if isinstance(value, Mapping):
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)
        elif value is not None and not isinstance(value, bool):
            words.update(normalized_words(str(value)))

    visit(packet.get("facts", {}))
    return words


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated-dir", type=Path, default=Path("letters/generated"))
    parser.add_argument("--inputs-dir", type=Path, default=Path("letters/inputs"))
    parser.add_argument("--report-dir", type=Path, default=Path("letters/qc-results"))
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    reports = audit_generated(args.generated_dir, args.inputs_dir, args.report_dir)
    failures = [report for report in reports.values() if not report.passed]
    drafts = {
        f"{path.parent.name}/{payload['subject_id']}": str(payload["letter"])
        for path in sorted(args.generated_dir.glob("*/*.json"))
        for payload in [json.loads(path.read_text(encoding="utf-8"))]
    }
    fact_vocabularies = {
        corpus_id: _packet_fact_vocabulary(
            json.loads(
                (
                    args.inputs_dir
                    / corpus_id.split("/", 1)[0]
                    / f"{corpus_id.split('/', 1)[1]}.json"
                ).read_text(encoding="utf-8")
            )
        )
        for corpus_id in drafts
    }
    similarity = corpus_similarity_violations(
        drafts,
        fact_vocabularies=fact_vocabularies,
    )
    similarity_path = args.report_dir / "corpus-similarity.json"
    similarity_path.parent.mkdir(parents=True, exist_ok=True)
    similarity_path.write_text(
        json.dumps(similarity, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"audited={len(reports)} passed={len(reports) - len(failures)} "
        f"failed={len(failures)} similarity_passed={similarity['passed']}"
    )
    return 1 if failures or not similarity["passed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
