"""Deterministic preprocessing QA records and dataset gates."""

import json
from dataclasses import dataclass
from pathlib import Path

from pipeline.preprocessing.artifacts import ArtifactOutcome


@dataclass(frozen=True)
class RecordingQA:
    dataset_id: str
    recording_id: str
    adapter_version: str
    source_path: str
    source_checksum: str
    original_channels: tuple[str, ...]
    normalized_channels: tuple[str, ...]
    aliases: dict[str, str]
    dropped_channels: tuple[str, ...]
    original_sfreq: float
    final_sfreq: float
    original_reference: str
    final_reference: str
    original_unit: str
    final_unit: str
    l_freq: float
    h_freq: float
    artifact: ArtifactOutcome
    bad_channels: tuple[str, ...]
    candidate_epochs: int
    retained_epochs: int
    rejected_epochs: int
    reject_peak_to_peak_uv: float
    rejection_reasons: dict[str, int]
    rejection_fraction: float
    source_duration_seconds: float
    retained_duration_seconds: float
    coverage_fraction: float
    tensor_shape: tuple[int, int, int]
    tensor_dtype: str
    warnings: tuple[str, ...]
    failures: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "dataset_id": self.dataset_id,
            "recording_id": self.recording_id,
            "adapter_version": self.adapter_version,
            "source_path": self.source_path,
            "source_checksum": self.source_checksum,
            "original_channels": list(self.original_channels),
            "normalized_channels": list(self.normalized_channels),
            "aliases": self.aliases,
            "dropped_channels": list(self.dropped_channels),
            "original_sfreq": self.original_sfreq,
            "final_sfreq": self.final_sfreq,
            "original_reference": self.original_reference,
            "final_reference": self.final_reference,
            "original_unit": self.original_unit,
            "final_unit": self.final_unit,
            "l_freq": self.l_freq,
            "h_freq": self.h_freq,
            "artifact": self.artifact.to_dict(),
            "bad_channels": list(self.bad_channels),
            "candidate_epochs": self.candidate_epochs,
            "retained_epochs": self.retained_epochs,
            "rejected_epochs": self.rejected_epochs,
            "reject_peak_to_peak_uv": self.reject_peak_to_peak_uv,
            "rejection_reasons": self.rejection_reasons,
            "rejection_fraction": round(self.rejection_fraction, 6),
            "source_duration_seconds": round(self.source_duration_seconds, 6),
            "retained_duration_seconds": round(self.retained_duration_seconds, 6),
            "coverage_fraction": round(self.coverage_fraction, 6),
            "tensor_shape": list(self.tensor_shape),
            "tensor_dtype": self.tensor_dtype,
            "warnings": list(self.warnings),
            "failures": list(self.failures),
        }


@dataclass(frozen=True)
class DatasetQA:
    dataset_id: str
    recordings: tuple[RecordingQA, ...]
    candidate_epochs: int
    retained_epochs: int
    rejected_epochs: int
    rejection_fraction: float
    rejection_ceiling: float
    flagged_recordings: tuple[str, ...]
    gate_passed: bool
    gate_failures: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "dataset_id": self.dataset_id,
            "recordings": [
                record.to_dict()
                for record in sorted(
                    self.recordings,
                    key=lambda item: item.recording_id,
                )
            ],
            "candidate_epochs": self.candidate_epochs,
            "retained_epochs": self.retained_epochs,
            "rejected_epochs": self.rejected_epochs,
            "rejection_fraction": round(self.rejection_fraction, 6),
            "rejection_ceiling": self.rejection_ceiling,
            "flagged_recordings": list(self.flagged_recordings),
            "gate_passed": self.gate_passed,
            "gate_failures": list(self.gate_failures),
        }


def failed_recording_qa(
    dataset_id: str,
    recording_id: str,
    source_path: str,
    category: str,
    message: str,
) -> RecordingQA:
    return RecordingQA(
        dataset_id=dataset_id,
        recording_id=recording_id,
        adapter_version="unknown",
        source_path=source_path,
        source_checksum="",
        original_channels=(),
        normalized_channels=(),
        aliases={},
        dropped_channels=(),
        original_sfreq=0.0,
        final_sfreq=0.0,
        original_reference="unknown",
        final_reference="not-applied",
        original_unit="unknown",
        final_unit="unknown",
        l_freq=0.0,
        h_freq=0.0,
        artifact=ArtifactOutcome(
            status="not-run",
            components=(),
            scores=(),
            fallback_used=False,
            note="artifact processing did not run",
        ),
        bad_channels=(),
        candidate_epochs=0,
        retained_epochs=0,
        rejected_epochs=0,
        reject_peak_to_peak_uv=0.0,
        rejection_reasons={},
        rejection_fraction=1.0,
        source_duration_seconds=0.0,
        retained_duration_seconds=0.0,
        coverage_fraction=0.0,
        tensor_shape=(0, 14, 512),
        tensor_dtype="unknown",
        warnings=(),
        failures=(f"{category}: {message}",),
    )


def aggregate_dataset_qa(
    records: list[RecordingQA],
    rejection_ceiling: float,
    expected_recordings: int | None = None,
) -> DatasetQA:
    ordered = tuple(sorted(records, key=lambda item: item.recording_id))
    candidate = sum(record.candidate_epochs for record in ordered)
    retained = sum(record.retained_epochs for record in ordered)
    rejected = sum(record.rejected_epochs for record in ordered)
    rejection_fraction = rejected / candidate if candidate else 1.0
    flagged = tuple(
        record.recording_id
        for record in ordered
        if record.rejection_fraction > rejection_ceiling
        or record.failures
        or record.retained_epochs == 0
    )
    failures: list[str] = []
    if not ordered:
        failures.append("no recordings processed")
    if expected_recordings is not None and len(ordered) != expected_recordings:
        failures.append(f"expected {expected_recordings} recordings, found {len(ordered)}")
    failed_ids = [record.recording_id for record in ordered if record.failures]
    if failed_ids:
        failures.append(f"recording failures: {', '.join(failed_ids)}")
    empty_ids = [
        record.recording_id
        for record in ordered
        if not record.failures and record.retained_epochs == 0
    ]
    if empty_ids:
        failures.append(f"recordings with no retained epochs: {', '.join(empty_ids)}")
    if rejection_fraction > rejection_ceiling:
        failures.append(
            f"aggregate rejection {rejection_fraction:.6f} exceeds "
            f"{rejection_ceiling:.6f}"
        )
    dataset_id = ordered[0].dataset_id if ordered else "unknown"
    return DatasetQA(
        dataset_id=dataset_id,
        recordings=ordered,
        candidate_epochs=candidate,
        retained_epochs=retained,
        rejected_epochs=rejected,
        rejection_fraction=rejection_fraction,
        rejection_ceiling=rejection_ceiling,
        flagged_recordings=flagged,
        gate_passed=not failures,
        gate_failures=tuple(failures),
    )


def write_dataset_qa(report: DatasetQA, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n")
    return path
