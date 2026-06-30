"""Counters preprocessing orchestration and operator CLI."""

import argparse
from pathlib import Path

from pipeline.data.acquisition import load_manifest
from pipeline.data.registry import REGISTRY_PATH
from pipeline.preprocessing.adapters import (
    CountersAdapter,
    FacedAdapter,
    ImaginersAdapter,
    LONELY_EOG_CHANNELS,
    ListenersAdapter,
    LonelyAdapter,
    LoadedRecording,
)
from pipeline.preprocessing.artifacts import (
    ArtifactOutcome,
    counters_artifact_outcome,
    no_ocular_artifact_outcome,
    ocular_ica_deferred_outcome,
)
from pipeline.preprocessing.config import DEFAULT_CONFIG, PreprocessingConfig
from pipeline.preprocessing.qa import (
    DatasetQA,
    RecordingQA,
    aggregate_dataset_qa,
    failed_recording_qa,
    write_dataset_qa,
)
from pipeline.preprocessing.stages import PreprocessingResult, preprocess_raw

MICROVOLT_UNITS = {"µV", "uV", "microV"}
EXPECTED_RECORDINGS = {
    "counters": 72,
    "faced": 123,
    "imaginers": 1526,
    "listeners": 339,
    "lonely": 99,
}
DatasetAdapter = (
    CountersAdapter | FacedAdapter | ImaginersAdapter | ListenersAdapter | LonelyAdapter
)


def _manifest_digests(dataset_id: str) -> dict[str, str]:
    manifest_path = REGISTRY_PATH.parent / "manifests" / f"{dataset_id}.tsv"
    return {
        entry.path: entry.digest
        for entry in load_manifest(manifest_path)
        if entry.path.endswith((".edf", ".bdf", ".zip"))
    }


def _validate_target_units(
    target_units: dict[str, str],
    target_channels: tuple[str, ...],
) -> None:
    invalid: list[str] = []
    for channel in target_channels:
        unit = target_units.get(channel)
        if unit not in MICROVOLT_UNITS:
            invalid.append(f"{channel}={unit!r}")
    if invalid:
        raise ValueError(
            "target EEG channels must declare microvolt units: " + ", ".join(invalid)
        )


