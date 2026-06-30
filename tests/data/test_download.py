import hashlib
from pathlib import Path

import pytest

from pipeline.data.acquisition import ManifestEntry
from pipeline.data.download import (
    _download_one,
    download_dataset,
    download_url,
    require_public_download,
)
from pipeline.data.registry import DatasetEntry


def _entry(dataset_id: str, access: str = "public") -> DatasetEntry:
    return DatasetEntry(
        id=dataset_id,
        kind="projection",
        source=dataset_id,
        url="https://example.test",
        files=[],
        version="1.0.0",
        local_dir=dataset_id,
        manifest=f"manifests/{dataset_id}.tsv",
        access=access,
        scope="fixture",
    )


def test_physionet_download_url_uses_versioned_official_s3_mirror():
    url = download_url(_entry("watchers"), ManifestEntry("5-Hz/x.edf", "sha256", "0", 1))

    assert url == "https://physionet-open.s3.amazonaws.com/ltrsvp/1.0.0/5-Hz/x.edf"


def test_openneuro_download_url_preserves_dataset_prefix():
    url = download_url(
        _entry("listeners"),
        ManifestEntry("ds002722/sub-01/eeg/x.edf", "md5", "0", 1),
    )

    assert url == "https://s3.amazonaws.com/openneuro.org/ds002722/sub-01/eeg/x.edf"


def test_gated_dataset_requires_operator_credentials(tmp_path: Path):
    with pytest.raises(RuntimeError, match="not publicly downloadable"):
        require_public_download(_entry("faced", "synapse-account-required"), tmp_path)


def test_download_uses_resumable_partial_with_bounded_network_timeouts(
    tmp_path: Path, monkeypatch
):
    calls = []

    def fake_run(command, check):
        calls.append((command, check))
        partial = Path(command[command.index("-O") + 1])
        partial.write_bytes(b"x")

    monkeypatch.setattr("pipeline.data.download.subprocess.run", fake_run)

    _download_one(
        _entry("watchers"),
        ManifestEntry("sample.edf", "sha256", "0", 1),
        tmp_path,
    )

    command, check = calls[0]
    assert check is True
    assert "--timeout=60" in command
    assert "--tries=20" in command
    assert command[command.index("-O") + 1].endswith("sample.edf.part")
    assert (tmp_path / "watchers" / "sample.edf").read_bytes() == b"x"


def test_download_dataset_verifies_downloaded_content(tmp_path: Path, monkeypatch):
    payload = b"verified"
    digest = hashlib.sha256(payload).hexdigest()
    manifest_dir = tmp_path / "evidence" / "manifests"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "watchers.tsv").write_text(
        "path\talgorithm\tdigest\tsize\n"
        f"sample.edf\tsha256\t{digest}\t{len(payload)}\n"
    )

    def fake_download(entry, item, raw_root):
        destination = raw_root / entry.local_dir / item.path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(payload)

    monkeypatch.setattr("pipeline.data.download._download_one", fake_download)

    download_dataset(
        _entry("watchers"),
        tmp_path / "raw",
        tmp_path / "evidence",
        jobs=1,
    )


def test_download_dataset_skips_already_verified_content(tmp_path: Path, monkeypatch):
    payload = b"verified"
    digest = hashlib.sha256(payload).hexdigest()
    manifest_dir = tmp_path / "evidence" / "manifests"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "watchers.tsv").write_text(
        "path\talgorithm\tdigest\tsize\n"
        f"sample.edf\tsha256\t{digest}\t{len(payload)}\n"
    )
    destination = tmp_path / "raw" / "watchers" / "sample.edf"
    destination.parent.mkdir(parents=True)
    destination.write_bytes(payload)

    def fail_download(*_args):
        raise AssertionError("verified files must not be downloaded again")

    monkeypatch.setattr("pipeline.data.download._download_one", fail_download)

    download_dataset(
        _entry("watchers"),
        tmp_path / "raw",
        tmp_path / "evidence",
        jobs=1,
    )


def test_download_dataset_rejects_corrupt_content(tmp_path: Path, monkeypatch):
    manifest_dir = tmp_path / "evidence" / "manifests"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "watchers.tsv").write_text(
        "path\talgorithm\tdigest\tsize\n"
        "sample.edf\tsha256\t"
        f"{hashlib.sha256(b'expected').hexdigest()}\t8\n"
    )

    def fake_download(entry, item, raw_root):
        destination = raw_root / entry.local_dir / item.path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(b"corrupt!")

    monkeypatch.setattr("pipeline.data.download._download_one", fake_download)

    with pytest.raises(RuntimeError, match="checksum mismatch"):
        download_dataset(
            _entry("watchers"),
            tmp_path / "raw",
            tmp_path / "evidence",
            jobs=1,
        )
