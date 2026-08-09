from pathlib import Path

import pytest

from pipeline.config.target_channels import TARGET_CHANNELS
from pipeline.preprocessing.adapters import (
    CountersAdapter,
    FacedAdapter,
    ImaginersAdapter,
    ListenersAdapter,
    LonelyAdapter,
    repair_faced_units,
    normalize_faced_channels,
    lonely_channels_sidecar,
    normalize_counters_channels,
    normalize_imaginers_label,
    normalize_imaginers_channels,
    normalize_listeners_channels,
    normalize_listeners_label,
    normalize_lonely_channels,
    read_bids_bad_channels,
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


def test_listeners_discovery_returns_recursive_edf_files(tmp_path: Path):
    direct = tmp_path / "ds002722" / "sub-01" / "eeg" / "sub-01_task-run1_eeg.edf"
    nested = (
        tmp_path
        / "ds002724"
        / "sub-15"
        / "ses-2"
        / "eeg"
        / "sub-15_ses-2_task-run1_eeg.edf"
    )
    ignored = tmp_path / "ds002722" / "sub-01" / "eeg" / "sub-01_task-run1_eeg.json"
    for path in (direct, nested, ignored):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    assert ListenersAdapter().discover(tmp_path) == [direct, nested]


def test_listeners_label_normalization_restores_fp_case():
    assert normalize_listeners_label("FP1") == "Fp1"
    assert normalize_listeners_label("FP2") == "Fp2"
    assert normalize_listeners_label("T7") == "T7"
    assert normalize_listeners_label("POz") == "POz"


def test_listeners_channel_normalization_orders_target(listeners_raw):
    normalized, aliases, dropped, target_units = normalize_listeners_channels(
        listeners_raw,
    )

    assert normalized.ch_names == TARGET_CHANNELS
    assert aliases["FP1"] == "Fp1"
    assert aliases["FP2"] == "Fp2"
    assert "ECG" in dropped
    assert "GSR" in dropped
    assert target_units == {channel: "µV" for channel in TARGET_CHANNELS}


FACED_ARCHIVE = Path("pipeline/data/raw/faced/Data.zip")
requires_faced = pytest.mark.skipif(
    not FACED_ARCHIVE.exists(),
    reason="ignored FACED archive is unavailable",
)


@requires_faced
def test_faced_discovery_returns_subject_bdfs_inside_zip():
    paths = FacedAdapter().discover(FACED_ARCHIVE.parent)

    assert len(paths) == 123
    assert paths[0].as_posix() == "Data/sub000/data.bdf"
    assert paths[-1].as_posix() == "Data/sub122/data.bdf"


def test_faced_channel_normalization_maps_legacy_temporal_names_and_orders_target(
    faced_raw,
):
    normalized, aliases, dropped, target_units = normalize_faced_channels(faced_raw)

    assert normalized.ch_names == TARGET_CHANNELS
    assert aliases == {"T3": "T7", "T4": "T8"}
    assert "A1" in dropped
    assert "A2" in dropped
    assert "T5" in dropped
    assert "T6" in dropped
    assert target_units == {channel: "µV" for channel in TARGET_CHANNELS}


def test_faced_channel_normalization_treats_header_na_units_as_microvolts(
    faced_raw,
):
    faced_raw._orig_units = {channel: "n/a" for channel in faced_raw.ch_names}

    _, _, _, target_units = normalize_faced_channels(faced_raw)

    assert target_units == {channel: "µV" for channel in TARGET_CHANNELS}


def test_faced_unit_repair_converts_header_na_microvolt_values_to_volts(
    faced_raw,
):
    original = faced_raw.get_data().copy()
    faced_raw._data *= 1e6
    faced_raw._orig_units = {channel: "n/a" for channel in faced_raw.ch_names}

    repaired = repair_faced_units(faced_raw)

    assert repaired._orig_units == {channel: "µV" for channel in faced_raw.ch_names}
    assert repaired.get_data().copy() == pytest.approx(original)


def test_faced_recording_id_uses_subject_id():
    adapter = FacedAdapter()

    assert adapter.recording_id(Path("Data/sub042/data.bdf"), Path("pipeline/data/raw")) == "sub042"


def test_lonely_discovery_returns_bdf_files_and_ignores_partials(tmp_path: Path):
    bdf = (
        tmp_path
        / "ds007827"
        / "sub-01"
        / "eeg"
        / "sub-01_task-RovingOddball_eeg.bdf"
    )
    partial = bdf.with_suffix(".bdf.part")
    sidecar = bdf.with_name("sub-01_task-RovingOddball_channels.tsv")
    for path in (bdf, partial, sidecar):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    assert LonelyAdapter().discover(tmp_path) == [bdf]


def test_lonely_channel_normalization_orders_target_and_preserves_target_bads(
    lonely_raw,
):
    normalized, aliases, dropped, target_units = normalize_lonely_channels(lonely_raw)

    assert normalized.ch_names == TARGET_CHANNELS
    assert aliases["Fp1"] == "Fp1"
    assert "vEOG-0" in dropped
    assert "ECG1" in dropped
    assert "Status" in dropped
    assert normalized.info["bads"] == ["O2"]
    assert target_units == {channel: "µV" for channel in TARGET_CHANNELS}


def test_lonely_sidecar_path_points_to_openneuro_metadata():
    raw_root = Path("pipeline/data/raw")
    recording = (
        raw_root
        / "lonely"
        / "ds007827"
        / "sub-01"
        / "eeg"
        / "sub-01_task-RovingOddball_eeg.bdf"
    )

    assert lonely_channels_sidecar(recording, raw_root) == (
        raw_root
        / "openneuro-meta"
        / "ds007827"
        / "sub-01"
        / "eeg"
        / "sub-01_task-RovingOddball_channels.tsv"
    )


def test_read_bids_bad_channels_returns_bad_rows(tmp_path: Path):
    sidecar = tmp_path / "channels.tsv"
    sidecar.write_text(
        "name\ttype\tunits\tstatus\n"
        "Fp1\tEEG\tµV\tgood\n"
        "O2\tEEG\tµV\tbad\n"
        "vEOG-0\tEEG\tµV\tbad\n",
    )

    assert read_bids_bad_channels(sidecar) == ("O2", "vEOG-0")