def _process_recording(
    path: Path,
    raw_root: Path,
    adapter: DatasetAdapter,
    artifact: ArtifactOutcome,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> tuple[PreprocessingResult, RecordingQA]:
    loaded: LoadedRecording = adapter.load(path, raw_root)
    _validate_target_units(loaded.provenance.target_units, config.target_channels)
    result = preprocess_raw(loaded.raw, config)
    coverage = min(
        1.0,
        result.retained_coverage_seconds / result.source_duration_seconds,
    )
    digest = _manifest_digests(adapter.dataset_id).get(loaded.provenance.manifest_path, "")
    if not digest:
        raise ValueError(f"missing committed checksum for {loaded.provenance.manifest_path}")
    qa = RecordingQA(
        dataset_id=adapter.dataset_id,
        recording_id=loaded.provenance.recording_id,
        adapter_version=adapter.version,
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
        artifact=artifact,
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


def process_counters_recording(
    path: Path,
    raw_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> tuple[PreprocessingResult, RecordingQA]:
    return _process_recording(
        path,
        raw_root,
        CountersAdapter(),
        counters_artifact_outcome(),
        config,
    )


def process_imaginers_recording(
    path: Path,
    raw_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> tuple[PreprocessingResult, RecordingQA]:
    return _process_recording(
        path,
        raw_root,
        ImaginersAdapter(),
        no_ocular_artifact_outcome("imaginers"),
        config,
    )


def process_faced_recording(
    path: Path,
    raw_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> tuple[PreprocessingResult, RecordingQA]:
    return _process_recording(
        path,
        raw_root,
        FacedAdapter(),
        no_ocular_artifact_outcome("faced"),
        config,
    )


def process_listeners_recording(
    path: Path,
    raw_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> tuple[PreprocessingResult, RecordingQA]:
    return _process_recording(
        path,
        raw_root,
        ListenersAdapter(),
        no_ocular_artifact_outcome("listeners"),
        config,
    )


def process_lonely_recording(
    path: Path,
    raw_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> tuple[PreprocessingResult, RecordingQA]:
    return _process_recording(
        path,
        raw_root,
        LonelyAdapter(),
        ocular_ica_deferred_outcome("lonely", LONELY_EOG_CHANNELS),
        config,
    )


def _process_dataset(
    raw_root: Path,
    report_root: Path,
    adapter: DatasetAdapter,
    artifact: ArtifactOutcome,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> DatasetQA:
    dataset_root = raw_root / adapter.dataset_id
    paths = adapter.discover(dataset_root)
    records: list[RecordingQA] = []
    for path in paths:
        try:
            _, qa = _process_recording(path, raw_root, adapter, artifact, config)
        except ValueError as error:
            qa = failed_recording_qa(
                adapter.dataset_id,
                adapter.recording_id(path, raw_root),
                _source_path_for_failure(adapter, path, raw_root),
                "adapter_or_contract_error",
                str(error),
            )
        except Exception as error:
            qa = failed_recording_qa(
                adapter.dataset_id,
                adapter.recording_id(path, raw_root),
                _source_path_for_failure(adapter, path, raw_root),
                "processing_error",
                f"{type(error).__name__}: {error}",
            )
        records.append(qa)
    report = aggregate_dataset_qa(
        records,
        config.max_dataset_rejection_fraction,
        expected_recordings=EXPECTED_RECORDINGS[adapter.dataset_id],
    )
    write_dataset_qa(report, report_root / adapter.dataset_id / "dataset-qa.json")
    return report


def _source_path_for_failure(
    adapter: DatasetAdapter,
    path: Path,
    raw_root: Path,
) -> str:
    source_path = getattr(adapter, "source_path", None)
    if source_path is not None:
        return source_path(path, raw_root)
    return str(path.relative_to(raw_root))


def process_counters_dataset(
    raw_root: Path,
    report_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> DatasetQA:
    return _process_dataset(
        raw_root,
        report_root,
        CountersAdapter(),
        counters_artifact_outcome(),
        config,
    )


def process_imaginers_dataset(
    raw_root: Path,
    report_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> DatasetQA:
    return _process_dataset(
        raw_root,
        report_root,
        ImaginersAdapter(),
        no_ocular_artifact_outcome("imaginers"),
        config,
    )


def process_faced_dataset(
    raw_root: Path,
    report_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> DatasetQA:
    return _process_dataset(
        raw_root,
        report_root,
        FacedAdapter(),
        no_ocular_artifact_outcome("faced"),
        config,
    )


def process_listeners_dataset(
    raw_root: Path,
    report_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> DatasetQA:
    return _process_dataset(
        raw_root,
        report_root,
        ListenersAdapter(),
        no_ocular_artifact_outcome("listeners"),
        config,
    )


def process_lonely_dataset(
    raw_root: Path,
    report_root: Path,
    config: PreprocessingConfig = DEFAULT_CONFIG,
) -> DatasetQA:
    return _process_dataset(
        raw_root,
        report_root,
        LonelyAdapter(),
        ocular_ica_deferred_outcome("lonely", LONELY_EOG_CHANNELS),
        config,
    )


def _print_report(report: DatasetQA, report_path: Path, dataset_id: str) -> None:
    print(f"report             : {report_path}")
    print(f"recordings         : {len(report.recordings)}")
    print(f"candidate epochs   : {report.candidate_epochs}")
    print(f"retained epochs    : {report.retained_epochs}")
    print(f"rejected epochs    : {report.rejected_epochs}")
    print(f"rejection fraction : {report.rejection_fraction:.6f}")
    if report.gate_failures:
        print(f"gate failures      : {list(report.gate_failures)}")
    print(f"{dataset_id.upper()} QA:", "PASS" if report.gate_passed else "FAIL")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "dataset",
        choices=["counters", "faced", "imaginers", "listeners", "lonely"],
    )
    parser.add_argument("--raw-root", type=Path, default=Path("pipeline/data/raw"))
    parser.add_argument(
        "--report-root",
        type=Path,
        default=Path("pipeline/qa_reports"),
    )
    args = parser.parse_args(argv)

    processors = {
        "counters": process_counters_dataset,
        "faced": process_faced_dataset,
        "imaginers": process_imaginers_dataset,
        "listeners": process_listeners_dataset,
        "lonely": process_lonely_dataset,
    }
    report = processors[args.dataset](args.raw_root, args.report_root)
    report_path = args.report_root / args.dataset / "dataset-qa.json"
    _print_report(report, report_path, args.dataset)
    return 0 if report.gate_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
