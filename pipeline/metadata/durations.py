"""Enrich legacy prediction artifacts with source-backed recording durations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

import mne

from pipeline.data.acquisition import load_manifest


def read_header_duration_seconds(path: Path) -> float:
    """Read recording duration from an EDF/BDF header without preloading samples."""
    suffix = path.suffix.casefold()
    if suffix == ".bdf":
        raw = mne.io.read_raw_bdf(path, preload=False, verbose="ERROR")
    elif suffix == ".edf":
        raw = mne.io.read_raw_edf(path, preload=False, verbose="ERROR")
    else:
        raise ValueError(f"unsupported duration source: {path}")
    duration = float(raw.n_times) / float(raw.info["sfreq"])
    if duration <= 0:
        raise ValueError(f"non-positive duration in {path}")
    return duration


def enrich_prediction_artifact(
    artifact_path: Path,
    *,
    raw_root: Path,
    manifest_path: Path,
) -> int:
    """Add duration/checksum evidence to every record in one legacy artifact."""
    document = json.loads(artifact_path.read_text(encoding="utf-8"))
    records = document.get("records", [])
    if not records:
        raise ValueError(f"{artifact_path}: no prediction records")
    dataset_id = str(records[0]["dataset_id"])
    digests = {entry.path: entry.digest for entry in load_manifest(manifest_path)}
    for record in records:
        if record["dataset_id"] != dataset_id:
            raise ValueError(f"{artifact_path}: mixed dataset IDs")
        source_path = Path(str(record["source_path"]))
        parts = source_path.parts
        relative = Path(*parts[1:]) if parts and parts[0] == dataset_id else source_path
        physical = raw_root / dataset_id / relative
        manifest_key = relative.as_posix()
        digest = digests.get(manifest_key)
        if digest is None:
            raise ValueError(f"{dataset_id}: no committed checksum for {manifest_key}")
        record["source_checksum"] = digest
        record["source_duration_seconds"] = round(
            read_header_duration_seconds(physical),
            6,
        )
    artifact_path.write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return len(records)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "artifacts",
        nargs="*",
        type=Path,
        help="Prediction artifact paths; defaults to all four v0.4 artifacts",
    )
    parser.add_argument("--raw-root", type=Path, default=Path("pipeline/data/raw"))
    parser.add_argument(
        "--manifest-root",
        type=Path,
        default=Path("pipeline/data/manifests"),
    )
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    artifacts = args.artifacts or [
        Path(f"pipeline/corpus/out/v0.4.0/{cohort}-predictions.json")
        for cohort in ("counters", "imaginers", "listeners", "lonely")
    ]
    for artifact in artifacts:
        cohort = artifact.name.removesuffix("-predictions.json")
        count = enrich_prediction_artifact(
            artifact,
            raw_root=args.raw_root,
            manifest_path=args.manifest_root / f"{cohort}.tsv",
        )
        print(f"{cohort}: enriched {count} recording durations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
