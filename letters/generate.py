"""Generate resumable, automatically checked draft letters through OpenCode."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

from letters.inputs import (
    PROMPT_VERSION,
    VOICE_VERSION,
    sha256_text,
    write_input_packets,
)
from letters.opencode import OpenCodeResult, run_opencode
from letters.qc import QCReport, check_letter, validate_fact_claims

DEFAULT_MODEL = "minimax/MiniMax-M3"
# Three single-worker lanes may reserve calls at the same time. Stopping new
# calls at 528 leaves a two-call race margin under the sprint ceiling of 530.
DEFAULT_SUCCESSFUL_CALL_LIMIT = 528
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CORPUS = REPO_ROOT / "pipeline/corpus/out/v0.4.0/edged-corpus.json"
MANIFEST_LOCK = threading.Lock()


class CallBudgetExhausted(RuntimeError):
    """Raised before a provider call would cross the sprint call ceiling."""


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _versions(cohort: str) -> dict[str, str]:
    paths = [
        REPO_ROOT / "letters/editorial-standard.md",
        REPO_ROOT / "letters/prompts/v1.md",
        REPO_ROOT / "letters/voices/base.md",
        REPO_ROOT / f"letters/voices/{cohort}.md",
    ]
    return {
        "prompt_version": PROMPT_VERSION,
        "voice_version": VOICE_VERSION,
        "prompt_hash": sha256_text("\n".join(_read_text(path) for path in paths)),
    }


def _append_manifest(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
    with MANIFEST_LOCK:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())


def _successful_call_count(path: Path) -> int:
    if not path.exists():
        return 0
    count = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            # Another append-only writer may still be completing its final line.
            continue
        if record.get("session_id"):
            count += 1
    return count


def _assert_call_budget(path: Path, limit: int) -> None:
    used = _successful_call_count(path)
    if used >= limit:
        raise CallBudgetExhausted(
            f"successful OpenCode call budget exhausted ({used}/{limit}; "
            "hard sprint ceiling 530)"
        )


def _validate_response(response: dict[str, Any], subject_id: str) -> tuple[str, list[str]]:
    if response.get("subject_id") != subject_id:
        raise ValueError(
            f"response subject_id {response.get('subject_id')!r} does not match {subject_id!r}"
        )
    letter = response.get("letter")
    used_fact_ids = response.get("used_fact_ids", response.get("used_facts", []))
    if not isinstance(letter, str) or not letter.strip():
        raise ValueError("response letter must be a non-empty string")
    if isinstance(used_fact_ids, str):
        used_fact_ids = [used_fact_ids]
    elif isinstance(used_fact_ids, dict):
        used_fact_ids = [str(key) for key in used_fact_ids]
    if not isinstance(used_fact_ids, list):
        used_fact_ids = []
    used_fact_ids = [item for item in used_fact_ids if isinstance(item, str)]
    return letter.strip(), used_fact_ids


def _message(*, repair_errors: Iterable[str] = ()) -> str:
    base = (
        "Generate one draft from the attached subject packet. Follow the attached editorial "
        "standard, base voice, cohort voice, and prompt contract. Use only packet facts. "
        "Do not use tools or write files. Return exactly one JSON object with subject_id, "
        "letter, and used_fact_ids; no markdown."
    )
    errors = list(repair_errors)
    if not errors:
        return base
    return (
        base
        + " This is a targeted repair. Keep the revised letter between 170 and 200 "
        "words. Do not enumerate windows or epochs. Do not use calm, bored, distracted, "
        "irritated, patient, shame, loneliness, depressed, or any emotion outside the "
        "packet's locked labels. Use no more than three numeric claims. Mention the "
        "subject ID only as the exact final signature. Return used_fact_ids as a JSON "
        "array of separate, exact facts.* paths. Correct these deterministic QC failures: "
        + "; ".join(errors)
    )


def _attachments(packet_path: Path, cohort: str) -> list[Path]:
    return [
        packet_path,
        REPO_ROOT / "letters/editorial-standard.md",
        REPO_ROOT / "letters/prompts/v1.md",
        REPO_ROOT / "letters/voices/base.md",
        REPO_ROOT / f"letters/voices/{cohort}.md",
    ]


def generate_one(
    packet_path: Path,
    *,
    model: str,
    output_root: Path,
    qc_root: Path,
    event_root: Path,
    manifest_path: Path,
    timeout_seconds: int,
    transport_retries: int,
    repair_once: bool,
    auto_approve: bool,
    force: bool,
    delay_seconds: float,
    initial_guidance: tuple[str, ...] = (),
    successful_call_limit: int = DEFAULT_SUCCESSFUL_CALL_LIMIT,
) -> str:
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    facts = packet["facts"]
    subject_id = str(facts["subject_id"])
    cohort = str(facts["cohort"])
    subject_key = f"{cohort}/{subject_id}"
    versions = _versions(cohort)
    output_path = output_root / cohort / f"{subject_id}.json"
    qc_path = qc_root / cohort / f"{subject_id}.json"

    if not force and output_path.exists() and qc_path.exists():
        existing = json.loads(output_path.read_text(encoding="utf-8"))
        existing_qc = json.loads(qc_path.read_text(encoding="utf-8"))
        if (
            existing.get("input_hash") == packet["input_hash"]
            and existing.get("model") == model
            and existing.get("prompt_hash") == versions["prompt_hash"]
            and existing_qc.get("passed") is True
        ):
            return f"{subject_key}:skipped"

    last_error: Exception | None = None
    result: OpenCodeResult | None = None
    for transport_attempt in range(transport_retries + 1):
        try:
            if delay_seconds:
                time.sleep(delay_seconds)
            _assert_call_budget(manifest_path, successful_call_limit)
            request_message = _message(repair_errors=initial_guidance)
            result = run_opencode(
                model=model,
                title=f"letters-v1-{cohort}-{subject_id}",
                attachments=_attachments(packet_path, cohort),
                message=request_message,
                cwd=REPO_ROOT,
                timeout_seconds=timeout_seconds,
                auto_approve=auto_approve,
            )
            break
        except CallBudgetExhausted:
            raise
        except (RuntimeError, subprocess.TimeoutExpired, ValueError) as exc:
            last_error = exc
            _append_manifest(
                manifest_path,
                {
                    "subject_key": subject_key,
                    "input_hash": packet["input_hash"],
                    "request_hash": sha256_text(
                        _message(repair_errors=initial_guidance)
                    ),
                    "model": model,
                    **versions,
                    "attempt": transport_attempt + 1,
                    "kind": "transport",
                    "state": "failed",
                    "error": type(exc).__name__,
                    "detail": str(exc)[-500:],
                    "timestamp": _utc_now(),
                },
            )
    if result is None:
        raise RuntimeError(f"{subject_key}: transport exhausted") from last_error

    repair_errors: tuple[str, ...] = ()
    final_payload: tuple[str, list[str], list[str], Any] | None = None
    for content_attempt in range(1 + int(repair_once)):
        if content_attempt:
            try:
                if delay_seconds:
                    time.sleep(delay_seconds)
                _assert_call_budget(manifest_path, successful_call_limit)
                repair_guidance = tuple(initial_guidance) + tuple(repair_errors)
                request_message = _message(repair_errors=repair_guidance)
                result = run_opencode(
                    model=model,
                    title=f"letters-v1-{cohort}-{subject_id}-repair",
                    attachments=_attachments(packet_path, cohort),
                    message=request_message,
                    cwd=REPO_ROOT,
                    timeout_seconds=timeout_seconds,
                    auto_approve=auto_approve,
                )
            except CallBudgetExhausted:
                raise
            except (RuntimeError, subprocess.TimeoutExpired, ValueError) as exc:
                _append_manifest(
                    manifest_path,
                    {
                        "subject_key": subject_key,
                        "input_hash": packet["input_hash"],
                        "request_hash": sha256_text(
                            _message(
                                repair_errors=tuple(initial_guidance)
                                + tuple(repair_errors)
                            )
                        ),
                        "model": model,
                        **versions,
                        "attempt": content_attempt + 1,
                        "kind": "content-repair",
                        "state": "failed",
                        "error": type(exc).__name__,
                        "detail": str(exc)[-500:],
                        "timestamp": _utc_now(),
                    },
                )
                break
        letter, used_fact_ids = _validate_response(result.response, subject_id)
        used_fact_ids, unknown_fact_ids, claim_errors = validate_fact_claims(
            used_fact_ids,
            packet,
        )
        report = check_letter(subject_id=subject_id, text=letter, packet=packet)
        if claim_errors:
            report = QCReport(
                subject_id=report.subject_id,
                text_hash=report.text_hash,
                word_count=report.word_count,
                passed=False,
                errors=tuple(report.errors) + tuple(claim_errors),
                warnings=report.warnings,
            )
        final_payload = (letter, used_fact_ids, unknown_fact_ids, report)
        event_path = event_root / cohort / f"{subject_id}-attempt-{content_attempt + 1}.ndjson"
        event_path.parent.mkdir(parents=True, exist_ok=True)
        event_path.write_text(result.stdout, encoding="utf-8")
        _append_manifest(
            manifest_path,
            {
                "subject_key": subject_key,
                "input_hash": packet["input_hash"],
                "request_hash": sha256_text(
                    _message(
                        repair_errors=(
                            tuple(initial_guidance)
                            + (tuple(repair_errors) if content_attempt else ())
                        )
                    )
                ),
                "model": model,
                **versions,
                "attempt": content_attempt + 1,
                "kind": "generation" if content_attempt == 0 else "content-repair",
                "session_id": result.session_id,
                "event_hash": sha256_text(result.stdout),
                "output_hash": report.text_hash,
                "tokens": result.tokens,
                "cost": result.cost,
                "qc_passed": report.passed,
                "state": "generated-qc-pass" if report.passed else "generated-needs-human",
                "timestamp": _utc_now(),
            },
        )
        if report.passed or not repair_once or content_attempt == 1:
            break
        repair_errors = report.errors
    if final_payload is None:
        raise RuntimeError(f"{subject_key}: no usable generation response")
    letter, used_fact_ids, unknown_fact_ids, report = final_payload
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(
            {
                "subject_id": subject_id,
                "cohort": cohort,
                "input_hash": packet["input_hash"],
                "prompt_hash": versions["prompt_hash"],
                "model": model,
                "letter": letter,
                "used_fact_ids": used_fact_ids,
                "unknown_used_fact_ids": unknown_fact_ids,
                "text_hash": report.text_hash,
            },
            indent=2,
            ensure_ascii=False,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    qc_path.parent.mkdir(parents=True, exist_ok=True)
    qc_path.write_text(
        json.dumps(asdict(report), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return f"{subject_key}:{'passed' if report.passed else 'needs-human'}"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--all", action="store_true", help="Generate every prepared packet")
    parser.add_argument(
        "--retry-failures",
        action="store_true",
        help="Force-retry individual-QC and corpus-similarity failures only",
    )
    parser.add_argument("--subject-key", help="Generate one cohort/subject_id packet")
    parser.add_argument(
        "--cohort",
        choices=("counters", "imaginers", "listeners", "lonely"),
        help="Limit --all to one cohort",
    )
    parser.add_argument("--limit", type=int, help="Limit the selected packet count")
    parser.add_argument(
        "--start-at",
        help="Start the selected cohort at this subject ID (inclusive)",
    )
    parser.add_argument(
        "--limit-per-cohort",
        type=int,
        help="With --all, select the first N packets from each cohort",
    )
    parser.add_argument("--prepare-inputs", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--transport-retries", type=int, default=2)
    parser.add_argument(
        "--delay",
        type=float,
        default=2.0,
        help="Seconds to wait before each provider call",
    )
    parser.add_argument("--no-repair", action="store_true")
    parser.add_argument(
        "--no-auto-approve",
        action="store_true",
        help="Do not pass OpenCode's dangerous --auto permission flag",
    )
    parser.add_argument("--force", action="store_true", help="Regenerate passing drafts")
    parser.add_argument(
        "--max-successful-calls",
        type=int,
        default=DEFAULT_SUCCESSFUL_CALL_LIMIT,
        help="Stop new calls before the sprint-wide successful-call ceiling",
    )
    return parser


def _all_packet_paths(corpus_path: Path, input_root: Path) -> list[Path]:
    """Return only the canonical packet paths named by the source corpus."""
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    paths = [
        input_root / str(subject["cohort"]) / f"{subject['subject_id']}.json"
        for subject in corpus.get("subjects", [])
    ]
    return sorted(paths)


def _failure_guidance(
    qc_root: Path,
    *,
    generated_root: Path | None = None,
    canonical_paths: Iterable[Path] = (),
) -> dict[str, tuple[str, ...]]:
    """Load individual and corpus-wide QC failures as targeted repair guidance."""
    guidance: dict[str, list[str]] = {}
    for path in sorted(qc_root.glob("*/*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        if report.get("passed") is True:
            continue
        subject_key = f"{path.parent.name}/{path.stem}"
        guidance.setdefault(subject_key, []).extend(
            str(error) for error in report.get("errors", [])
        )

    similarity_path = qc_root / "corpus-similarity.json"
    if similarity_path.exists():
        similarity = json.loads(similarity_path.read_text(encoding="utf-8"))
        phrase_owners: dict[str, list[str]] = {}
        for subject_key, phrases in similarity.get(
            "exact_twelve_word_reuse",
            {},
        ).items():
            for phrase in phrases:
                phrase_owners.setdefault(str(phrase), []).append(str(subject_key))
        phrases_by_repair_subject: dict[str, list[str]] = {}
        for phrase, owners in phrase_owners.items():
            for subject_key in sorted(set(owners))[1:]:
                phrases_by_repair_subject.setdefault(subject_key, []).append(phrase)
        for subject_key, phrases in phrases_by_repair_subject.items():
            guidance.setdefault(subject_key, []).append(
                "write substantially different task/fact phrasing; do not reuse these "
                "exact spans: " + phrases[0]
            )
        for pair in similarity.get("similar_pairs", []):
            subject_key = pair.get("right")
            if subject_key:
                guidance.setdefault(str(subject_key), []).append(
                    "rewrite with a substantially different opening, syntax, and cadence "
                    "because corpus five-gram similarity exceeded the limit"
                )
    if generated_root is not None:
        for packet_path in canonical_paths:
            subject_key = f"{packet_path.parent.name}/{packet_path.stem}"
            generated_path = (
                generated_root / packet_path.parent.name / packet_path.name
            )
            qc_path = qc_root / packet_path.parent.name / packet_path.name
            if not generated_path.exists() or not qc_path.exists():
                guidance.setdefault(subject_key, []).append(
                    "the previous batch did not produce a complete draft and QC artifact"
                )
    return {
        subject_key: tuple(dict.fromkeys(items))
        for subject_key, items in guidance.items()
    }


def main(argv: Iterable[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    input_root = REPO_ROOT / "letters/inputs"
    if args.prepare_inputs:
        written = write_input_packets(args.corpus, input_root)
        print(f"prepared {len(written)} input packets")
        if not args.all and not args.subject_key:
            return 0
    failure_guidance: dict[str, tuple[str, ...]] = {}
    if args.all:
        packet_paths = _all_packet_paths(args.corpus, input_root)
    elif args.retry_failures:
        canonical = _all_packet_paths(args.corpus, input_root)
        failure_guidance = _failure_guidance(
            REPO_ROOT / "letters/qc-results",
            generated_root=REPO_ROOT / "letters/generated",
            canonical_paths=canonical,
        )
        packet_paths = [
            path
            for path in canonical
            if f"{path.parent.name}/{path.stem}" in failure_guidance
        ]
    elif args.subject_key:
        cohort, subject_id = args.subject_key.split("/", 1)
        packet_paths = [input_root / cohort / f"{subject_id}.json"]
    else:
        raise SystemExit("choose --all or --subject-key (and optionally --prepare-inputs)")
    if args.cohort:
        packet_paths = [path for path in packet_paths if path.parent.name == args.cohort]
    if args.start_at:
        packet_paths = [path for path in packet_paths if path.stem >= args.start_at]
    if args.limit_per_cohort is not None:
        selected: list[Path] = []
        for cohort in ("counters", "imaginers", "listeners", "lonely"):
            cohort_paths = [
                path for path in packet_paths if path.parent.name == cohort
            ]
            selected.extend(cohort_paths[: args.limit_per_cohort])
        packet_paths = selected
    if args.limit is not None:
        packet_paths = packet_paths[: args.limit]
    if not packet_paths or any(not path.exists() for path in packet_paths):
        raise SystemExit("input packets are missing; run with --prepare-inputs")

    kwargs = {
        "model": args.model,
        "output_root": REPO_ROOT / "letters/generated",
        "qc_root": REPO_ROOT / "letters/qc-results",
        "event_root": REPO_ROOT / "letters/events",
        "manifest_path": REPO_ROOT / "letters/manifest.jsonl",
        "timeout_seconds": args.timeout,
        "transport_retries": args.transport_retries,
        "repair_once": not args.no_repair,
        "auto_approve": not args.no_auto_approve,
        "force": args.force or args.retry_failures,
        "delay_seconds": max(0.0, args.delay),
        "successful_call_limit": args.max_successful_calls,
    }
    failures = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
        futures = {
            executor.submit(
                generate_one,
                packet_path,
                initial_guidance=failure_guidance.get(
                    f"{packet_path.parent.name}/{packet_path.stem}",
                    (),
                ),
                **kwargs,
            ): packet_path
            for packet_path in packet_paths
        }
        for future in as_completed(futures):
            try:
                print(future.result(), flush=True)
            except Exception as exc:
                failures += 1
                print(f"{futures[future]}:ERROR:{exc}", flush=True)
    print(f"complete={len(packet_paths) - failures} failed={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
