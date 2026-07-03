import hashlib
import json
from pathlib import Path

import pytest

from pipeline.model.bundle import bundle_sha256, write_bundle_manifest


def test_bundle_sha256_matches_file_bytes(tmp_path: Path):
    bundle = tmp_path / "model.pkl"
    bundle.write_bytes(b"model-bytes")

    assert bundle_sha256(bundle) == hashlib.sha256(b"model-bytes").hexdigest()
    assert len(bundle_sha256(bundle)) == 64


def test_write_bundle_manifest_uses_relative_local_bundle_path(tmp_path: Path):
    bundle = tmp_path / "pipeline" / "model_bundle" / "v0.3.0" / "model.pkl"
    bundle.parent.mkdir(parents=True)
    bundle.write_bytes(b"model-bytes")
    manifest = tmp_path / "docs" / "releases" / "manifest.json"

    write_bundle_manifest(
        bundle_path=bundle,
        manifest_path=manifest,
        metrics={"overall_accuracy": 0.5},
        feature_count=70,
        class_order=("joy", "neutral"),
        project_root=tmp_path,
    )

    payload = json.loads(manifest.read_text())
    assert payload["model_version"] == "v0.3.0"
    assert payload["bundle_path"] == "pipeline/model_bundle/v0.3.0/model.pkl"
    assert not Path(payload["bundle_path"]).is_absolute()
    assert payload["feature_count"] == 70
    assert payload["class_order"] == ["joy", "neutral"]
    assert payload["sha256"] == bundle_sha256(bundle)
    assert "dependency_versions" in payload
    assert payload["metrics"] == {"overall_accuracy": 0.5}


def test_write_bundle_manifest_rejects_bundle_outside_project_root(tmp_path: Path):
    bundle = tmp_path.parent / "model.pkl"
    bundle.write_bytes(b"model-bytes")

    with pytest.raises(ValueError, match="bundle_path must be inside project_root"):
        write_bundle_manifest(
            bundle_path=bundle,
            manifest_path=tmp_path / "manifest.json",
            metrics={"overall_accuracy": 0.5},
            feature_count=70,
            class_order=("joy", "neutral"),
            project_root=tmp_path,
        )
