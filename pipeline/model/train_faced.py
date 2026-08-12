"""Train and report the v0.3 FACED baseline."""

import argparse
import pickle
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from pipeline.model.bundle import write_bundle_manifest
from pipeline.model.config import FEATURE_ORDER, ModelConfig
from pipeline.model.dataset import build_labeled_feature_rows
from pipeline.model.evaluation import run_loso_logistic_regression
from pipeline.model.faced_labels import (
    load_faced_subject_intervals,
    verify_official_code_zip,
)
from pipeline.preprocessing.adapters import FacedAdapter
from pipeline.preprocessing.run import process_faced_recording


def _format_metric(value: float) -> str:
    return f"{value:.4f}"


def write_model_card(
    *,
    output_path: Path,
    metrics: dict,
    sensitivity_metrics: dict,
    labeled_epoch_count: int,
) -> None:
    """Write a sanitized FACED-only v0.3 model card."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# v0.3.0 model card",
        "",
        "## Scope",
        "",
        "This is a FACED-only validation report for the first baseline model.",
        "No independent cross-dataset accuracy is claimed in this release.",
        "",
        "## Method",
        "",
        "- Features: 70 differential-entropy features.",
        (
            "- Labels: last 30 seconds before each subject-specific FACED `102` "
            "event marker, mapped through the official Code.zip `video2label()` source."
        ),
        "- Evaluation: leave-one-subject-out over FACED subjects.",
        "- Classifier: balanced logistic regression with fixed C=1.0.",
        "- Probability method: native logistic softmax probabilities.",
        "",
        "## Results",
        "",
        f"- Labeled epochs: {labeled_epoch_count}",
        f"- Folds: {metrics['folds']}",
        f"- Overall accuracy: {_format_metric(metrics['overall_accuracy'])}",
        f"- Balanced accuracy: {_format_metric(metrics['balanced_accuracy'])}",
        f"- Macro F1: {_format_metric(metrics['classification_report']['macro avg']['f1-score'])}",
        f"- Expected calibration error: {_format_metric(metrics['expected_calibration_error'])}",
        (
            "- Sensitivity overall accuracy without sub091: "
            f"{_format_metric(sensitivity_metrics['overall_accuracy'])}"
        ),
        (
            "- Sensitivity balanced accuracy without sub091: "
            f"{_format_metric(sensitivity_metrics['balanced_accuracy'])}"
        ),
        "",
        "Confusion matrix:",
        "",
        str(metrics["confusion_matrix"]),
        "",
        "## Limits",
        "",
        "- FACED-only validation.",
        "- No independent cross-dataset accuracy yet.",
        "- Projection cohorts are expected to have domain shift.",
        "- Emotion labels are elicitation labels, not ground-truth inner states.",
    ]
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _final_model(features: np.ndarray, labels: np.ndarray, c_value: float):
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(
            C=c_value,
            class_weight="balanced",
            max_iter=1000,
            random_state=ModelConfig().random_seed,
            solver="lbfgs",
        ),
    ).fit(features, labels)


def _chosen_final_c(metrics: dict) -> float:
    values = list(metrics["chosen_c_by_subject"].values())
    if not values:
        return 1.0
    return float(Counter(values).most_common(1)[0][0])


def _baseline_c(config: ModelConfig) -> float:
    return 1.0 if 1.0 in config.logistic_c_grid else config.logistic_c_grid[0]


def train_and_report(
    *,
    raw_root: Path,
    code_zip: Path,
    model_card: Path,
    bundle_dir: Path,
    manifest: Path,
    config: ModelConfig = ModelConfig(),
    project_root: Path | None = None,
) -> int:
    """Run FACED preprocessing, train the baseline, and write local artifacts."""
    data_zip = raw_root / "faced" / "Data.zip"
    if not data_zip.exists():
        print(f"FACED Data.zip is missing: {data_zip}")
        return 2
    if not code_zip.exists():
        print(f"FACED Code.zip is missing: {code_zip}")
        return 2
    try:
        verify_official_code_zip(code_zip)
    except ValueError as error:
        print(str(error))
        return 2

    adapter = FacedAdapter()
    feature_blocks: list[np.ndarray] = []
    label_blocks: list[str] = []
    group_blocks: list[str] = []
    audit_rows: list[dict] = []

    for path in adapter.discover(raw_root / "faced"):
        result, _qa = process_faced_recording(path, raw_root)
        subject_id = adapter.recording_id(path, raw_root)
        intervals = load_faced_subject_intervals(data_zip, subject_id)
        rows = build_labeled_feature_rows(subject_id, result, intervals)
        feature_blocks.append(rows.features)
        label_blocks.extend(rows.labels)
        group_blocks.extend(rows.groups)
        audit_rows.append(rows.audit)

    if not feature_blocks:
        raise ValueError("no FACED recordings were discovered for model training")

    features = np.vstack(feature_blocks)
    labels = np.asarray(label_blocks, dtype=str)
    groups = np.asarray(group_blocks, dtype=str)
    baseline_c_grid = (_baseline_c(config),)
    metrics = run_loso_logistic_regression(
        features,
        labels,
        groups,
        c_grid=baseline_c_grid,
    )

    sensitivity_mask = ~np.isin(groups, config.flagged_training_subjects)
    sensitivity_metrics = run_loso_logistic_regression(
        features[sensitivity_mask],
        labels[sensitivity_mask],
        groups[sensitivity_mask],
        c_grid=baseline_c_grid,
    )

    final_c = _chosen_final_c(metrics)
    model = _final_model(features, labels, final_c)
    bundle_dir.mkdir(parents=True, exist_ok=True)
    bundle_path = bundle_dir / "model.pkl"
    with bundle_path.open("wb") as handle:
        pickle.dump(
            {
                "model_version": "v0.3.0",
                "estimator": model,
                "feature_order": FEATURE_ORDER,
                "class_order": tuple(str(label) for label in model.classes_),
                "audit_rows": audit_rows,
                "final_c": final_c,
            },
            handle,
        )

    with bundle_path.open("rb") as handle:
        loaded = pickle.load(handle)
    loaded["estimator"].predict_proba(features[:1])

    write_model_card(
        output_path=model_card,
        metrics=metrics,
        sensitivity_metrics=sensitivity_metrics,
        labeled_epoch_count=len(labels),
    )
    write_bundle_manifest(
        bundle_path=bundle_path,
        manifest_path=manifest,
        metrics={
            "overall_accuracy": metrics["overall_accuracy"],
            "balanced_accuracy": metrics["balanced_accuracy"],
            "macro_f1": metrics["classification_report"]["macro avg"]["f1-score"],
            "expected_calibration_error": metrics["expected_calibration_error"],
            "sensitivity_overall_accuracy": sensitivity_metrics["overall_accuracy"],
            "sensitivity_balanced_accuracy": sensitivity_metrics["balanced_accuracy"],
        },
        feature_count=len(FEATURE_ORDER),
        class_order=tuple(str(label) for label in model.classes_),
        project_root=project_root,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-root", type=Path, default=Path("pipeline/data/raw"))
    parser.add_argument(
        "--code-zip",
        type=Path,
        default=Path("pipeline/data/raw/faced/Code.zip"),
    )
    parser.add_argument(
        "--model-card",
        type=Path,
        default=Path("pipeline/artifacts/model-card-generated.md"),
    )
    parser.add_argument(
        "--bundle-dir",
        type=Path,
        default=Path("pipeline/model_bundle/v0.3.0"),
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("pipeline/artifacts/model-bundle-manifest.json"),
    )
    args = parser.parse_args(argv)
    return train_and_report(
        raw_root=args.raw_root,
        code_zip=args.code_zip,
        model_card=args.model_card,
        bundle_dir=args.bundle_dir,
        manifest=args.manifest,
    )


if __name__ == "__main__":
    raise SystemExit(main())
