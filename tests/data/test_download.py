from pathlib import Path

import pytest

from pipeline.data.acquisition import ManifestEntry
from pipeline.data.download import download_url, require_public_download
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
