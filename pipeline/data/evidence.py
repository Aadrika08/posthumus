"""Committed v0.1 inventory and channel-compatibility evidence."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from pipeline.config.target_channels import TARGET_CHANNELS
from pipeline.data.registry import DatasetEntry

INVENTORY_PATH = Path(__file__).parent / "inventory_report.toml"
COMPATIBILITY_PATH = Path(__file__).parent / "channel_compatibility.toml"


@dataclass(frozen=True)
class InventoryRecord:
    participant_count: int
    channel_count: int
    channel_names: list[str]
    sampling_rates: list[float]
    reference: str
    montage: str
    units: list[str]
    quality_notes: str
    source_url: str


@dataclass(frozen=True)
class CompatibilityRecord:
    usable: bool
    present: list[str]
    missing: list[str]
    n_present: int
    n_missing: int
    fallback: str
    source_url: str
    channel_rules: dict[str, str]


def load_inventory(path: Path = INVENTORY_PATH) -> dict[str, InventoryRecord]:
    with path.open("rb") as handle:
        raw = tomllib.load(handle)
    return {dataset_id: InventoryRecord(**body) for dataset_id, body in raw.items()}


def load_compatibility(
    path: Path = COMPATIBILITY_PATH,
) -> dict[str, CompatibilityRecord]:
    with path.open("rb") as handle:
        raw = tomllib.load(handle)
    return {dataset_id: CompatibilityRecord(**body) for dataset_id, body in raw.items()}


def evidence_problems(
    registry: dict[str, DatasetEntry],
    inventory: dict[str, InventoryRecord],
    compatibility: dict[str, CompatibilityRecord],
) -> list[str]:
    problems: list[str] = []
    target = set(TARGET_CHANNELS)
    for dataset_id in registry:
        inv = inventory.get(dataset_id)
        compat = compatibility.get(dataset_id)
        if inv is None:
            problems.append(f"{dataset_id}: missing inventory")
        else:
            unavailable = registry[dataset_id].access == "unavailable"
            if unavailable:
                if inv.participant_count != 0 or inv.channel_count != 0:
                    problems.append(f"{dataset_id}: unavailable source must use zero counts")
            elif inv.participant_count < 1:
                problems.append(f"{dataset_id}: invalid participant count")
            if inv.channel_count != len(inv.channel_names):
                problems.append(f"{dataset_id}: channel count does not match named channels")
            if not unavailable and (
                not inv.channel_names or not inv.sampling_rates or not inv.units
            ):
                problems.append(f"{dataset_id}: incomplete signal inventory")
            if not inv.reference.strip() or not inv.montage.strip() or not inv.quality_notes.strip():
                problems.append(f"{dataset_id}: incomplete acquisition inventory")
            if not inv.source_url.startswith("https://"):
                problems.append(f"{dataset_id}: invalid inventory source")
        if compat is None:
            problems.append(f"{dataset_id}: missing compatibility")
        else:
            if set(compat.channel_rules) != target:
                problems.append(
                    f"{dataset_id}: channel rules do not cover the 14-channel target"
                )
            if compat.n_present != len(compat.present):
                problems.append(f"{dataset_id}: inconsistent present-channel count")
            if compat.n_missing != len(compat.missing):
                problems.append(f"{dataset_id}: inconsistent missing-channel count")
            if set(compat.present) | set(compat.missing) != target:
                problems.append(f"{dataset_id}: compatibility does not partition target channels")
            if not compat.fallback.strip() or not compat.source_url.startswith("https://"):
                problems.append(f"{dataset_id}: incomplete compatibility rationale")
    return problems
