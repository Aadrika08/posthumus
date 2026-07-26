"""Small, testable OpenCode NDJSON adapter."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class OpenCodeResult:
    response: dict[str, Any]
    session_id: str
    tokens: dict[str, Any]
    cost: float | None
    stdout: str
    stderr: str


def _extract_json_object(text: str) -> dict[str, Any]:
    """Extract the first response-shaped JSON object from model text."""
    decoder = json.JSONDecoder()
    for index, character in enumerate(text):
        if character != "{":
            continue
        try:
            value, _ = decoder.raw_decode(text, index)
        except json.JSONDecodeError:
            continue
        if (
            isinstance(value, dict)
            and (
                (
                    isinstance(value.get("subject_id"), str)
                    and isinstance(value.get("letter"), str)
                )
                or isinstance(value.get("drafts"), list)
            )
        ):
            return value
    raise ValueError("OpenCode text response is not one JSON object")


def parse_events(stdout: str) -> OpenCodeResult:
    """Parse one completed ``opencode run --format json`` event stream."""
    events: list[dict[str, Any]] = []
    text_parts: list[str] = []
    finish: dict[str, Any] | None = None
    session_id = ""
    for line_number, raw_line in enumerate(stdout.splitlines(), start=1):
        if not raw_line.strip():
            continue
        try:
            event = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid OpenCode event JSON on line {line_number}") from exc
        if not isinstance(event, dict) or "type" not in event:
            raise ValueError(f"invalid OpenCode event on line {line_number}")
        events.append(event)
        session_id = str(event.get("sessionID", session_id))
        if event["type"] == "error":
            raise ValueError(f"OpenCode error event: {event}")
        if event["type"] == "text":
            part = event.get("part", {})
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                text_parts.append(part["text"])
        if event["type"] == "step_finish":
            finish = event
    if not events:
        raise ValueError("OpenCode produced no events")
    if finish is None:
        raise ValueError("OpenCode stream ended without step_finish")
    finish_part = finish.get("part", {})
    if not isinstance(finish_part, dict) or finish_part.get("reason") != "stop":
        raise ValueError(f"OpenCode did not stop cleanly: {finish_part.get('reason')!r}")
    if not text_parts:
        raise ValueError("OpenCode produced no text response")
    combined = "".join(text_parts).strip()
    try:
        response = json.loads(combined)
    except json.JSONDecodeError:
        candidate = combined
        if candidate.startswith("```") and candidate.endswith("```"):
            candidate = candidate.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        response = _extract_json_object(candidate)
    if not isinstance(response, dict):
        raise ValueError("OpenCode response must be a JSON object")
    return OpenCodeResult(
        response=response,
        session_id=session_id,
        tokens=dict(finish_part.get("tokens", {})),
        cost=float(finish_part["cost"]) if finish_part.get("cost") is not None else None,
        stdout=stdout,
        stderr="",
    )


def build_command(
    *,
    model: str,
    title: str,
    attachments: Iterable[Path],
    message: str,
    auto_approve: bool = True,
    agent: str = "general",
    variant: str = "none",
) -> list[str]:
    command = [
        "opencode",
        "run",
        message,
        "--pure",
    ]
    if auto_approve:
        command.append("--auto")
    command.extend(
        [
            "--model",
            model,
            "--agent",
            agent,
            "--variant",
            variant,
            "--format",
            "json",
            "--title",
            title,
        ]
    )
    for attachment in attachments:
        command.extend(["--file", str(attachment)])
    return command


def run_opencode(
    *,
    model: str,
    title: str,
    attachments: Iterable[Path],
    message: str,
    cwd: Path,
    timeout_seconds: int = 120,
    auto_approve: bool = True,
    agent: str = "general",
    variant: str = "none",
) -> OpenCodeResult:
    command = build_command(
        model=model,
        title=title,
        attachments=attachments,
        message=message,
        auto_approve=auto_approve,
        agent=agent,
        variant=variant,
    )
    completed = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        check=False,
        text=True,
        timeout=timeout_seconds,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"OpenCode exited {completed.returncode}: {completed.stderr[-1000:]}"
        )
    result = parse_events(completed.stdout)
    return OpenCodeResult(
        response=result.response,
        session_id=result.session_id,
        tokens=result.tokens,
        cost=result.cost,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


__all__ = [
    "OpenCodeResult",
    "build_command",
    "parse_events",
    "run_opencode",
]
