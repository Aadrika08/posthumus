from dataclasses import FrozenInstanceError

import pytest

from pipeline.config.target_channels import TARGET_CHANNELS
from pipeline.model.config import (
    FEATURE_ORDER,
    FREQUENCY_BANDS,
    MODEL_EMOTION_ORDER,
    ModelConfig,
)


def test_model_emotion_order_matches_corpus_contract():
    assert MODEL_EMOTION_ORDER == (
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


def test_feature_order_is_channel_major_with_five_bands():
    assert FREQUENCY_BANDS == {
        "delta": (1.0, 4.0),
        "theta": (4.0, 8.0),
        "alpha": (8.0, 14.0),
        "beta": (14.0, 31.0),
        "gamma": (31.0, 45.0),
    }
    assert tuple(FREQUENCY_BANDS) == ("delta", "theta", "alpha", "beta", "gamma")
    assert len(FEATURE_ORDER) == 70
    assert FEATURE_ORDER == tuple(
        f"{channel}:{band}"
        for channel in TARGET_CHANNELS
        for band in FREQUENCY_BANDS
    )
    assert FEATURE_ORDER[:5] == tuple(
        f"{TARGET_CHANNELS[0]}:{band}" for band in FREQUENCY_BANDS
    )
    assert FEATURE_ORDER[-5:] == tuple(
        f"{TARGET_CHANNELS[-1]}:{band}" for band in FREQUENCY_BANDS
    )


def test_model_config_defaults_match_v03_design():
    config = ModelConfig()

    assert config.epoch_seconds == 4.0
    assert config.random_seed == 23
    assert config.logistic_c_grid == (0.01, 0.1, 1.0, 10.0)
    assert config.reliability_bins == 10
    assert config.flagged_training_subjects == ("sub091",)


def test_model_config_is_frozen():
    config = ModelConfig()

    with pytest.raises(FrozenInstanceError):
        config.random_seed = 24
