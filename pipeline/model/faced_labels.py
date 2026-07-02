"""FACED stimulus labels and epoch-label assignment."""

import csv
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from pipeline.model.config import MODEL_EMOTION_ORDER

STIMULUS_TABLE_FIELDS = [
    "video_id",
    "emotion",
    "start_seconds",
    "duration_seconds",
]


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
        if reader.fieldnames != STIMULUS_TABLE_FIELDS:
            expected = ", ".join(STIMULUS_TABLE_FIELDS)
            raise ValueError(
                f"invalid FACED stimulus table schema: expected {expected}"
            )
        for row_number, row in enumerate(reader, start=2):
            emotion = row["emotion"]
            if emotion not in MODEL_EMOTION_ORDER:
                raise ValueError(f"unknown FACED emotion: {emotion}")
            try:
                start = float(row["start_seconds"])
            except (TypeError, ValueError):
                raise ValueError(
                    f"invalid FACED interval timing at row {row_number}: start_seconds"
                ) from None
            if not math.isfinite(start) or start < 0:
                raise ValueError(
                    f"invalid FACED interval timing at row {row_number}: start_seconds"
                )
            try:
                duration = float(row["duration_seconds"])
            except (TypeError, ValueError):
                raise ValueError(
                    f"invalid FACED interval timing at row {row_number}: duration_seconds"
                ) from None
            if not math.isfinite(duration) or duration <= 0:
                raise ValueError(
                    f"invalid FACED interval timing at row {row_number}: duration_seconds"
                )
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
    try:
        epoch_duration = float(epoch_seconds)
    except (TypeError, ValueError):
        raise ValueError("epoch_seconds must be positive and finite") from None
    if not math.isfinite(epoch_duration) or epoch_duration <= 0:
        raise ValueError("epoch_seconds must be positive and finite")
    labels: list[str | None] = []
    for start_value in epoch_starts_seconds:
        start = float(start_value)
        end = start + epoch_duration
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
