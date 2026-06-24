"""Dataset adapters for the shared preprocessing pipeline."""

import csv
from dataclasses import dataclass
from pathlib import Path

import mne

from pipeline.config.target_channels import TARGET_CHANNELS

COUNTERS_PATTERN = "Subject??_[12].edf"
COUNTERS_ALIASES = {"T3": "T7", "T4": "T8"}
COUNTERS_ADAPTER_VERSION = "counters-v1"
IMAGINERS_PATTERN = "S???/S???R??.edf"
IMAGINERS_ADAPTER_VERSION = "imaginers-v1"
LISTENERS_PATTERN = "*.edf"
LISTENERS_ADAPTER_VERSION = "listeners-v1"
LONELY_PATTERN = "ds007827/sub-*/eeg/*_eeg.bdf"
LONELY_ADAPTER_VERSION = "lonely-v1"
LONELY_EOG_CHANNELS = ("vEOG-0", "vEOG-1", "hEOG-0", "hEOG-1")


@dataclass(frozen=True)
class AdapterProvenance:
    dataset_id: str
    recording_id: str
    source_path: str
    manifest_path: str
    original_channels: tuple[str, ...]
    original_sfreq: float
    original_reference: str
    original_units: dict[str, str]
    target_units: dict[str, str]
    aliases: dict[str, str]
    dropped_channels: tuple[str, ...]


@dataclass(frozen=True)
class LoadedRecording:
    raw: mne.io.BaseRaw
    provenance: AdapterProvenance


def _channel_units_by_name(raw: mne.io.BaseRaw) -> dict[str, str]:
    channel_types = dict(zip(raw.ch_names, raw.get_channel_types(), strict=True))
    return {
        channel: raw._orig_units.get(
            channel,
            "µV" if channel_types[channel] == "eeg" else "",
        )
        for channel in raw.ch_names
    }


def normalize_counters_channels(
    raw: mne.io.BaseRaw,
) -> tuple[mne.io.BaseRaw, dict[str, str], list[str], dict[str, str]]:
    normalized = raw.copy()
    aliases = {
        old: new for old, new in COUNTERS_ALIASES.items() if old in normalized.ch_names
    }
    normalized.rename_channels(aliases)
    missing = [name for name in TARGET_CHANNELS if name not in normalized.ch_names]
    if missing:
        raise ValueError(f"missing target channels: {', '.join(missing)}")
    dropped = [name for name in normalized.ch_names if name not in TARGET_CHANNELS]
    normalized.pick(TARGET_CHANNELS)
    if normalized.ch_names != TARGET_CHANNELS:
        normalized.reorder_channels(TARGET_CHANNELS)
    original_units = _channel_units_by_name(raw)
    inverse_aliases = {new: old for old, new in aliases.items()}
    target_units = {
        channel: original_units.get(inverse_aliases.get(channel, channel), "")
        for channel in TARGET_CHANNELS
    }
    return normalized, aliases, dropped, target_units


def normalize_imaginers_label(label: str) -> str:
    clean = "".join(character for character in label if character.isalnum())
    upper = clean.upper()
    for prefix in ("AF", "FC", "FT", "CP", "TP", "PO"):
        if upper.startswith(prefix):
            suffix = upper[2:]
            return prefix + ("z" if suffix == "Z" else suffix)
    if upper.startswith("FP"):
        return "Fp" + upper[2:]
    if upper.startswith(("F", "C", "P", "O", "I")):
        return upper[0] + upper[1:].lower()
    return upper


def normalize_imaginers_channels(
    raw: mne.io.BaseRaw,
) -> tuple[mne.io.BaseRaw, dict[str, str], list[str], dict[str, str]]:
    normalized = raw.copy()
    aliases = {channel: normalize_imaginers_label(channel) for channel in raw.ch_names}
    normalized.rename_channels(aliases)
    missing = [name for name in TARGET_CHANNELS if name not in normalized.ch_names]
    if missing:
        raise ValueError(f"missing target channels: {', '.join(missing)}")
    dropped = [name for name in raw.ch_names if aliases[name] not in TARGET_CHANNELS]
    normalized.pick(TARGET_CHANNELS)
    if normalized.ch_names != TARGET_CHANNELS:
        normalized.reorder_channels(TARGET_CHANNELS)
    original_units = _channel_units_by_name(raw)
    inverse_aliases = {new: old for old, new in aliases.items()}
    target_units = {
        channel: original_units.get(inverse_aliases.get(channel, channel), "")
        for channel in TARGET_CHANNELS
    }
    return normalized, aliases, dropped, target_units


