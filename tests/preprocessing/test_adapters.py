from pathlib import Path

import pytest

from pipeline.config.target_channels import TARGET_CHANNELS
from pipeline.preprocessing.adapters import (
    CountersAdapter,
    normalize_counters_channels,
)


def test_discovery_only_returns_subject_edf_files(tmp_path: Path):
    for name in ("Subject00_1.edf", "Subject00_2.edf", "README.txt", "other.edf"):
        (tmp_path / name).touch()

    assert [path.name for path in CountersAdapter().discover(tmp_path)] == [
        "Subject00_1.edf",
        "Subject00_2.edf",
    ]


def test_channel_normalization_maps_legacy_temporal_names_and_orders_target(counters_raw):
    normalized, aliases, dropped = normalize_counters_channels(counters_raw)

    assert normalized.ch_names == TARGET_CHANNELS
    assert aliases == {"T3": "T7", "T4": "T8"}
    assert dropped == ["ECG"]


def test_channel_normalization_rejects_a_missing_target(counters_raw):
    counters_raw.drop_channels(["O2"])

    with pytest.raises(ValueError, match="missing target channels: O2"):
        normalize_counters_channels(counters_raw)
