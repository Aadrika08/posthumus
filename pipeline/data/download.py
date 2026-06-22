"""Reproducible public-dataset downloader driven by committed manifests."""

import argparse
import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pipeline.data.acquisition import ManifestEntry, load_manifest, verify_manifest
from pipeline.data.registry import REGISTRY_PATH, DatasetEntry, load_registry

PHYSIONET_SLUGS = {
    "sleepers": "sleep-edfx",
    "counters": "eegmat",
    "imaginers": "eegmmidb",
    "watchers": "ltrsvp",
}


def download_url(entry: DatasetEntry, item: ManifestEntry) -> str:
    if entry.id in PHYSIONET_SLUGS:
        slug = PHYSIONET_SLUGS[entry.id]
        return (
            f"https://physionet-open.s3.amazonaws.com/"
            f"{slug}/{entry.version}/{item.path}"
        )
    if entry.id in {"listeners", "lonely"}:
        return f"https://s3.amazonaws.com/openneuro.org/{item.path}"
    raise RuntimeError(f"no public download mapping for {entry.id}")


def require_public_download(entry: DatasetEntry, manifest_root: Path) -> Path:
    if entry.access != "public":
        raise RuntimeError(
            f"{entry.id} is not publicly downloadable ({entry.access}); "
            "operator credentials or registration are required"
        )
    if not entry.manifest:
        raise RuntimeError(f"{entry.id} has no committed manifest")
    manifest_path = manifest_root / entry.manifest
    if not manifest_path.exists():
        raise RuntimeError(f"{entry.id} manifest is missing: {manifest_path}")
    return manifest_path


def _download_one(entry: DatasetEntry, item: ManifestEntry, raw_root: Path) -> None:
    destination = raw_root / entry.local_dir / item.path
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(f"{destination.name}.part")
    subprocess.run(
        [
            "wget",
            "-c",
            "-q",
            "--timeout=60",
            "--tries=20",
            "--retry-connrefused",
            "-O",
            str(partial),
            download_url(entry, item),
        ],
        check=True,
    )
    partial.replace(destination)


def _matches_manifest(path: Path, item: ManifestEntry) -> bool:
    if not path.exists() or path.stat().st_size != item.size:
        return False
    hasher = hashlib.new(item.algorithm)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest() == item.digest


def download_dataset(
    entry: DatasetEntry,
    raw_root: Path,
    manifest_root: Path = REGISTRY_PATH.parent,
    jobs: int = 4,
) -> None:
    manifest_path = require_public_download(entry, manifest_root)
    items = load_manifest(manifest_path)
    pending = [
        item
        for item in items
        if not _matches_manifest(raw_root / entry.local_dir / item.path, item)
    ]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(lambda item: _download_one(entry, item, raw_root), pending))
    problems = verify_manifest(raw_root / entry.local_dir, items)
    if problems:
        raise RuntimeError(
            f"{entry.id} failed manifest verification: " + "; ".join(problems)
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", help="registered dataset id")
    parser.add_argument("--raw-root", type=Path, default=Path("pipeline/data/raw"))
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args(argv)

    registry = load_registry()
    if args.dataset not in registry:
        parser.error(f"unknown dataset: {args.dataset}")
    download_dataset(registry[args.dataset], args.raw_root, jobs=args.jobs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