def normalize_listeners_label(label: str) -> str:
    return normalize_imaginers_label(label)


def normalize_listeners_channels(
    raw: mne.io.BaseRaw,
) -> tuple[mne.io.BaseRaw, dict[str, str], list[str], dict[str, str]]:
    normalized = raw.copy()
    aliases = {channel: normalize_listeners_label(channel) for channel in raw.ch_names}
    normalized.rename_channels(aliases)
    missing = [name for name in TARGET_CHANNELS if name not in normalized.ch_names]
    if missing:
        raise ValueError(f"missing target channels: {', '.join(missing)}")
    dropped = [name for name in raw.ch_names if aliases[name] not in TARGET_CHANNELS]
    normalized.pick(TARGET_CHANNELS)
    if normalized.ch_names != TARGET_CHANNELS:
        normalized.reorder_channels(TARGET_CHANNELS)
    original_units = _channel_units_by_name(raw)
    inverse_aliases = {new: old for old, new in aliases.items()}
    target_units = {
        channel: original_units.get(inverse_aliases.get(channel, channel), "")
        for channel in TARGET_CHANNELS
    }
    return normalized, aliases, dropped, target_units


def normalize_lonely_label(label: str) -> str:
    return normalize_imaginers_label(label)


def normalize_lonely_channels(
    raw: mne.io.BaseRaw,
) -> tuple[mne.io.BaseRaw, dict[str, str], list[str], dict[str, str]]:
    normalized = raw.copy()
    aliases = {channel: normalize_lonely_label(channel) for channel in raw.ch_names}
    normalized.rename_channels(aliases)
    missing = [name for name in TARGET_CHANNELS if name not in normalized.ch_names]
    if missing:
        raise ValueError(f"missing target channels: {', '.join(missing)}")
    dropped = [name for name in raw.ch_names if aliases[name] not in TARGET_CHANNELS]
    normalized.pick(TARGET_CHANNELS)
    if normalized.ch_names != TARGET_CHANNELS:
        normalized.reorder_channels(TARGET_CHANNELS)
    original_units = _channel_units_by_name(raw)
    inverse_aliases = {new: old for old, new in aliases.items()}
    target_units = {
        channel: original_units.get(inverse_aliases.get(channel, channel), "")
        for channel in TARGET_CHANNELS
    }
    return normalized, aliases, dropped, target_units


def lonely_channels_sidecar(path: Path, raw_root: Path) -> Path:
    dataset_root = raw_root / "lonely"
    manifest_path = path.relative_to(dataset_root)
    channels_name = path.name.replace("_eeg.bdf", "_channels.tsv")
    return raw_root / "openneuro-meta" / manifest_path.with_name(channels_name)


def read_bids_bad_channels(channels_tsv: Path) -> tuple[str, ...]:
    if not channels_tsv.exists():
        return ()
    with channels_tsv.open(newline="") as handle:
        rows = csv.DictReader(handle, delimiter="\t")
        return tuple(
            row["name"]
            for row in rows
            if row.get("status", "").casefold() == "bad"
        )


class CountersAdapter:
    dataset_id = "counters"
    version = COUNTERS_ADAPTER_VERSION

    def discover(self, dataset_root: Path) -> list[Path]:
        return sorted(dataset_root.glob(COUNTERS_PATTERN))

    def recording_id(self, path: Path, raw_root: Path) -> str:
        return path.stem

    def load(self, path: Path, raw_root: Path) -> LoadedRecording:
        raw = mne.io.read_raw_edf(
            path,
            preload=True,
            infer_types=True,
            verbose="ERROR",
        )
        original_channels = tuple(raw.ch_names)
        original_sfreq = float(raw.info["sfreq"])
        original_units = _channel_units_by_name(raw)
        normalized, aliases, dropped, target_units = normalize_counters_channels(raw)
        return LoadedRecording(
            raw=normalized,
            provenance=AdapterProvenance(
                dataset_id=self.dataset_id,
                recording_id=path.stem,
                source_path=str(path.relative_to(raw_root)),
                manifest_path=path.name,
                original_channels=original_channels,
                original_sfreq=original_sfreq,
                original_reference="interconnected-ear-reference",
                original_units=original_units,
                target_units=target_units,
                aliases=aliases,
                dropped_channels=tuple(dropped),
            ),
        )


