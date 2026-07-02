"""FACED stimulus labels and epoch-label assignment."""

import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from pipeline.model.config import MODEL_EMOTION_ORDER


@dataclass(frozen=True)
class StimulusInterval:
    video_id: int
    emotion: str
    start_seconds: float
    end_seconds: float


def load_stimulus_table(path: Path) -> tuple[StimulusInterval, ...]:
    rows: list[StimulusInterval] = []
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            emotion = row["emotion"]
            if emotion not in MODEL_EMOTION_ORDER:
                raise ValueError(f"unknown FACED emotion: {emotion}")
            start = float(row["start_seconds"])
            duration = float(row["duration_seconds"])
            if start < 0 or duration <= 0:
                raise ValueError(f"invalid FACED interval timing: {row}")
            rows.append(
                StimulusInterval(
                    video_id=int(row["video_id"]),
                    emotion=emotion,
                    start_seconds=start,
                    end_seconds=start + duration,
                )
            )
    return tuple(rows)


def assign_epoch_labels(
    epoch_starts_seconds: np.ndarray,
    epoch_seconds: float,
    intervals: tuple[StimulusInterval, ...],
) -> tuple[str | None, ...]:
    labels: list[str | None] = []
    for start_value in epoch_starts_seconds:
        start = float(start_value)
        end = start + epoch_seconds
        label = None
        for interval in intervals:
            if start >= interval.start_seconds and end <= interval.end_seconds:
                label = interval.emotion
                break
        labels.append(label)
    return tuple(labels)


def sanitized_label_audit(
    subject_id: str,
    candidate_epochs: int,
    labeled_epochs: tuple[str, ...],
    unlabeled_epochs: int,
) -> dict:
    counts = Counter(labeled_epochs)
    return {
        "subject_id": subject_id,
        "candidate_epochs": candidate_epochs,
        "labeled_epochs": len(labeled_epochs),
        "unlabeled_epochs": unlabeled_epochs,
        "class_counts": dict(sorted(counts.items())),
    }
