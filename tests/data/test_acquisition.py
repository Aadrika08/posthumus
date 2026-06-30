import hashlib
from pathlib import Path

import pytest

from pipeline.data.acquisition import (
    ManifestEntry,
    annex_manifest,
    load_manifest,
    parse_annex_key,
    physionet_manifest,
    verify_manifest,
)


def test_sha256_annex_key_parses_size_digest_and_extension():
    parsed = parse_annex_key(
        "SHA256E-s640045568--"
        "f0bcd96b8ff95b4b99765ef4db8db00e20207e2b712d4a6ded9b859cf05534b2.bdf"
    )

    assert parsed.algorithm == "sha256"
    assert parsed.size == 640045568
    assert parsed.digest.startswith("f0bcd96b")


def test_md5_annex_key_parses_size_and_digest():
    parsed = parse_annex_key("MD5E-s63575728--13fff64b6eaced7fb31cb1baf0cd314e.edf")

    assert parsed.algorithm == "md5"
    assert parsed.size == 63575728
    assert parsed.digest == "13fff64b6eaced7fb31cb1baf0cd314e"


def test_invalid_annex_key_is_rejected():
    with pytest.raises(ValueError, match="unsupported git-annex key"):
        parse_annex_key("URL--https&c%%example.test")


def test_manifest_round_trip_and_verification(tmp_path: Path):
    payload = b"verified data"
    data_path = tmp_path / "sub-01" / "sample.bin"
    data_path.parent.mkdir()
    data_path.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    manifest_path = tmp_path / "manifest.tsv"
    manifest_path.write_text(
        "path\talgorithm\tdigest\tsize\n"
        f"sub-01/sample.bin\tsha256\t{digest}\t{len(payload)}\n"
    )

    entries = load_manifest(manifest_path)

    assert entries == [
        ManifestEntry("sub-01/sample.bin", "sha256", digest, len(payload))
    ]
    assert verify_manifest(tmp_path, entries) == []


def test_manifest_verification_reports_missing_size_and_digest(tmp_path: Path):
    missing = ManifestEntry("missing.bin", "sha256", "0" * 64, 1)
    wrong_size_path = tmp_path / "wrong-size.bin"
    wrong_size_path.write_bytes(b"x")
    wrong_size = ManifestEntry("wrong-size.bin", "sha256", "0" * 64, 2)
    wrong_digest_path = tmp_path / "wrong-digest.bin"
    wrong_digest_path.write_bytes(b"x")
    wrong_digest = ManifestEntry("wrong-digest.bin", "sha256", "0" * 64, 1)

    assert verify_manifest(tmp_path, [missing, wrong_size, wrong_digest]) == [
        "missing: missing.bin",
        "size mismatch: wrong-size.bin",
        "checksum mismatch: wrong-digest.bin",
    ]


def test_annex_manifest_uses_symlink_key_and_relative_path(tmp_path: Path):
    key = "SHA256E-s1--" + hashlib.sha256(b"x").hexdigest() + ".bdf"
    object_path = tmp_path / ".git" / "annex" / "objects" / key / key
    source = tmp_path / "sub-01" / "eeg" / "sample_eeg.bdf"
    source.parent.mkdir(parents=True)
    source.symlink_to(object_path)

    assert annex_manifest(tmp_path, [source]) == [
        ManifestEntry(
            "sub-01/eeg/sample_eeg.bdf",
            "sha256",
            hashlib.sha256(b"x").hexdigest(),
            1,
        )
    ]


def test_physionet_manifest_uses_official_digest_and_local_size(tmp_path: Path):
    data_path = tmp_path / "sub" / "sample.edf"
    data_path.parent.mkdir()
    data_path.write_bytes(b"data")
    digest = hashlib.sha256(b"data").hexdigest()
    checksums = tmp_path / "SHA256SUMS.txt"
    checksums.write_text(f"{digest}  sub/sample.edf\n")

    assert physionet_manifest(checksums, tmp_path) == [
        ManifestEntry("sub/sample.edf", "sha256", digest, 4)
    ]
