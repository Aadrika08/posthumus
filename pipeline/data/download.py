"""Reproducible public-dataset downloader driven by committed manifests."""

import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pipeline.data.acquisition import ManifestEntry, load_manifest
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
    subprocess.run(
        [
            "wget",
            "-c",
            "-q",
            "-O",
            str(destination),
            download_url(entry, item),
        ],
        check=True,
    )


def download_dataset(
    entry: DatasetEntry,
    raw_root: Path,
    manifest_root: Path = REGISTRY_PATH.parent,
    jobs: int = 4,
) -> None:
    manifest_path = require_public_download(entry, manifest_root)
    items = load_manifest(manifest_path)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(lambda item: _download_one(entry, item, raw_root), items))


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
