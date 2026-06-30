# pipeline/data/registry.py
"""Dataset registry + checksum verification. Logic is tested with synthetic files;
actual downloads are operator-run against the URLs in datasets.toml."""
import hashlib
import tomllib
from dataclasses import dataclass
from pathlib import Path

from pipeline.data.acquisition import load_manifest, verify_manifest

REGISTRY_PATH = Path(__file__).parent / "datasets.toml"


@dataclass
class FileSpec:
    name: str
    sha256: str


@dataclass
class DatasetEntry:
    id: str
    kind: str
    source: str
    url: str
    files: list[FileSpec]
    version: str = ""
    local_dir: str = ""
    manifest: str = ""
    access: str = ""
    scope: str = ""
    release_required: bool = True


def load_registry(path: Path = REGISTRY_PATH) -> dict[str, DatasetEntry]:
    with path.open("rb") as fh:
        raw = tomllib.load(fh)
    out: dict[str, DatasetEntry] = {}
    for ds_id, body in raw.items():
        files = [FileSpec(f["name"], f.get("sha256", "")) for f in body.get("files", [])]
        out[ds_id] = DatasetEntry(
            id=ds_id,
            kind=body["kind"],
            source=body["source"],
            url=body["url"],
            files=files,
            version=body.get("version", ""),
            local_dir=body.get("local_dir", ds_id),
            manifest=body.get("manifest", ""),
            access=body.get("access", ""),
            scope=body.get("scope", ""),
            release_required=body.get("release_required", True),
        )
    return out


def verify_file(path: Path, expected_sha256: str) -> bool:
    if not path.exists():
        return False
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest() == expected_sha256


def verify_dataset(entry: DatasetEntry, raw_root: Path) -> list[str]:
    """Return list of problems. A file with empty sha256 must merely exist."""
    problems: list[str] = []
    ds_dir = raw_root / entry.id
    for spec in entry.files:
        fpath = ds_dir / spec.name
        if not fpath.exists():
            problems.append(f"missing: {entry.id}/{spec.name}")
        elif not spec.sha256:
            problems.append(f"unverified checksum: {entry.id}/{spec.name}")
        elif not verify_file(fpath, spec.sha256):
            problems.append(f"checksum mismatch: {entry.id}/{spec.name}")
    return problems


def verify_registered_dataset(
    entry: DatasetEntry,
    raw_root: Path,
    manifest_root: Path = REGISTRY_PATH.parent,
) -> list[str]:
    if not entry.manifest:
        return [f"unverified manifest: {entry.id}"]
    manifest_path = manifest_root / entry.manifest
    if not manifest_path.exists():
        return [f"missing manifest: {entry.id}"]
    return verify_manifest(raw_root / entry.local_dir, load_manifest(manifest_path))
