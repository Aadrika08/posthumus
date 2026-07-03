"""Operator-facing FACED label audit gate."""

import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pipeline.model.config import MODEL_EMOTION_ORDER
from pipeline.model.faced_labels import (
    discover_faced_subject_ids,
    load_faced_subject_intervals,
    verify_official_code_zip,
)


@dataclass(frozen=True)
class AuditResult:
    exit_code: int
    message: str


def run_label_audit(raw_root: Path, code_zip: Path, output_path: Path) -> AuditResult:
    data_zip = raw_root / "faced" / "Data.zip"
    if not data_zip.exists():
        return AuditResult(
            2,
            f"FACED Data.zip is missing: {data_zip}",
        )
    if not code_zip.exists():
        return AuditResult(2, f"FACED Code.zip is missing: {code_zip}")
    try:
        verify_official_code_zip(code_zip)
        subjects = discover_faced_subject_ids(data_zip)
        class_counts: Counter[str] = Counter()
        interval_count = 0
        for subject_id in subjects:
            intervals = load_faced_subject_intervals(data_zip, subject_id)
            class_counts.update(interval.emotion for interval in intervals)
            interval_count += len(intervals)
    except ValueError as error:
        return AuditResult(2, str(error))

    present = set(class_counts)
    missing = [emotion for emotion in MODEL_EMOTION_ORDER if emotion not in present]
    if missing:
        return AuditResult(
            2,
            "FACED event labels are missing classes: " + ", ".join(missing),
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# v0.3 FACED label audit",
        "",
        "FACED label audit: PASS",
        "",
        "Source: official FACED Data.zip event annotations plus Code.zip video2label mapping.",
        "",
        f"Subjects: {len(subjects)}",
        f"Video intervals: {interval_count}",
        "",
        "Verified class coverage:",
    ]
    for emotion in MODEL_EMOTION_ORDER:
        lines.append(f"- {emotion}: {class_counts[emotion]}")
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return AuditResult(0, "FACED label audit passed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-root", type=Path, default=Path("pipeline/data/raw"))
    parser.add_argument(
        "--code-zip",
        type=Path,
        default=Path("pipeline/data/raw/faced/Code.zip"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("docs/releases/v0.3.0-label-audit.md"),
    )
    args = parser.parse_args(argv)
    result = run_label_audit(args.raw_root, args.code_zip, args.output)
    print(result.message)
    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
