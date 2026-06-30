"""Shared signal-processing stages and tensor contract."""

from dataclasses import dataclass

import mne
import numpy as np

from pipeline.preprocessing.config import PreprocessingConfig


@dataclass(frozen=True)
class PreprocessingResult:
    tensor: np.ndarray
    epoch_starts_seconds: np.ndarray
    channel_order: tuple[str, ...]
    sfreq: float
    unit: str
    reference: str
    l_freq: float
    h_freq: float
    candidate_epochs: int
    retained_epochs: int
    rejected_epochs: int
    rejection_fraction: float
    source_duration_seconds: float
    retained_coverage_seconds: float


def covered_seconds(
    epoch_starts_seconds: np.ndarray,
    epoch_seconds: float,
    source_duration_seconds: float,
) -> float:
    if not len(epoch_starts_seconds):
        return 0.0
    intervals = sorted(
        (
            max(0.0, float(start)),
            min(source_duration_seconds, float(start) + epoch_seconds),
        )
        for start in epoch_starts_seconds
    )
    total = 0.0
    current_start, current_end = intervals[0]
    for start, end in intervals[1:]:
        if start <= current_end:
            current_end = max(current_end, end)
        else:
            total += current_end - current_start
            current_start, current_end = start, end
    return total + current_end - current_start


def preprocess_raw(
    raw: mne.io.BaseRaw,
    config: PreprocessingConfig,
) -> PreprocessingResult:
    processed = raw.copy().load_data()
    if tuple(processed.ch_names) != config.target_channels:
        raise ValueError("raw channel order does not match target contract")
    processed.set_eeg_reference("average", projection=False, verbose="ERROR")
    processed.filter(config.l_freq, config.h_freq, picks="eeg", verbose="ERROR")
    processed.resample(config.sfreq, verbose="ERROR")
    epochs = mne.make_fixed_length_epochs(
        processed,
        duration=config.epoch_seconds,
        overlap=config.overlap_seconds,
        preload=True,
        proj=False,
        reject_by_annotation=True,
        verbose="ERROR",
    )
    data_v = epochs.get_data(copy=True)
    expected_shape = (len(config.target_channels), config.samples_per_epoch)
    if data_v.shape[1:] != expected_shape:
        raise ValueError(f"unexpected epoch shape: {data_v.shape}")
    peak_to_peak_uv = np.ptp(data_v, axis=2).max(axis=1) * 1e6
    keep = peak_to_peak_uv <= config.reject_peak_to_peak_uv
    tensor = (data_v[keep] * 1e6).astype(np.float32)
    if not np.isfinite(tensor).all():
        raise ValueError("preprocessed tensor contains non-finite values")
    starts = (
        epochs.events[:, 0].astype(float) - float(processed.first_samp)
    ) / config.sfreq
    starts = starts[keep]
    candidate = len(data_v)
    retained = int(keep.sum())
    rejected = candidate - retained
    source_duration = float(raw.duration)
    return PreprocessingResult(
        tensor=tensor,
        epoch_starts_seconds=starts,
        channel_order=config.target_channels,
        sfreq=config.sfreq,
        unit="uV",
        reference="common-average",
        l_freq=config.l_freq,
        h_freq=config.h_freq,
        candidate_epochs=candidate,
        retained_epochs=retained,
        rejected_epochs=rejected,
        rejection_fraction=rejected / candidate if candidate else 1.0,
        source_duration_seconds=source_duration,
        retained_coverage_seconds=covered_seconds(
            starts,
            config.epoch_seconds,
            source_duration,
        ),
    )
