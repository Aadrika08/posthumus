"""Counters preprocessing orchestration and operator CLI."""

import argparse
from pathlib import Path

from pipeline.data.acquisition import load_manifest
from pipeline.data.registry import REGISTRY_PATH
from pipeline.preprocessing.adapters import (
    COUNTERS_ADAPTER_VERSION,
    COUNTERS_ALIASES,
    CountersAdapter,
)
from pipeline.preprocessing.artifacts import counters_artifact_outcome
from pipeline.preprocessing.config import DEFAULT_CONFIG, PreprocessingConfig
from pipeline.preprocessing.qa import (
    DatasetQA,
    RecordingQA,
    aggregate_dataset_qa,
    failed_recording_qa,
    write_dataset_qa,
)
from pipeline.preprocessing.stages import PreprocessingResult, preprocess_raw

COUNTERS_MANIFEST = REGISTRY_PATH.parent / "manifests" / "counters.tsv"
MICROVOLT_UNITS = {"µV", "uV", "microV"}


def _manifest_digests() -> dict[str, str]:
    return {entry.path: entry.digest for entry in load_manifest(COUNTERS_MANIFEST)}


def _validate_target_units(
    original_units: dict[str, str],
    target_channels: tuple[str, ...],
) -> None:
    inverse_aliases = {new: old for old, new in COUNTERS_ALIASES.items()}
    invalid: list[str] = []
    for channel in target_channels:
        original = inverse_aliases.get(channel, channel)
        unit = original_units.get(original)
        if unit not in MICROVOLT_UNITS:
            invalid.append(f"{original}={unit!r}")
    if invalid:
        raise ValueError(
            "target EEG channels must declare microvolt units: " + ", ".join(invalid)
        )


def process_counters_recording(
    path: Path,
    raw_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> tuple[PreprocessingResult, RecordingQA]:
    loaded = CountersAdapter().load(path, raw_root)
    _validate_target_units(loaded.provenance.original_units, config.target_channels)
    result = preprocess_raw(loaded.raw, config)
    coverage = min(
        1.0,
        result.retained_coverage_seconds / result.source_duration_seconds,
    )
    digest = _manifest_digests().get(path.name, "")
    if not digest:
        raise ValueError(f"missing committed checksum for {path.name}")
    qa = RecordingQA(
        dataset_id="counters",
        recording_id=loaded.provenance.recording_id,
        adapter_version=COUNTERS_ADAPTER_VERSION,
        source_path=loaded.provenance.source_path,
        source_checksum=digest,
        original_channels=loaded.provenance.original_channels,
        normalized_channels=tuple(loaded.raw.ch_names),
        aliases=loaded.provenance.aliases,
        dropped_channels=loaded.provenance.dropped_channels,
        original_sfreq=loaded.provenance.original_sfreq,
        final_sfreq=result.sfreq,
        original_reference=loaded.provenance.original_reference,
        final_reference=result.reference,
        original_unit="µV",
        final_unit=result.unit,
        l_freq=result.l_freq,
        h_freq=result.h_freq,
        artifact=counters_artifact_outcome(),
        bad_channels=tuple(loaded.raw.info["bads"]),
        candidate_epochs=result.candidate_epochs,
        retained_epochs=result.retained_epochs,
        rejected_epochs=result.rejected_epochs,
        reject_peak_to_peak_uv=config.reject_peak_to_peak_uv,
        rejection_reasons={"peak_to_peak_amplitude": result.rejected_epochs},
        rejection_fraction=result.rejection_fraction,
        source_duration_seconds=result.source_duration_seconds,
        retained_duration_seconds=result.retained_coverage_seconds,
        coverage_fraction=coverage,
        tensor_shape=result.tensor.shape,
        tensor_dtype=str(result.tensor.dtype),
        warnings=(),
        failures=(),
    )
    return result, qa


def process_counters_dataset(
    raw_root: Path,
    report_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> DatasetQA:
    adapter = CountersAdapter()
    dataset_root = raw_root / adapter.dataset_id
    paths = adapter.discover(dataset_root)
    records: list[RecordingQA] = []
    for path in paths:
        try:
            _, qa = process_counters_recording(path, raw_root, config)
        except ValueError as error:
            qa = failed_recording_qa(
                adapter.dataset_id,
                path.stem,
                str(path.relative_to(raw_root)),
                "adapter_or_contract_error",
                str(error),
            )
        except Exception as error:
            qa = failed_recording_qa(
                adapter.dataset_id,
                path.stem,
                str(path.relative_to(raw_root)),
                "processing_error",
                f"{type(error).__name__}: {error}",
            )
        records.append(qa)
    report = aggregate_dataset_qa(
        records,
        config.max_dataset_rejection_fraction,
        expected_recordings=72,
    )
    write_dataset_qa(report, report_root / "counters" / "dataset-qa.json")
    return report


def _print_report(report: DatasetQA, report_path: Path) -> None:
    print(f"report             : {report_path}")
    print(f"recordings         : {len(report.recordings)}")
    print(f"candidate epochs   : {report.candidate_epochs}")
    print(f"retained epochs    : {report.retained_epochs}")
    print(f"rejected epochs    : {report.rejected_epochs}")
    print(f"rejection fraction : {report.rejection_fraction:.6f}")
    if report.gate_failures:
        print(f"gate failures      : {list(report.gate_failures)}")
    print("COUNTERS QA:", "PASS" if report.gate_passed else "FAIL")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=["counters"])
    parser.add_argument("--raw-root", type=Path, default=Path("pipeline/data/raw"))
    parser.add_argument(
        "--report-root",
        type=Path,
        default=Path("pipeline/qa_reports"),
    )
    args = parser.parse_args(argv)

    report = process_counters_dataset(args.raw_root, args.report_root)
    report_path = args.report_root / "counters" / "dataset-qa.json"
    _print_report(report, report_path)
    return 0 if report.gate_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
