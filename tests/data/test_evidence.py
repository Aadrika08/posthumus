from pathlib import Path

from pipeline.config.target_channels import TARGET_CHANNELS
from pipeline.data.evidence import (
    evidence_problems,
    load_compatibility,
    load_inventory,
)
from pipeline.data.registry import load_registry


def _write_inventory(path: Path, dataset_ids: set[str]) -> None:
    blocks = []
    for dataset_id in sorted(dataset_ids):
        blocks.append(
            f"""
[{dataset_id}]
participant_count = 1
channel_names = ["Fp1"]
sampling_rates = [128.0]
reference = "documented reference"
montage = "10-20"
units = ["uV"]
quality_notes = "Official metadata reviewed."
source_url = "https://example.test/{dataset_id}"
""".strip()
        )
    path.write_text("\n\n".join(blocks))


def _write_compatibility(path: Path, dataset_ids: set[str]) -> None:
    blocks = []
    rules = "\n".join(f'{channel} = "direct"' for channel in TARGET_CHANNELS)
    for dataset_id in sorted(dataset_ids):
        blocks.append(
            f"""
[{dataset_id}]
usable = true
present = {TARGET_CHANNELS!r}
missing = []
n_present = 14
n_missing = 0
fallback = "No fallback required."
source_url = "https://example.test/{dataset_id}"

[{dataset_id}.channel_rules]
{rules}
""".strip().replace("'", '"')
        )
    path.write_text("\n\n".join(blocks))


def test_complete_inventory_and_compatibility_have_no_problems(tmp_path: Path):
    registry = load_registry()
    inventory_path = tmp_path / "inventory.toml"
    compatibility_path = tmp_path / "compatibility.toml"
    _write_inventory(inventory_path, set(registry))
    _write_compatibility(compatibility_path, set(registry))

    assert evidence_problems(
        registry,
        load_inventory(inventory_path),
        load_compatibility(compatibility_path),
    ) == []


def test_missing_dataset_evidence_is_reported(tmp_path: Path):
    registry = load_registry()
    dataset_ids = set(registry) - {"watchers"}
    inventory_path = tmp_path / "inventory.toml"
    compatibility_path = tmp_path / "compatibility.toml"
    _write_inventory(inventory_path, dataset_ids)
    _write_compatibility(compatibility_path, dataset_ids)

    problems = evidence_problems(
        registry,
        load_inventory(inventory_path),
        load_compatibility(compatibility_path),
    )

    assert "watchers: missing inventory" in problems
    assert "watchers: missing compatibility" in problems


def test_every_target_channel_requires_an_explicit_rule(tmp_path: Path):
    registry = load_registry()
    inventory_path = tmp_path / "inventory.toml"
    compatibility_path = tmp_path / "compatibility.toml"
    _write_inventory(inventory_path, set(registry))
    _write_compatibility(compatibility_path, set(registry))
    text = compatibility_path.read_text().replace('O2 = "direct"', "", 1)
    compatibility_path.write_text(text)

    problems = evidence_problems(
        registry,
        load_inventory(inventory_path),
        load_compatibility(compatibility_path),
    )

    assert "counters: channel rules do not cover the 14-channel target" in problems
