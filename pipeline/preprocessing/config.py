"""Immutable v0.2 preprocessing settings."""

from dataclasses import dataclass

from pipeline.config.target_channels import TARGET_CHANNELS


@dataclass(frozen=True)
class PreprocessingConfig:
    target_channels: tuple[str, ...] = tuple(TARGET_CHANNELS)
    l_freq: float = 0.5
    h_freq: float = 45.0
    sfreq: float = 128.0
    epoch_seconds: float = 4.0
    overlap_seconds: float = 2.0
    reject_peak_to_peak_uv: float = 1000.0
    max_dataset_rejection_fraction: float = 0.20
    random_seed: int = 23

    def __post_init__(self) -> None:
        samples = self.sfreq * self.epoch_seconds
        if not samples.is_integer():
            raise ValueError(
                "epoch duration and sampling rate must yield an integral sample count"
            )
        if not 0 <= self.overlap_seconds < self.epoch_seconds:
            raise ValueError("epoch overlap must be within the epoch duration")
        if self.l_freq <= 0 or self.h_freq <= self.l_freq:
            raise ValueError("invalid bandpass")

    @property
    def samples_per_epoch(self) -> int:
        return int(self.sfreq * self.epoch_seconds)


DEFAULT_CONFIG = PreprocessingConfig()
