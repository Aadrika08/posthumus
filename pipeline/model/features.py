"""Differential-entropy feature extraction for v0.3."""

import math

import numpy as np
from scipy.signal import butter, sosfiltfilt

from pipeline.model.config import FEATURE_ORDER, FREQUENCY_BANDS

MIN_VARIANCE = 1e-12


def _validate_tensor(tensor: np.ndarray) -> None:
    if tensor.ndim != 3 or tensor.shape[1:] != (14, 512):
        raise ValueError(f"expected tensor shape [epochs, 14, 512], got {tensor.shape}")
    if not np.isfinite(tensor).all():
        raise ValueError("input tensor contains non-finite values")


def _validate_sfreq(sfreq: float) -> float:
    value = float(sfreq)
    if not math.isfinite(value) or value <= 0:
        raise ValueError("sampling frequency must be positive and finite")
    highest_band_edge = max(high for _, high in FREQUENCY_BANDS.values())
    if highest_band_edge >= value / 2:
        raise ValueError("sampling frequency is too low for configured bands")
    return value


def differential_entropy_features(
    tensor: np.ndarray,
    sfreq: float,
) -> tuple[np.ndarray, tuple[str, ...]]:
    _validate_tensor(tensor)
    sampling_frequency = _validate_sfreq(sfreq)
    features = np.empty((tensor.shape[0], len(FEATURE_ORDER)), dtype=np.float64)
    column = 0
    for channel_index in range(tensor.shape[1]):
        channel_data = tensor[:, channel_index, :]
        for low, high in FREQUENCY_BANDS.values():
            sos = butter(
                4,
                (low, high),
                btype="bandpass",
                fs=sampling_frequency,
                output="sos",
            )
            filtered = sosfiltfilt(sos, channel_data, axis=-1)
            variance = np.maximum(np.var(filtered, axis=-1), MIN_VARIANCE)
            features[:, column] = 0.5 * np.log(2.0 * math.pi * math.e * variance)
            column += 1
    if not np.isfinite(features).all():
        raise ValueError("feature matrix contains non-finite values")
    return features, FEATURE_ORDER