class ImaginersAdapter:
    dataset_id = "imaginers"
    version = IMAGINERS_ADAPTER_VERSION

    def discover(self, dataset_root: Path) -> list[Path]:
        return sorted(dataset_root.glob(IMAGINERS_PATTERN))

    def recording_id(self, path: Path, raw_root: Path) -> str:
        return path.stem

    def load(self, path: Path, raw_root: Path) -> LoadedRecording:
        raw = mne.io.read_raw_edf(
            path,
            preload=True,
            infer_types=True,
            verbose="ERROR",
        )
        original_channels = tuple(raw.ch_names)
        original_sfreq = float(raw.info["sfreq"])
        original_units = _channel_units_by_name(raw)
        normalized, aliases, dropped, target_units = normalize_imaginers_channels(raw)
        dataset_root = raw_root / self.dataset_id
        return LoadedRecording(
            raw=normalized,
            provenance=AdapterProvenance(
                dataset_id=self.dataset_id,
                recording_id=path.stem,
                source_path=str(path.relative_to(raw_root)),
                manifest_path=str(path.relative_to(dataset_root)),
                original_channels=original_channels,
                original_sfreq=original_sfreq,
                original_reference="BCI2000-acquisition-reference",
                original_units=original_units,
                target_units=target_units,
                aliases=aliases,
                dropped_channels=tuple(dropped),
            ),
        )


class ListenersAdapter:
    dataset_id = "listeners"
    version = LISTENERS_ADAPTER_VERSION

    def discover(self, dataset_root: Path) -> list[Path]:
        return sorted(dataset_root.rglob(LISTENERS_PATTERN))

    def recording_id(self, path: Path, raw_root: Path) -> str:
        dataset_root = raw_root / self.dataset_id
        return str(path.relative_to(dataset_root).with_suffix(""))

    def load(self, path: Path, raw_root: Path) -> LoadedRecording:
        raw = mne.io.read_raw_edf(
            path,
            preload=True,
            infer_types=True,
            verbose="ERROR",
        )
        original_channels = tuple(raw.ch_names)
        original_sfreq = float(raw.info["sfreq"])
        original_units = _channel_units_by_name(raw)
        normalized, aliases, dropped, target_units = normalize_listeners_channels(raw)
        dataset_root = raw_root / self.dataset_id
        return LoadedRecording(
            raw=normalized,
            provenance=AdapterProvenance(
                dataset_id=self.dataset_id,
                recording_id=self.recording_id(path, raw_root),
                source_path=str(path.relative_to(raw_root)),
                manifest_path=str(path.relative_to(dataset_root)),
                original_channels=original_channels,
                original_sfreq=original_sfreq,
                original_reference="FCz-acquisition-reference",
                original_units=original_units,
                target_units=target_units,
                aliases=aliases,
                dropped_channels=tuple(dropped),
            ),
        )


class LonelyAdapter:
    dataset_id = "lonely"
    version = LONELY_ADAPTER_VERSION

    def discover(self, dataset_root: Path) -> list[Path]:
        return sorted(dataset_root.glob(LONELY_PATTERN))

    def recording_id(self, path: Path, raw_root: Path) -> str:
        dataset_root = raw_root / self.dataset_id
        return str(path.relative_to(dataset_root).with_suffix(""))

    def load(self, path: Path, raw_root: Path) -> LoadedRecording:
        raw = mne.io.read_raw_bdf(
            path,
            eog=LONELY_EOG_CHANNELS,
            preload=False,
            infer_types=True,
            verbose="ERROR",
        )
        original_channels = tuple(raw.ch_names)
        original_sfreq = float(raw.info["sfreq"])
        original_units = _channel_units_by_name(raw)
        bad_channels = read_bids_bad_channels(lonely_channels_sidecar(path, raw_root))
        raw.info["bads"] = [channel for channel in bad_channels if channel in raw.ch_names]
        normalized, aliases, dropped, target_units = normalize_lonely_channels(raw)
        dataset_root = raw_root / self.dataset_id
        return LoadedRecording(
            raw=normalized,
            provenance=AdapterProvenance(
                dataset_id=self.dataset_id,
                recording_id=self.recording_id(path, raw_root),
                source_path=str(path.relative_to(raw_root)),
                manifest_path=str(path.relative_to(dataset_root)),
                original_channels=original_channels,
                original_sfreq=original_sfreq,
                original_reference="BioSemi-CMS-DRL; BIDS-EEGReference-n/a",
                original_units=original_units,
                target_units=target_units,
                aliases=aliases,
                dropped_channels=tuple(dropped),
            ),
        )
