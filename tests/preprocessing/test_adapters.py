from pathlib import Path

import pytest

from pipeline.config.target_channels import TARGET_CHANNELS
from pipeline.preprocessing.adapters import (
    CountersAdapter,
    ImaginersAdapter,
    normalize_counters_channels,
    normalize_imaginers_label,
    normalize_imaginers_channels,
)


def test_discovery_only_returns_subject_edf_files(tmp_path: Path):
    for name in ("Subject00_1.edf", "Subject00_2.edf", "README.txt", "other.edf"):
        (tmp_path / name).touch()

    assert [path.name for path in CountersAdapter().discover(tmp_path)] == [
        "Subject00_1.edf",
        "Subject00_2.edf",
    ]


def test_channel_normalization_maps_legacy_temporal_names_and_orders_target(counters_raw):
    normalized, aliases, dropped, target_units = normalize_counters_channels(counters_raw)

    assert normalized.ch_names == TARGET_CHANNELS
    assert aliases == {"T3": "T7", "T4": "T8"}
    assert dropped == ["ECG"]
    assert target_units == {channel: "µV" for channel in TARGET_CHANNELS}


def test_channel_normalization_rejects_a_missing_target(counters_raw):
    counters_raw.drop_channels(["O2"])

    with pytest.raises(ValueError, match="missing target channels: O2"):
        normalize_counters_channels(counters_raw)


def test_imaginers_discovery_returns_nested_edf_files(tmp_path: Path):
    for name in ("S001R01.edf", "S001R01.edf.event", "index.html"):
        path = tmp_path / "S001" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    (tmp_path / "README.txt").touch()

    assert [path.as_posix() for path in ImaginersAdapter().discover(tmp_path)] == [
        (tmp_path / "S001" / "S001R01.edf").as_posix(),
    ]


def test_imaginers_label_normalization_strips_punctuation_and_restores_case():
    assert normalize_imaginers_label("Fp1.") == "Fp1"
    assert normalize_imaginers_label("C3..") == "C3"
    assert normalize_imaginers_label("Fcz.") == "FCz"
    assert normalize_imaginers_label("Po8.") == "PO8"


def test_imaginers_channel_normalization_orders_target(imaginers_raw):
    normalized, aliases, dropped, target_units = normalize_imaginers_channels(imaginers_raw)

    assert normalized.ch_names == TARGET_CHANNELS
    assert aliases["Fp1."] == "Fp1"
    assert aliases["C3.."] == "C3"
    assert "Fc5." in dropped
    assert target_units == {channel: "µV" for channel in TARGET_CHANNELS}
