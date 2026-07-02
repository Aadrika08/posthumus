"""Shared v0.3 model constants."""

from dataclasses import dataclass

from pipeline.config.target_channels import TARGET_CHANNELS

MODEL_EMOTION_ORDER = (
    "amusement",
    "inspiration",
    "joy",
    "tenderness",
    "anger",
    "fear",
    "disgust",
    "sadness",
    "neutral",
)

FREQUENCY_BANDS = {
    "delta": (1.0, 4.0),
    "theta": (4.0, 8.0),
    "alpha": (8.0, 14.0),
    "beta": (14.0, 31.0),
    "gamma": (31.0, 45.0),
}

FEATURE_ORDER = tuple(
    f"{channel}:{band}"
    for channel in TARGET_CHANNELS
    for band in FREQUENCY_BANDS
)


@dataclass(frozen=True)
class ModelConfig:
    epoch_seconds: float = 4.0
    random_seed: int = 23
    logistic_c_grid: tuple[float, ...] = (0.01, 0.1, 1.0, 10.0)
    reliability_bins: int = 10
    flagged_training_subjects: tuple[str, ...] = ("sub091",)
