import pytest

from pipeline.config.target_channels import TARGET_CHANNELS
from pipeline.preprocessing.config import DEFAULT_CONFIG, PreprocessingConfig


def test_default_config_locks_v02_tensor_contract():
    assert DEFAULT_CONFIG.target_channels == tuple(TARGET_CHANNELS)
    assert DEFAULT_CONFIG.l_freq == 0.5
    assert DEFAULT_CONFIG.h_freq == 45.0
    assert DEFAULT_CONFIG.sfreq == 128.0
    assert DEFAULT_CONFIG.epoch_seconds == 4.0
    assert DEFAULT_CONFIG.overlap_seconds == 2.0
    assert DEFAULT_CONFIG.samples_per_epoch == 512
    assert DEFAULT_CONFIG.reject_peak_to_peak_uv == 1000.0
    assert DEFAULT_CONFIG.max_dataset_rejection_fraction == 0.20
    assert DEFAULT_CONFIG.random_seed == 23


def test_config_rejects_non_integral_epoch_sample_count():
    with pytest.raises(ValueError, match="integral sample count"):
        PreprocessingConfig(sfreq=127.4)
