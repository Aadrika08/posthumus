"""FACED stimulus labels and epoch-label assignment."""

import csv
import math
import tempfile
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import mne
import numpy as np

from pipeline.model.config import MODEL_EMOTION_ORDER

STIMULUS_TABLE_FIELDS = [
    "video_id",
    "emotion",
    "start_seconds",
    "duration_seconds",
]

VIDEO_ID_TO_EMOTION = {
    1: "anger",
    2: "anger",
    3: "anger",
    4: "disgust",
    5: "disgust",
    6: "disgust",
    7: "fear",
    8: "fear",
    9: "fear",
    10: "sadness",
    11: "sadness",
    12: "sadness",
    13: "neutral",
    14: "neutral",
    15: "neutral",
    16: "neutral",
    17: "amusement",
    18: "amusement",
    19: "amusement",
    20: "inspiration",
    21: "inspiration",
    22: "inspiration",
    23: "joy",
    24: "joy",
    25: "joy",
    26: "tenderness",
    27: "tenderness",
    28: "tenderness",
}

OFFICIAL_CODE_REQUIRED_MEMBERS = (
    "Code/Readme.md",
    "Code/Validation/Correlation_analysis/Behavioural_Data_validation.py",
)


@dataclass(frozen=True)
class StimulusInterval:
    video_id: int
    emotion: str
    start_seconds: float
    end_seconds: float


def emotion_for_video_id(video_id: int) -> str:
    """Return the official FACED nine-class emotion label for a video ID."""
    try:
        normalized = int(video_id)
    except (TypeError, ValueError):
        raise ValueError("unknown FACED video id") from None
    try:
        return VIDEO_ID_TO_EMOTION[normalized]
    except KeyError:
        raise ValueError("unknown FACED video id") from None


def intervals_from_event_annotations(
    onsets: np.ndarray | list[float] | tuple[float, ...],
    descriptions: np.ndarray | list[str] | tuple[str, ...],
    *,
    trial_seconds: float = 30.0,
    expected_video_count: int = 28,
) -> tuple[StimulusInterval, ...]:
    """Derive subject-specific FACED label intervals from event annotations."""
    onset_values = tuple(float(value) for value in onsets)
    description_values = tuple(str(value) for value in descriptions)
    if len(onset_values) != len(description_values):
        raise ValueError("FACED event onsets and descriptions must have matching lengths")
    if not math.isfinite(trial_seconds) or trial_seconds <= 0:
        raise ValueError("trial_seconds must be positive and finite")

    intervals: list[StimulusInterval] = []
    current_video: int | None = None
    for onset, description in zip(onset_values, description_values, strict=True):
        if not math.isfinite(onset):
            raise ValueError("FACED event onset must be finite")
        if not description.isdigit():
            continue
        code = int(description)
        if 1 <= code <= 28:
            current_video = code
            continue
        if code == 102 and current_video is not None:
            start = onset - trial_seconds
            if start < 0:
                raise ValueError("FACED video interval starts before recording zero")
            intervals.append(
                StimulusInterval(
                    video_id=current_video,
                    emotion=emotion_for_video_id(current_video),
                    start_seconds=float(start),
                    end_seconds=float(onset),
                )
            )
            current_video = None

    if len(intervals) != expected_video_count:
        raise ValueError(
            f"expected {expected_video_count} FACED video intervals, found {len(intervals)}"
        )
    video_ids = sorted(interval.video_id for interval in intervals)
    expected_video_ids = list(range(1, expected_video_count + 1))
    if video_ids != expected_video_ids:
        raise ValueError("expected FACED video IDs 1..28 exactly once")
    return tuple(intervals)


def discover_faced_subject_ids(data_zip: Path) -> tuple[str, ...]:
    """Return subject IDs with event files inside the official FACED Data.zip."""
    with zipfile.ZipFile(data_zip) as archive:
        subjects = sorted(
            Path(name).parts[1]
            for name in archive.namelist()
            if len(Path(name).parts) == 3
            and Path(name).parts[0] == "Data"
            and Path(name).parts[1].startswith("sub")
            and Path(name).parts[2] == "evt.bdf"
        )
    if not subjects:
        raise ValueError("FACED Data.zip contains no subject event files")
    return tuple(subjects)


def load_faced_subject_intervals(
    data_zip: Path,
    subject_id: str,
) -> tuple[StimulusInterval, ...]:
    """Load one subject's official FACED label intervals from Data.zip."""
    member = f"Data/{subject_id}/evt.bdf"
    try:
        with zipfile.ZipFile(data_zip) as archive:
            event_bytes = archive.read(member)
    except KeyError:
        raise ValueError(f"FACED event file is missing for {subject_id}") from None
    with tempfile.NamedTemporaryFile(suffix=".bdf") as handle:
        handle.write(event_bytes)
        handle.flush()
        annotations = mne.read_annotations(handle.name)
    return intervals_from_event_annotations(annotations.onset, annotations.description)


def verify_official_code_zip(code_zip: Path) -> None:
    """Verify the downloaded FACED Code.zip contains the official mapping source."""
    try:
        with zipfile.ZipFile(code_zip) as archive:
            names = set(archive.namelist())
            missing = [
                member for member in OFFICIAL_CODE_REQUIRED_MEMBERS if member not in names
            ]
            if missing:
                raise ValueError(
                    "FACED Code.zip is missing required members: " + ", ".join(missing)
                )
            source = archive.read(
                "Code/Validation/Correlation_analysis/Behavioural_Data_validation.py"
            ).decode("utf-8")
    except zipfile.BadZipFile:
        raise ValueError("FACED Code.zip is not a valid zip archive") from None
    required_snippets = (
        "def video2label(video):",
        "label = 'Anger'",
        "label = 'Disgust'",
        "label = 'Fear'",
        "label = 'Sadness'",
        "label = 'Neutral'",
        "label = 'Amusement'",
        "label = 'Inspiration'",
        "label = 'Joy'",
        "label = 'Tenderness'",
    )
    missing_snippets = [snippet for snippet in required_snippets if snippet not in source]
    if missing_snippets:
        raise ValueError("FACED Code.zip does not contain the expected video2label mapping")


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
