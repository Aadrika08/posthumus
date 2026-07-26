"""Build deterministic, privacy-minimised input packets for letter generation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

PROMPT_VERSION = "v1"
VOICE_VERSION = "v1"
OPENING_MODES = (
    "begin with the subject ID and a plain limit",
    "begin with the recorded task, without saying 'you took part'",
    "begin with the classifier correcting itself",
    "begin with elapsed time as an archival fact",
    "begin with a direct address that is not 'dear participant' or 'dear listener'",
    "begin with uncertainty before mentioning the task",
    "begin with what the archive omitted",
    "begin with one quiet sentence about the model's distance",
)
STRUCTURE_MODES = (
    "three unequal paragraphs; shortest paragraph last",
    "four short paragraphs; correction in the second",
    "two long paragraphs followed by a one-line ending",
    "alternate dataset fact and model limitation",
    "move from task to guess to refusal",
    "move from model confession to task fact to direct address",
)


def canonical_json(value: Any) -> str:
    """Serialize a value deterministically for hashing and model input."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _duration_display(seconds: float) -> str:
    total_minutes = max(1, round(seconds / 60))
    hours, minutes = divmod(total_minutes, 60)
    if hours and minutes:
        return f"about {hours} hours {minutes} minutes"
    if hours:
        return f"about {hours} hours"
    return f"about {minutes} minutes"


def build_input_packet(subject: Mapping[str, Any]) -> dict[str, Any]:
    """Return only the subject facts that the letter model may use.

    Source paths, raw recording IDs, waveform references, participant scores,
    and inferred recording duration are intentionally excluded.
    """
    prediction = subject.get("prediction")
    if not isinstance(prediction, Mapping):
        raise ValueError(f"{subject.get('subject_id', '<unknown>')}: prediction is required")

    facts: dict[str, Any] = {
        "subject_id": str(subject["subject_id"]),
        "cohort": str(subject["cohort"]),
        "dataset": str(subject["dataset"]),
        "task": str(subject["task"]),
        "model_output": {
            "dominant_emotion": str(prediction["dominant_emotion"]),
            "mean_confidence": round(float(prediction["mean_confidence"]), 6),
            "distribution": {
                str(key): round(float(value), 6)
                for key, value in sorted(prediction["distribution"].items())
            },
            "n_epochs": int(prediction["epoch_coverage"]["n_epochs"]),
            "n_rejected": int(prediction["epoch_coverage"]["n_rejected"]),
        },
    }
    for optional in ("year", "institution", "city", "country"):
        value = subject.get(optional)
        if value is not None:
            facts[optional] = value

    provenance = subject.get("provenance")
    if isinstance(provenance, Mapping) and provenance.get("duration"):
        facts["duration"] = _duration_display(float(subject["duration_seconds"]))
        source_recordings = provenance.get("source_recordings")
        if isinstance(source_recordings, list):
            facts["recording_count"] = len(source_recordings)

    citation = subject.get("citation")
    if isinstance(citation, Mapping):
        facts["citation"] = {
            key: citation[key]
            for key in ("publication", "dataset_url", "license")
            if citation.get(key)
        }

    packet = {
        "contract": {
            "prompt_version": PROMPT_VERSION,
            "voice_version": VOICE_VERSION,
            "allowed_emotions": [
                "amusement",
                "inspiration",
                "joy",
                "tenderness",
                "anger",
                "fear",
                "disgust",
                "sadness",
                "neutral",
            ],
            "word_count": {"minimum": 150, "maximum": 220},
            "output": {
                "type": "json",
                "required_keys": ["subject_id", "letter", "used_fact_ids"],
            },
        },
        "facts": facts,
    }
    variation_seed = int(
        sha256_text(f"{facts['cohort']}/{facts['subject_id']}")[:8],
        16,
    )
    packet["variation"] = {
        "opening_mode": OPENING_MODES[variation_seed % len(OPENING_MODES)],
        "structure_mode": STRUCTURE_MODES[
            (variation_seed // len(OPENING_MODES)) % len(STRUCTURE_MODES)
        ],
        "cadence": ("spare" if variation_seed % 2 else "flowing"),
    }
    packet["input_hash"] = sha256_text(canonical_json(packet))
    return packet


def write_input_packets(corpus_path: Path, output_dir: Path) -> list[Path]:
    """Write one deterministic JSON input packet per subject."""
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    written: list[Path] = []
    seen: set[str] = set()
    for subject in sorted(
        corpus.get("subjects", []),
        key=lambda item: (item["cohort"], item["subject_id"]),
    ):
        subject_id = str(subject["subject_id"])
        corpus_id = str(subject.get("corpus_id") or f"{subject['cohort']}/{subject_id}")
        if corpus_id in seen:
            raise ValueError(f"duplicate corpus_id: {corpus_id}")
        seen.add(corpus_id)
        packet = build_input_packet(subject)
        target = output_dir / str(subject["cohort"]) / f"{subject_id}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(packet, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        written.append(target)
    return written


__all__ = [
    "PROMPT_VERSION",
    "VOICE_VERSION",
    "build_input_packet",
    "canonical_json",
    "sha256_text",
    "write_input_packets",
]
