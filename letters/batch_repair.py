"""Repair small same-cohort groups while preserving the model-call ceiling."""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable

from letters.generate import (
    CallBudgetExhausted,
    DEFAULT_MODEL,
    DEFAULT_SUCCESSFUL_CALL_LIMIT,
    REPO_ROOT,
    _all_packet_paths,
    _append_manifest,
    _assert_call_budget,
    _failure_guidance,
    _utc_now,
    _validate_response,
    _versions,
)
from letters.inputs import sha256_text
from letters.opencode import run_opencode
from letters.qc import QCReport, check_letter, validate_fact_claims


def _chunks(values: list[Path], size: int) -> Iterable[list[Path]]:
    for index in range(0, len(values), size):
        yield values[index : index + size]


def _message(
    packet_paths: list[Path],
    guidance: dict[str, tuple[str, ...]],
) -> str:
    requirements: list[str] = []
    packets: list[str] = []
    for path in packet_paths:
        key = f"{path.parent.name}/{path.stem}"
        details = "; ".join(guidance.get(key, ()))
        requirements.append(f"- {key}: {details or 'produce a fresh compliant draft'}")
        packets.append(
            f"--- PACKET {key} ---\n{path.read_text(encoding='utf-8').strip()}"
        )
    return (
        f"Repair exactly {len(packet_paths)} private-preview letters from the attached "
        "subject packets. Apply the attached voice contracts separately to each subject. "
        "Write from the classifier's limited perspective, use only packet facts, clearly "
        "hedge every internal-state claim, and invent no biography, diagnosis, event, "
        "performance, sensation, or emotion. Every letter must be 170–200 words, use no "
        "more than three numeric claims, mention no signals, waveforms, windows, or epochs, "
        "use only locked packet emotions, and end with its exact subject_id. Return exactly "
        "one JSON object in the response. Do not use tools or write files. Shape it as "
        '{"drafts":[{"subject_id":"...","letter":"...","used_fact_ids":'
        '["facts.exact.path"]}]}. Return one draft per packet and no commentary. '
        "used_fact_ids must be separate exact facts.* paths from that subject's facts "
        "object; never cite contract.* or variation.*. Targeted requirements:\n"
        + "\n".join(requirements)
        + "\n\nSanitized subject packets:\n"
        + "\n".join(packets)
    )


def _attachments(packet_paths: list[Path], cohort: str) -> list[Path]:
    return [
        REPO_ROOT / "letters/voices/base.md",
        REPO_ROOT / f"letters/voices/{cohort}.md",
    ]


def _checked_payload(
    response: dict[str, Any],
    packet: dict[str, Any],
) -> tuple[str, list[str], list[str], QCReport]:
    subject_id = str(packet["facts"]["subject_id"])
    letter, claims = _validate_response(response, subject_id)
    known, unknown, claim_errors = validate_fact_claims(claims, packet)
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
    return letter, known, unknown, report


