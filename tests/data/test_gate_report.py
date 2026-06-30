import hashlib
from pathlib import Path

from pipeline.data.evidence import CompatibilityRecord, InventoryRecord
from pipeline.data.gate_report import gate_report
from pipeline.data.registry import DatasetEntry
from pipeline.data.rights import RightsRecord


def test_committed_gate_has_valid_contract_and_evidence(tmp_path: Path):
    report = gate_report(tmp_path, verify_data=False)

    assert report["contract_ready"] is True
    assert report["rights_ready"] is True
    assert report["evidence_ready"] is True
    assert report["release_ready"] is False
    assert report["eligible_cohorts"] == [
        "counters",
        "imaginers",
        "listeners",
        "lonely",
    ]


def test_release_gate_reports_account_gated_training_blockers(tmp_path: Path):
    report = gate_report(tmp_path, verify_data=True)

    assert report["release_ready"] is False
    assert report["data_problems"]["faced"] == ["unverified manifest: faced"]
    assert "deap" not in report["data_problems"]
    assert "deap" not in report["required_datasets"]
    assert report["deferred_datasets"] == ["deap"]


def test_release_gate_can_pass_with_complete_fixture(tmp_path: Path):
    raw_root = tmp_path / "raw"
    manifest_root = tmp_path / "evidence"
    manifests = manifest_root / "manifests"
    manifests.mkdir(parents=True)
    payload = b"verified"
    digest = hashlib.sha256(payload).hexdigest()
    registry = {}
    ledger = {}
    inventory = {}
    compatibility = {}
    for dataset_id, kind in (("faced", "training"), ("pilot", "projection")):
        dataset_root = raw_root / dataset_id
        dataset_root.mkdir(parents=True)
        (dataset_root / "sample.bin").write_bytes(payload)
        (manifests / f"{dataset_id}.tsv").write_text(
            "path\talgorithm\tdigest\tsize\n"
            f"sample.bin\tsha256\t{digest}\t{len(payload)}\n"
        )
        registry[dataset_id] = DatasetEntry(
            id=dataset_id,
            kind=kind,
            source=dataset_id,
            url="https://example.test",
            files=[],
            version="1",
            local_dir=dataset_id,
            manifest=f"manifests/{dataset_id}.tsv",
            access="public",
            scope="fixture",
        )
        ledger[dataset_id] = RightsRecord(
            available=True,
            rights_ok=kind == "projection",
            license="fixture",
            redistribution_note="fixture",
            decision="go" if kind == "projection" else "no-go",
            reviewed_on="2026-06-22",
            source_url="https://example.test",
            artistic_display=kind == "projection",
            derivative_text=kind == "projection",
            waveform_redistribution=kind == "projection",
            basis="fixture",
        )
        inventory[dataset_id] = InventoryRecord(
            participant_count=1,
            channel_count=1,
            channel_names=["Fp1"],
            sampling_rates=[128.0],
            reference="fixture",
            montage="fixture",
            units=["uV"],
            quality_notes="fixture",
            source_url="https://example.test",
        )
        channel_rules = {
            channel: "direct"
            for channel in (
                "Fp1", "Fp2", "F3", "F4", "F7", "F8", "C3",
                "C4", "T7", "T8", "P3", "P4", "O1", "O2",
            )
        }
        compatibility[dataset_id] = CompatibilityRecord(
            usable=True,
            present=list(channel_rules),
            missing=[],
            n_present=14,
            n_missing=0,
            fallback="fixture",
            source_url="https://example.test",
            channel_rules=channel_rules,
        )

    report = gate_report(
        raw_root,
        verify_data=True,
        registry=registry,
        ledger=ledger,
        inventory=inventory,
        compatibility=compatibility,
        manifest_root=manifest_root,
    )

    assert report["data_problems"] == {}
    assert report["release_ready"] is True
