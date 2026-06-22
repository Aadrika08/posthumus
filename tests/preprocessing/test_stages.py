import numpy as np

from pipeline.preprocessing.config import DEFAULT_CONFIG
from pipeline.preprocessing.stages import preprocess_raw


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
    assert len(result.epoch_starts_seconds) == result.retained_epochs


def test_common_average_is_applied_per_sample(normalized_counters_raw):
    result = preprocess_raw(normalized_counters_raw, DEFAULT_CONFIG)

    channel_mean = result.tensor.mean(axis=1)
    assert np.max(np.abs(channel_mean)) < 1e-3


def test_epoch_is_rejected_when_any_channel_exceeds_threshold(
    normalized_counters_raw,
):
    normalized_counters_raw._data[0, 1000:1100] += 300e-6

    result = preprocess_raw(normalized_counters_raw, DEFAULT_CONFIG)

    assert result.rejected_epochs >= 1
    assert result.retained_epochs + result.rejected_epochs == result.candidate_epochs
