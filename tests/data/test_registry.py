# tests/data/test_registry.py
import hashlib
from pathlib import Path

from pipeline.data.registry import (
    DatasetEntry,
    FileSpec,
    load_registry,
    verify_dataset,
    verify_file,
    verify_registered_dataset,
)


def test_registry_loads_all_nine_datasets():
    reg = load_registry()
    # 7 projection cohorts + faced + deap
    assert set(reg) >= {"faced", "deap", "sleepers", "counters", "imaginers",
                        "watchers", "lonely", "listeners", "recovered"}
    assert reg["watchers"].version == "1.0.0"
    assert reg["watchers"].local_dir == "watchers"
    assert reg["watchers"].manifest == "manifests/watchers.tsv"
    assert reg["faced"].release_required is True
    assert reg["deap"].release_required is False


def test_verify_file_matches_sha256(tmp_path):
    f = tmp_path / "x.bin"
    f.write_bytes(b"hello")
    digest = hashlib.sha256(b"hello").hexdigest()
    assert verify_file(f, digest) is True
    assert verify_file(f, "0" * 64) is False


def test_verify_dataset_reports_missing(tmp_path):
    entry = DatasetEntry(
        "watchers",
        "projection",
        "RSVP",
        "https://example.test",
        [FileSpec("rsvp.zip", "0" * 64)],
    )
    missing = verify_dataset(entry, tmp_path)  # nothing downloaded
    assert len(missing) == len(entry.files)


def test_verify_dataset_rejects_present_file_with_empty_checksum(tmp_path):
    entry = DatasetEntry(
        "watchers",
        "projection",
        "RSVP",
        "https://example.test",
        [FileSpec("rsvp.zip", "")],
    )
    dataset_dir = tmp_path / entry.id
    dataset_dir.mkdir()
    for spec in entry.files:
        (dataset_dir / spec.name).write_bytes(b"present but not verified")

    assert verify_dataset(entry, tmp_path) == [
        f"unverified checksum: {entry.id}/{spec.name}" for spec in entry.files
    ]


def test_registered_dataset_uses_committed_manifest(tmp_path: Path):
    payload = b"verified"
    dataset_root = tmp_path / "watchers"
    dataset_root.mkdir()
    (dataset_root / "sample.edf").write_bytes(payload)
    manifest_dir = tmp_path / "manifests"
    manifest_dir.mkdir()
    digest = hashlib.sha256(payload).hexdigest()
    (manifest_dir / "watchers.tsv").write_text(
        "path\talgorithm\tdigest\tsize\n"
        f"sample.edf\tsha256\t{digest}\t{len(payload)}\n"
    )
    entry = DatasetEntry(
        id="watchers",
        kind="projection",
        source="RSVP",
        url="https://example.test",
        files=[],
        version="1.0.0",
        local_dir="watchers",
        manifest="manifests/watchers.tsv",
    )

    assert verify_registered_dataset(entry, tmp_path, tmp_path) == []


def test_registered_dataset_without_manifest_is_unverified(tmp_path: Path):
    entry = DatasetEntry(
        id="faced",
        kind="training",
        source="FACED",
        url="https://example.test",
        files=[],
    )

    assert verify_registered_dataset(entry, tmp_path, tmp_path) == [
        "unverified manifest: faced"
    ]
