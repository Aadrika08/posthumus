"""Run frozen v0.3 model inference on v0.2-preprocessed recordings."""

import argparse
import json
import pickle
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pipeline.model.bundle import bundle_sha256
from pipeline.preprocessing.adapters import (
    CountersAdapter,
    ImaginersAdapter,
    ListenersAdapter,
    LonelyAdapter,
)
from pipeline.preprocessing.qa import RecordingQA
from pipeline.preprocessing.run import (
    process_counters_recording,
    process_imaginers_recording,
    process_listeners_recording,
    process_lonely_recording,
)
from pipeline.preprocessing.stages import PreprocessingResult

from .predictions import predict_preprocessed_record

MODEL_VERSION = "v0.3.0"
DEFAULT_OUTPUT_ROOT = Path("pipeline/corpus/out/v0.4.0")
Processor = Callable[[Path, Path], tuple[PreprocessingResult, RecordingQA]]


@dataclass(frozen=True)
class PredictionArtifact:
    dataset_id: str
    recording_id: str
    source_path: str
    source_checksum: str
    source_duration_seconds: float
    retained_duration_seconds: float
    model_version: str
    prediction: dict[str, object]

    def to_dict(self) -> dict[str, object]:
        return {
            "dataset_id": self.dataset_id,
            "recording_id": self.recording_id,
            "source_path": self.source_path,
            "source_checksum": self.source_checksum,
            "source_duration_seconds": self.source_duration_seconds,
            "retained_duration_seconds": self.retained_duration_seconds,
            "model_version": self.model_version,
            "prediction": self.prediction,
        }


def load_verified_bundle(bundle_path: Path, manifest_path: Path) -> dict[str, Any]:
    """Load a local pickle bundle after checking it against the committed manifest."""
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    actual_hash = bundle_sha256(bundle_path)
    expected_hash = manifest.get("sha256")
    if actual_hash != expected_hash:
        raise ValueError(
            f"bundle hash {actual_hash} does not match manifest {expected_hash}",
        )
    with Path(bundle_path).open("rb") as handle:
        bundle = pickle.load(handle)
    if not isinstance(bundle, dict):
        raise ValueError("model bundle must contain a dictionary payload")
    model_version = bundle.get("model_version")
    if model_version != MODEL_VERSION:
        raise ValueError(f"expected {MODEL_VERSION} bundle, got {model_version!r}")
    if manifest.get("model_version") != MODEL_VERSION:
        raise ValueError("manifest model_version does not match v0.3.0")
    return bundle


def predict_recording(
    *,
    path: Path,
    raw_root: Path,
    bundle: Mapping[str, Any],
    processor: Processor,
) -> PredictionArtifact:
    """Preprocess one recording and wrap its prediction block with source metadata."""
    result, qa = processor(path, raw_root)
    prediction = predict_preprocessed_record(result, bundle)
    return PredictionArtifact(
        dataset_id=qa.dataset_id,
        recording_id=qa.recording_id,
        source_path=qa.source_path,
        source_checksum=qa.source_checksum,
        source_duration_seconds=qa.source_duration_seconds,
        retained_duration_seconds=qa.retained_duration_seconds,
        model_version=str(bundle["model_version"]),
        prediction=prediction,
    )


def write_prediction_artifact(
    records: Iterable[PredictionArtifact],
    output_path: Path,
) -> Path:
    """Write deterministic ignored v0.4 prediction records for one dataset."""
    ordered = sorted(records, key=lambda item: item.recording_id)
    payload = {
        "model_version": MODEL_VERSION,
        "records": [record.to_dict() for record in ordered],
    }
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return destination


DATASETS = {
    "counters": (CountersAdapter(), process_counters_recording),
    "imaginers": (ImaginersAdapter(), process_imaginers_recording),
    "listeners": (ListenersAdapter(), process_listeners_recording),
    "lonely": (LonelyAdapter(), process_lonely_recording),
}


def predict_dataset(
    *,
    dataset_id: str,
    raw_root: Path,
    bundle: Mapping[str, Any],
    limit: int | None = None,
) -> tuple[PredictionArtifact, ...]:
    """Run frozen-model predictions for a projection dataset."""
    try:
        adapter, processor = DATASETS[dataset_id]
    except KeyError as error:
        raise ValueError(f"unknown projection dataset: {dataset_id}") from error
    paths = adapter.discover(raw_root / dataset_id)
    if limit is not None:
        paths = paths[:limit]
    return tuple(
        predict_recording(
            path=path,
            raw_root=raw_root,
            bundle=bundle,
            processor=processor,
        )
        for path in paths
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=sorted(DATASETS))
    parser.add_argument("--raw-root", type=Path, default=Path("pipeline/data/raw"))
    parser.add_argument(
        "--bundle",
        type=Path,
        default=Path("pipeline/model_bundle/v0.3.0/model.pkl"),
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("docs/releases/v0.3.0-model-bundle-manifest.json"),
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args(argv)

    bundle = load_verified_bundle(args.bundle, args.manifest)
    records = predict_dataset(
        dataset_id=args.dataset,
        raw_root=args.raw_root,
        bundle=bundle,
        limit=args.limit,
    )
    output = args.output or DEFAULT_OUTPUT_ROOT / f"{args.dataset}-predictions.json"
    write_prediction_artifact(records, output)
    print(f"records: {len(records)}")
    print(f"output : {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
