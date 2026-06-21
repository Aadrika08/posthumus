# tests/data/test_registry.py
import hashlib

from pipeline.data.registry import load_registry, verify_file, verify_dataset


def test_registry_loads_all_nine_datasets():
    reg = load_registry()
    # 7 projection cohorts + faced + deap
    assert set(reg) >= {"faced", "deap", "sleepers", "counters", "imaginers",
                        "watchers", "lonely", "listeners", "recovered"}


def test_verify_file_matches_sha256(tmp_path):
    f = tmp_path / "x.bin"
    f.write_bytes(b"hello")
    digest = hashlib.sha256(b"hello").hexdigest()
    assert verify_file(f, digest) is True
    assert verify_file(f, "0" * 64) is False


def test_verify_dataset_reports_missing(tmp_path):
    reg = load_registry()
    entry = reg["watchers"]
    missing = verify_dataset(entry, tmp_path)  # nothing downloaded
    assert len(missing) == len(entry.files)


def test_verify_dataset_rejects_present_file_with_empty_checksum(tmp_path):
    reg = load_registry()
    entry = reg["watchers"]
    dataset_dir = tmp_path / entry.id
    dataset_dir.mkdir()
    for spec in entry.files:
        (dataset_dir / spec.name).write_bytes(b"present but not verified")

    assert verify_dataset(entry, tmp_path) == [
        f"unverified checksum: {entry.id}/{spec.name}" for spec in entry.files
    ]
