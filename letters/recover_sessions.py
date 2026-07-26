"""Recover stronger historical drafts from the append-only OpenCode session ledger."""

from __future__ import annotations

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable

from letters.generate import (
    DEFAULT_MODEL,
    REPO_ROOT,
    _all_packet_paths,
    _append_manifest,
    _failure_guidance,
    _utc_now,
    _validate_response,
    _versions,
)
from letters.qc import (
    QCReport,
    _packet_fact_vocabulary,
    check_letter,
    corpus_similarity_violations,
    validate_fact_claims,
)


def _session_keys(manifest_path: Path, target_keys: set[str]) -> dict[str, set[str]]:
    sessions: dict[str, set[str]] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        session_id = record.get("session_id")
        if not session_id:
            continue
        keys = (
            [record["subject_key"]]
            if record.get("subject_key")
            else record.get("subject_keys", [])
        )
        matched = target_keys.intersection(str(key) for key in keys)
        if matched:
            sessions.setdefault(str(session_id), set()).update(matched)
    return sessions


def _export_session(session_id: str) -> dict[str, Any] | None:
    completed = subprocess.run(
        ["opencode", "export", session_id],
        cwd=REPO_ROOT,
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    if completed.returncode != 0:
        return None
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError:
        return None


def _responses(document: dict[str, Any]) -> list[dict[str, Any]]:
    responses: list[dict[str, Any]] = []
    for message in document.get("messages", []):
        if message.get("info", {}).get("role") != "assistant":
            continue
        for part in message.get("parts", []):
            if part.get("type") != "text" or not isinstance(part.get("text"), str):
                continue
            try:
                value = json.loads(part["text"])
            except json.JSONDecodeError:
                continue
            if not isinstance(value, dict):
                continue
            drafts = value.get("drafts")
            if isinstance(drafts, list):
                responses.extend(item for item in drafts if isinstance(item, dict))
            elif value.get("subject_id") and value.get("letter"):
                responses.append(value)
    return responses


def _checked_candidate(
    response: dict[str, Any],
    packet: dict[str, Any],
) -> tuple[str, list[str], QCReport] | None:
    subject_id = str(packet["facts"]["subject_id"])
    try:
        letter, claims = _validate_response(response, subject_id)
    except ValueError:
        return None
    known, _, claim_errors = validate_fact_claims(claims, packet)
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
    if not report.passed:
        return None
    return letter, known, report


def _similarity_score(report: dict[str, Any]) -> int:
    exact = sum(len(phrases) for phrases in report["exact_twelve_word_reuse"].values())
    return exact + 1000 * len(report["similar_pairs"])


def _write_candidate(
    *,
    key: str,
    packet: dict[str, Any],
    letter: str,
    claims: list[str],
    report: QCReport,
    source_session: str,
) -> None:
    cohort, subject_id = key.split("/", 1)
    versions = _versions(cohort)
    output = {
        "subject_id": subject_id,
        "cohort": cohort,
        "input_hash": packet["input_hash"],
        "prompt_hash": versions["prompt_hash"],
        "model": DEFAULT_MODEL,
        "letter": letter,
        "used_fact_ids": claims,
        "unknown_used_fact_ids": [],
        "text_hash": report.text_hash,
        "recovered_from_session": source_session,
    }
    output_path = REPO_ROOT / "letters/generated" / cohort / f"{subject_id}.json"
    qc_path = REPO_ROOT / "letters/qc-results" / cohort / f"{subject_id}.json"
    output_path.write_text(
        json.dumps(output, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    qc_path.write_text(
        json.dumps(asdict(report), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _append_manifest(
        REPO_ROOT / "letters/manifest.jsonl",
        {
            "subject_key": key,
            "kind": "session-recovery",
            "state": "recovered-qc-pass",
            "source_session_id": source_session,
            "input_hash": packet["input_hash"],
            "output_hash": report.text_hash,
            "timestamp": _utc_now(),
        },
    )


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args(argv)

    corpus_path = REPO_ROOT / "pipeline/corpus/out/v0.4.0/edged-corpus.json"
    input_root = REPO_ROOT / "letters/inputs"
    generated_root = REPO_ROOT / "letters/generated"
    qc_root = REPO_ROOT / "letters/qc-results"
    canonical = _all_packet_paths(corpus_path, input_root)
    guidance = _failure_guidance(
        qc_root,
        generated_root=generated_root,
        canonical_paths=canonical,
    )
    target_keys = set(guidance)
    sessions = _session_keys(REPO_ROOT / "letters/manifest.jsonl", target_keys)
    packets = {
        f"{path.parent.name}/{path.stem}": json.loads(
            path.read_text(encoding="utf-8")
        )
        for path in canonical
    }
    candidates: dict[str, list[tuple[str, str, list[str], QCReport]]] = {
        key: [] for key in target_keys
    }
    seen_hashes: dict[str, set[str]] = {key: set() for key in target_keys}
    exported_count = 0
    session_ids = list(sessions)
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
        futures = {
            executor.submit(_export_session, session_id): session_id
            for session_id in session_ids
        }
        for future in as_completed(futures):
            session_id = futures[future]
            document = future.result()
            if document is None:
                continue
            exported_count += 1
            keys = sessions[session_id]
            for response in _responses(document):
                subject_id = str(response.get("subject_id", ""))
                matching = [
                    key for key in keys if key.split("/", 1)[1] == subject_id
                ]
                for key in matching:
                    checked = _checked_candidate(response, packets[key])
                    if checked is None:
                        continue
                    letter, claims, report = checked
                    if report.text_hash in seen_hashes[key]:
                        continue
                    seen_hashes[key].add(report.text_hash)
                    candidates[key].append((session_id, letter, claims, report))
    print(
        f"exported={exported_count} passing_candidates="
        f"{sum(len(items) for items in candidates.values())}",
        flush=True,
    )

    current_payloads = {
        f"{path.parent.name}/{path.stem}": json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(generated_root.glob("*/*.json"))
    }
    drafts = {key: str(value["letter"]) for key, value in current_payloads.items()}
    fact_vocabularies = {
        key: _packet_fact_vocabulary(packet) for key, packet in packets.items()
    }
    selected: dict[str, tuple[str, str, list[str], QCReport]] = {}

    # First replace individual failures with any historically passing candidate.
    for key in sorted(target_keys):
        report_path = qc_root / f"{key}.json"
        current_report = json.loads(report_path.read_text(encoding="utf-8"))
        if current_report.get("passed") is True or not candidates[key]:
            continue
        choice = min(
            candidates[key],
            key=lambda item: (abs(item[3].word_count - 185), item[3].text_hash),
        )
        selected[key] = choice
        drafts[key] = choice[1]

    # Then greedily use alternatives only when they improve corpus originality.
    similarity = corpus_similarity_violations(
        drafts,
        fact_vocabularies=fact_vocabularies,
    )
    score = _similarity_score(similarity)
    improved = True
    while score and improved:
        improved = False
        best: tuple[
            int,
            str,
            tuple[str, str, list[str], QCReport],
            dict[str, Any],
        ] | None = None
        active_guidance = _failure_guidance(qc_root)
        for key in sorted(set(active_guidance) & set(candidates)):
            for candidate in candidates[key]:
                if drafts.get(key) == candidate[1]:
                    continue
                trial_drafts = dict(drafts)
                trial_drafts[key] = candidate[1]
                trial = corpus_similarity_violations(
                    trial_drafts,
                    fact_vocabularies=fact_vocabularies,
                )
                trial_score = _similarity_score(trial)
                if trial_score < score and (best is None or trial_score < best[0]):
                    best = (trial_score, key, candidate, trial)
        if best is not None:
            score, key, candidate, similarity = best
            selected[key] = candidate
            drafts[key] = candidate[1]
            improved = True

    available = sum(bool(items) for items in candidates.values())
    print(
        f"targets={len(target_keys)} exported={exported_count} "
        f"with_passing_history={available} selected={len(selected)} "
        f"projected_similarity_score={score}"
    )
    if args.apply:
        for key, (session_id, letter, claims, report) in sorted(selected.items()):
            _write_candidate(
                key=key,
                packet=packets[key],
                letter=letter,
                claims=claims,
                report=report,
                source_session=session_id,
            )
        print(f"applied={len(selected)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
