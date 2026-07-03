"""Operator-facing FACED label audit gate."""

import argparse
from dataclasses import dataclass
from pathlib import Path

from pipeline.model.config import MODEL_EMOTION_ORDER
from pipeline.model.faced_labels import load_stimulus_table


@dataclass(frozen=True)
class AuditResult:
    exit_code: int
    message: str


def run_label_audit(stimulus_table: Path, output_path: Path) -> AuditResult:
    if not stimulus_table.exists():
        return AuditResult(
            2,
            f"verified FACED stimulus table is missing: {stimulus_table}",
        )
    intervals = load_stimulus_table(stimulus_table)
    present = {interval.emotion for interval in intervals}
    missing = [emotion for emotion in MODEL_EMOTION_ORDER if emotion not in present]
    if missing:
        return AuditResult(
            2,
            "FACED stimulus table is missing classes: " + ", ".join(missing),
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# v0.3 FACED label audit",
        "",
        "FACED label audit: PASS",
        "",
        f"Stimulus rows: {len(intervals)}",
        "",
        "Verified class coverage:",
    ]
    for emotion in MODEL_EMOTION_ORDER:
        count = sum(1 for interval in intervals if interval.emotion == emotion)
        lines.append(f"- {emotion}: {count}")
    output_path.write_text("\n".join(lines) + "\n")
    return AuditResult(0, "FACED label audit passed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stimulus-table", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("docs/releases/v0.3.0-label-audit.md"),
    )
    args = parser.parse_args(argv)
    result = run_label_audit(args.stimulus_table, args.output)
    print(result.message)
    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
