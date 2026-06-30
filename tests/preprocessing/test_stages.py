import numpy as np
import mne

from pipeline.preprocessing.config import DEFAULT_CONFIG
from pipeline.preprocessing.stages import covered_seconds, preprocess_raw


def test_preprocess_raw_returns_locked_tensor_contract(normalized_counters_raw):
    result = preprocess_raw(normalized_counters_raw, DEFAULT_CONFIG)

    assert result.tensor.ndim == 3
    assert result.tensor.shape[1:] == (14, 512)
    assert result.tensor.dtype == np.float32
    assert result.channel_order == DEFAULT_CONFIG.target_channels
    assert result.sfreq == 128.0
    assert result.unit == "uV"
    assert result.reference == "common-average"
    assert result.l_freq == 0.5
    assert result.h_freq == 45.0
    assert np.isfinite(result.tensor).all()
    assert result.candidate_epochs == 4
    np.testing.assert_allclose(result.epoch_starts_seconds, [0.0, 2.0, 4.0, 6.0])
    assert result.retained_coverage_seconds == 10.0
    assert len(result.epoch_starts_seconds) == result.retained_epochs


def test_common_average_is_applied_per_sample(normalized_counters_raw):
    result = preprocess_raw(normalized_counters_raw, DEFAULT_CONFIG)

    channel_mean = result.tensor.mean(axis=1)
    assert np.max(np.abs(channel_mean)) < 1e-3


def test_epoch_is_rejected_when_any_channel_exceeds_threshold(
    normalized_counters_raw,
):
    normalized_counters_raw._data[0, 1000:1100] += 1500e-6

    result = preprocess_raw(normalized_counters_raw, DEFAULT_CONFIG)

    assert result.rejected_epochs >= 1
    assert result.retained_epochs + result.rejected_epochs == result.candidate_epochs


def test_filter_attenuates_60_hz_while_preserving_10_hz():
    sfreq = 500.0
    times = np.arange(int(sfreq * 20.0)) / sfreq
    signal = 10e-6 * np.sin(2 * np.pi * 10.0 * times)
    signal += 10e-6 * np.sin(2 * np.pi * 60.0 * times)
    data = np.zeros((14, len(times)))
    data[0] = signal
    raw = mne.io.RawArray(
        data,
        mne.create_info(
            list(DEFAULT_CONFIG.target_channels),
            sfreq=sfreq,
            ch_types="eeg",
        ),
        verbose="ERROR",
    )

    result = preprocess_raw(raw, DEFAULT_CONFIG)
    spectrum = np.abs(np.fft.rfft(result.tensor[2, 0]))
    frequencies = np.fft.rfftfreq(512, d=1 / DEFAULT_CONFIG.sfreq)
    at_10_hz = spectrum[np.argmin(np.abs(frequencies - 10.0))]
    at_60_hz = spectrum[np.argmin(np.abs(frequencies - 60.0))]

    assert at_60_hz < at_10_hz * 0.05


def test_preprocessing_is_deterministic(normalized_counters_raw):
    first = preprocess_raw(normalized_counters_raw, DEFAULT_CONFIG)
    second = preprocess_raw(normalized_counters_raw, DEFAULT_CONFIG)

    np.testing.assert_array_equal(first.tensor, second.tensor)
    np.testing.assert_array_equal(
        first.epoch_starts_seconds,
        second.epoch_starts_seconds,
    )


def test_covered_seconds_uses_the_union_of_overlapping_retained_epochs():
    assert covered_seconds(np.array([0.0, 2.0, 6.0]), 4.0, 10.0) == 10.0
    assert covered_seconds(np.array([0.0, 6.0]), 4.0, 10.0) == 8.0
