"""Dataset adapters for the shared preprocessing pipeline."""

from dataclasses import dataclass
from pathlib import Path

import mne

from pipeline.config.target_channels import TARGET_CHANNELS

COUNTERS_PATTERN = "Subject??_[12].edf"
COUNTERS_ALIASES = {"T3": "T7", "T4": "T8"}
COUNTERS_ADAPTER_VERSION = "counters-v1"


@dataclass(frozen=True)
class AdapterProvenance:
    dataset_id: str
    recording_id: str
    source_path: str
    original_channels: tuple[str, ...]
    original_sfreq: float
    original_reference: str
    original_units: dict[str, str]
    aliases: dict[str, str]
    dropped_channels: tuple[str, ...]


@dataclass(frozen=True)
class LoadedRecording:
    raw: mne.io.BaseRaw
    provenance: AdapterProvenance


def normalize_counters_channels(
    raw: mne.io.BaseRaw,
) -> tuple[mne.io.BaseRaw, dict[str, str], list[str]]:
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
    return normalized, aliases, dropped


class CountersAdapter:
    dataset_id = "counters"
    version = COUNTERS_ADAPTER_VERSION

    def discover(self, dataset_root: Path) -> list[Path]:
        return sorted(dataset_root.glob(COUNTERS_PATTERN))

    def load(self, path: Path, raw_root: Path) -> LoadedRecording:
        raw = mne.io.read_raw_edf(
            path,
            preload=True,
            infer_types=True,
            verbose="ERROR",
        )
        original_channels = tuple(raw.ch_names)
        original_sfreq = float(raw.info["sfreq"])
        original_units = dict(raw._orig_units)
        normalized, aliases, dropped = normalize_counters_channels(raw)
        return LoadedRecording(
            raw=normalized,
            provenance=AdapterProvenance(
                dataset_id=self.dataset_id,
                recording_id=path.stem,
                source_path=str(path.relative_to(raw_root)),
                original_channels=original_channels,
                original_sfreq=original_sfreq,
                original_reference="interconnected-ear-reference",
                original_units=original_units,
                aliases=aliases,
                dropped_channels=tuple(dropped),
            ),
        )
