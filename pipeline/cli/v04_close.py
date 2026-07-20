"""v0.4 close-out CLI that assembles the corpus JSON and emits a closure report.

Default invocation assembles the schema-valid corpus from
``pipeline/corpus/out/v0.4.0/*-predictions.json`` and writes
``pipeline/corpus/out/v0.4.0/corpus.json`` plus a JSON closure report.
With ``--with-edges`` it additionally writes the v0.5-edged corpus and
kin lists at ``pipeline/corpus/out/v0.4.0/edged-corpus.json``.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pipeline.corpus.assemble import (
    MODEL_VERSION,
    load_prediction_artifacts,
    write_corpus,
)
from pipeline.corpus.edges import (
    DEFAULT_MAX_KIN,
    DEFAULT_MIN_KIN,
    DEFAULT_THRESHOLD,
    write_edged_corpus,
)


@dataclass(frozen=True)
class CloseReport:
    model_version: str
    project_root: str
    corpus_path: str
    corpus_size_bytes: int
    subject_count: int
    cohort_counts: dict[str, int]
    prediction_record_count: int
    schema_valid: bool
    semantic_errors: tuple[str, ...]
    artifact_paths: tuple[str, ...]
    edged_corpus_path: str | None = None
    edged_corpus_size_bytes: int | None = None
    edge_count: int | None = None
    edge_policy: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "model_version": self.model_version,
            "project_root": self.project_root,
            "corpus_path": self.corpus_path,
            "corpus_size_bytes": self.corpus_size_bytes,
            "subject_count": self.subject_count,
            "cohort_counts": dict(self.cohort_counts),
            "prediction_record_count": self.prediction_record_count,
            "schema_valid": self.schema_valid,
            "semantic_errors": list(self.semantic_errors),
            "artifact_paths": list(self.artifact_paths),
        }
        if self.edged_corpus_path is not None:
            out["edged_corpus_path"] = self.edged_corpus_path
            out["edged_corpus_size_bytes"] = self.edged_corpus_size_bytes
            out["edge_count"] = self.edge_count
            out["edge_policy"] = self.edge_policy
        return out


def _print_report(report: CloseReport) -> None:
    print("=== v0.4 close-out ===")
    print(f"model version       : {report.model_version}")
    print(f"project root        : {report.project_root}")
    print(f"corpus path         : {report.corpus_path}")
    print(f"corpus size         : {report.corpus_size_bytes} bytes")
    print(f"prediction records  : {report.prediction_record_count}")
    print(f"subject count       : {report.subject_count}")
    for cohort, count in sorted(report.cohort_counts.items()):
        print(f"  {cohort:<10} : {count}")
    if report.semantic_errors:
        print("v0.4 SCHEMA PASS: NO")
        for error in report.semantic_errors:
            print(f"  - {error}")
    else:
        print("v0.4 SCHEMA PASS: YES")
    if report.edged_corpus_path is not None:
        print("=== v0.5 edges ===")
        print(f"edged corpus path   : {report.edged_corpus_path}")
        print(f"edged corpus size   : {report.edged_corpus_size_bytes} bytes")
        print(f"edge count          : {report.edge_count}")
        for key, value in (report.edge_policy or {}).items():
            print(f"  {key:<17} : {value}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--artifact-root",
        type=Path,
        default=Path("pipeline/corpus/out/v0.4.0"),
        help="Directory containing *-predictions.json artifacts",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("pipeline/corpus/out/v0.4.0/corpus.json"),
        help="Output corpus JSON path",
    )
    parser.add_argument(
        "--edged-output",
        type=Path,
        default=Path("pipeline/corpus/out/v0.4.0/edged-corpus.json"),
        help="Output edged corpus JSON path (only used with --with-edges)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("pipeline/corpus/out/v0.4.0/close-report.json"),
        help="Output close-out report JSON path",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path("."),
        help="Project root for committed evidence lookups",
    )
    parser.add_argument(
        "--with-edges",
        action="store_true",
        help="Also compute v0.5 constellation edges and kin lists",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help="Cosine-similarity threshold for v0.5 edges",
    )
    parser.add_argument(
        "--min-kin",
        type=int,
        default=DEFAULT_MIN_KIN,
        help="Minimum kin list size (per subject)",
    )
    parser.add_argument(
        "--max-kin",
        type=int,
        default=DEFAULT_MAX_KIN,
        help="Maximum kin list size (per subject)",
    )
    args = parser.parse_args(argv)

    artifact_paths = load_prediction_artifacts(args.artifact_root)
    if not artifact_paths:
        print(f"no prediction artifacts found under {args.artifact_root}", file=sys.stderr)
        return 2

    project_root = args.project_root.resolve()
    assemble_report = write_corpus(
        prediction_artifacts=artifact_paths,
        project_root=project_root,
        output_path=args.output,
    )

    edged_path: Path | None = None
    edged_size: int | None = None
    edge_count: int | None = None
    edge_policy: dict[str, Any] | None = None
    if args.with_edges:
        edged = write_edged_corpus(
            args.output,
            args.edged_output,
            threshold=args.threshold,
            min_kin=args.min_kin,
            max_kin=args.max_kin,
        )
        edged_path = args.edged_output
        edged_size = args.edged_output.stat().st_size if edged_path.exists() else 0
        edge_count = len(edged["edges"])
        edge_policy = {
            "threshold": args.threshold,
            "min_kin": args.min_kin,
            "max_kin": args.max_kin,
            "edge_id_format": "{low}--{high}",
            "reference": "docs/releases/v0.4.0-edge-policy.md",
        }

    close_report = CloseReport(
        model_version=MODEL_VERSION,
        project_root=str(project_root),
        corpus_path=str(args.output),
        corpus_size_bytes=args.output.stat().st_size if args.output.exists() else 0,
        subject_count=assemble_report.subject_count,
        cohort_counts=assemble_report.cohort_counts,
        prediction_record_count=assemble_report.prediction_record_count,
        schema_valid=assemble_report.schema_valid,
        semantic_errors=assemble_report.semantic_errors,
        artifact_paths=tuple(str(path) for path in artifact_paths),
        edged_corpus_path=str(edged_path) if edged_path else None,
        edged_corpus_size_bytes=edged_size,
        edge_count=edge_count,
        edge_policy=edge_policy,
    )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(close_report.to_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _print_report(close_report)
    print(f"close report        : {args.report}")
    return 0 if assemble_report.schema_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