def repair_batch(
    packet_paths: list[Path],
    *,
    guidance: dict[str, tuple[str, ...]],
    model: str,
    timeout_seconds: int,
    transport_retries: int,
    delay_seconds: float,
    successful_call_limit: int,
) -> tuple[int, int]:
    cohort = packet_paths[0].parent.name
    if any(path.parent.name != cohort for path in packet_paths):
        raise ValueError("batch repair requires one cohort per call")
    subject_keys = [f"{cohort}/{path.stem}" for path in packet_paths]
    message = _message(packet_paths, guidance)
    manifest_path = REPO_ROOT / "letters/manifest.jsonl"
    last_error: Exception | None = None
    result = None
    for attempt in range(1, transport_retries + 2):
        try:
            if delay_seconds:
                time.sleep(delay_seconds)
            _assert_call_budget(manifest_path, successful_call_limit)
            result = run_opencode(
                model=model,
                title=f"letters-v1-batch-repair-{cohort}-{packet_paths[0].stem}",
                attachments=_attachments(packet_paths, cohort),
                message=message,
                cwd=REPO_ROOT,
                timeout_seconds=timeout_seconds,
                auto_approve=True,
            )
            break
        except CallBudgetExhausted:
            raise
        except (RuntimeError, subprocess.TimeoutExpired, ValueError) as exc:
            last_error = exc
            _append_manifest(
                manifest_path,
                {
                    "subject_keys": subject_keys,
                    "kind": "batch-repair-transport",
                    "state": "failed",
                    "attempt": attempt,
                    "error": type(exc).__name__,
                    "detail": str(exc)[-500:],
                    "model": model,
                    "request_hash": sha256_text(message),
                    "timestamp": _utc_now(),
                },
            )
    if result is None:
        raise RuntimeError(f"{subject_keys}: batch transport exhausted") from last_error

    drafts = result.response.get("drafts")
    if not isinstance(drafts, list):
        raise ValueError("batch response must contain a drafts array")
    by_id = {
        str(item.get("subject_id")): item
        for item in drafts
        if isinstance(item, dict) and item.get("subject_id")
    }
    passed = 0
    failed = 0
    output_hashes: dict[str, str] = {}
    for packet_path in packet_paths:
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
        subject_id = str(packet["facts"]["subject_id"])
        response = by_id.get(subject_id)
        if response is None:
            failed += 1
            continue
        letter, known, unknown, report = _checked_payload(response, packet)
        output_path = REPO_ROOT / "letters/generated" / cohort / f"{subject_id}.json"
        qc_path = REPO_ROOT / "letters/qc-results" / cohort / f"{subject_id}.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        qc_path.parent.mkdir(parents=True, exist_ok=True)
        versions = _versions(cohort)
        output_path.write_text(
            json.dumps(
                {
                    "subject_id": subject_id,
                    "cohort": cohort,
                    "input_hash": packet["input_hash"],
                    "prompt_hash": versions["prompt_hash"],
                    "model": model,
                    "letter": letter,
                    "used_fact_ids": known,
                    "unknown_used_fact_ids": unknown,
                    "text_hash": report.text_hash,
                },
                indent=2,
                ensure_ascii=False,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
        qc_path.write_text(
            json.dumps(asdict(report), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        output_hashes[f"{cohort}/{subject_id}"] = report.text_hash
        if report.passed:
            passed += 1
        else:
            failed += 1

    event_path = (
        REPO_ROOT
        / "letters/events/batches"
        / f"{cohort}-{packet_paths[0].stem}.ndjson"
    )
    event_path.parent.mkdir(parents=True, exist_ok=True)
    event_path.write_text(result.stdout, encoding="utf-8")
    _append_manifest(
        manifest_path,
        {
            "subject_keys": subject_keys,
            "kind": "batch-repair",
            "state": "generated-qc-pass" if failed == 0 else "generated-needs-human",
            "session_id": result.session_id,
            "model": model,
            "request_hash": sha256_text(message),
            "event_hash": sha256_text(result.stdout),
            "output_hashes": output_hashes,
            "tokens": result.tokens,
            "cost": result.cost,
            "qc_passed": failed == 0,
            "timestamp": _utc_now(),
        },
    )
    return passed, failed


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort")
    parser.add_argument("--batch-size", type=int, default=6)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--transport-retries", type=int, default=2)
    parser.add_argument("--delay", type=float, default=3.0)
    parser.add_argument(
        "--max-successful-calls",
        type=int,
        default=DEFAULT_SUCCESSFUL_CALL_LIMIT,
    )
    args = parser.parse_args(argv)
    if not 1 <= args.batch_size <= 10:
        raise SystemExit("--batch-size must be between 1 and 10")

    corpus = REPO_ROOT / "pipeline/corpus/out/v0.4.0/edged-corpus.json"
    input_root = REPO_ROOT / "letters/inputs"
    canonical = _all_packet_paths(corpus, input_root)
    guidance = _failure_guidance(
        REPO_ROOT / "letters/qc-results",
        generated_root=REPO_ROOT / "letters/generated",
        canonical_paths=canonical,
    )
    selected = [
        path
        for path in canonical
        if f"{path.parent.name}/{path.stem}" in guidance
        and (args.cohort is None or path.parent.name == args.cohort)
    ]
    passed = 0
    failed = 0
    for cohort in sorted({path.parent.name for path in selected}):
        cohort_paths = [path for path in selected if path.parent.name == cohort]
        for batch in _chunks(cohort_paths, args.batch_size):
            try:
                batch_passed, batch_failed = repair_batch(
                    batch,
                    guidance=guidance,
                    model=args.model,
                    timeout_seconds=args.timeout,
                    transport_retries=args.transport_retries,
                    delay_seconds=max(0.0, args.delay),
                    successful_call_limit=args.max_successful_calls,
                )
            except CallBudgetExhausted:
                raise
            except (RuntimeError, ValueError) as exc:
                batch_passed, batch_failed = 0, len(batch)
                print(f"{cohort}/{batch[0].stem}: batch ERROR: {exc}", flush=True)
            passed += batch_passed
            failed += batch_failed
            print(
                f"{cohort}/{batch[0].stem}: batch passed={batch_passed} "
                f"failed={batch_failed}",
                flush=True,
            )
    print(f"batch repair complete: passed={passed} failed={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
