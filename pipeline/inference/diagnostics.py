"""Aggregate v0.4 projection diagnostics from local prediction artifacts."""

import argparse
import json
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from pipeline.model.config import MODEL_EMOTION_ORDER

MODEL_VERSION = "v0.3.0"
LOW_CONFIDENCE_THRESHOLD = 0.35


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def load_prediction_artifact(path: Path) -> tuple[str, list[dict[str, Any]]]:
    """Read one ignored prediction JSON artifact and return its cohort records."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("model_version") != MODEL_VERSION:
        raise ValueError(f"{path} is not a {MODEL_VERSION} prediction artifact")
    records = payload.get("records", [])
    if not records:
        raise ValueError(f"{path} contains no prediction records")
    cohorts = {str(record["dataset_id"]) for record in records}
    if len(cohorts) != 1:
        raise ValueError(f"{path} mixes multiple cohorts: {sorted(cohorts)}")
    return cohorts.pop(), records


def cohort_diagnostics(cohort: str, records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Summarize confidence and prediction-distribution diagnostics for one cohort."""
    ordered = list(records)
    if not ordered:
        raise ValueError(f"no prediction records for cohort {cohort}")
    confidences = [
        float(record["prediction"]["mean_confidence"])
        for record in ordered
    ]
    dominant_counts = Counter(
        str(record["prediction"]["dominant_emotion"])
        for record in ordered
    )
    mean_distribution = {
        emotion: _mean(
            [
                float(record["prediction"]["distribution"][emotion])
                for record in ordered
            ],
        )
        for emotion in MODEL_EMOTION_ORDER
    }
    retained_epochs = [
        int(record["prediction"]["epoch_coverage"]["n_epochs"])
        for record in ordered
    ]
    rejected_epochs = [
        int(record["prediction"]["epoch_coverage"]["n_rejected"])
        for record in ordered
    ]
    low_confidence_count = sum(
        confidence < LOW_CONFIDENCE_THRESHOLD
        for confidence in confidences
    )
    return {
        "cohort": cohort,
        "record_count": len(ordered),
        "mean_confidence": {
            "mean": _mean(confidences),
            "min": min(confidences),
            "max": max(confidences),
        },
        "low_confidence_fraction_below_0_35": low_confidence_count / len(ordered),
        "dominant_emotion_counts": dict(sorted(dominant_counts.items())),
        "mean_distribution": mean_distribution,
        "epoch_coverage": {
            "total_retained_epochs": sum(retained_epochs),
            "total_rejected_epochs": sum(rejected_epochs),
            "mean_retained_epochs_per_record": _mean(retained_epochs),
        },
    }


def write_diagnostics_report(
    artifact_paths: Iterable[Path],
    output_path: Path,
) -> Path:
    """Write sanitized aggregate diagnostics for local prediction artifacts."""
    cohorts = [
        cohort_diagnostics(cohort, records)
        for cohort, records in sorted(
            (load_prediction_artifact(path) for path in artifact_paths),
            key=lambda item: item[0],
        )
    ]
    payload = {
        "model_version": MODEL_VERSION,
        "diagnostic_scope": (
            "confidence and distribution aggregates only; feature-drift and "
            "OOD diagnostics are still required before final v0.4 release"
        ),
        "cohorts": cohorts,
    }
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return destination


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--artifact-root",
        type=Path,
        default=Path("pipeline/corpus/out/v0.4.0"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("docs/releases/v0.4.0-domain-diagnostics.json"),
    )
    args = parser.parse_args(argv)

    paths = sorted(args.artifact_root.glob("*-predictions.json"))
    if not paths:
        print(f"no prediction artifacts found under {args.artifact_root}")
        return 2
    output = write_diagnostics_report(paths, args.output)
    print(f"cohorts: {len(paths)}")
    print(f"output : {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
