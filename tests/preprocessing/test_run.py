from pathlib import Path

import pytest

from pipeline.preprocessing.run import (
    process_counters_dataset,
    process_counters_recording,
    process_faced_recording,
    process_imaginers_recording,
    process_listeners_recording,
    process_lonely_recording,
)

RAW_ROOT = Path("pipeline/data/raw")
SAMPLE = RAW_ROOT / "counters" / "Subject00_1.edf"
FACED_SAMPLE = Path("Data/sub000/data.bdf")
IMAGINERS_SAMPLE = RAW_ROOT / "imaginers" / "S001" / "S001R01.edf"
LISTENERS_SAMPLE = (
    RAW_ROOT / "listeners" / "ds002722" / "sub-01" / "eeg" / "sub-01_task-run1_eeg.edf"
)
LONELY_SAMPLE = (
    RAW_ROOT
    / "lonely"
    / "ds007827"
    / "sub-01"
    / "eeg"
    / "sub-01_task-RovingOddball_eeg.bdf"
)
requires_counters = pytest.mark.skipif(
    not SAMPLE.exists(),
    reason="ignored Counters data is unavailable",
)
requires_imaginers = pytest.mark.skipif(
    not IMAGINERS_SAMPLE.exists(),
    reason="ignored Imaginers data is unavailable",
)
requires_faced = pytest.mark.skipif(
    not (RAW_ROOT / "faced" / "Data.zip").exists(),
    reason="ignored FACED archive is unavailable",
)
requires_listeners = pytest.mark.skipif(
    not LISTENERS_SAMPLE.exists(),
    reason="ignored Listeners data is unavailable",
)
requires_lonely = pytest.mark.skipif(
    not LONELY_SAMPLE.exists(),
    reason="ignored Lonely data is unavailable",
)


@requires_counters
def test_real_counters_recording_meets_tensor_and_qa_contract():
    result, qa = process_counters_recording(SAMPLE, RAW_ROOT)

    assert result.tensor.shape[1:] == (14, 512)
    assert qa.recording_id == "Subject00_1"
    assert qa.adapter_version == "counters-v1"
    assert qa.artifact.status == "skipped_no_ocular_reference"
    assert qa.original_unit == "µV"
    assert qa.final_unit == "uV"
    assert qa.reject_peak_to_peak_uv == 1000.0
    assert qa.rejection_reasons == {"peak_to_peak_amplitude": qa.rejected_epochs}
    assert qa.retained_duration_seconds == result.retained_coverage_seconds
    assert qa.coverage_fraction == min(
        1.0,
        result.retained_coverage_seconds / result.source_duration_seconds,
    )
    assert qa.failures == ()


@requires_counters
def test_recording_qa_uses_committed_manifest_checksum():
    _, qa = process_counters_recording(SAMPLE, RAW_ROOT)

    assert len(qa.source_checksum) == 64


@requires_faced
def test_real_faced_recording_meets_tensor_and_qa_contract():
    result, qa = process_faced_recording(FACED_SAMPLE, RAW_ROOT)

    assert result.tensor.shape[1:] == (14, 512)
    assert qa.dataset_id == "faced"
    assert qa.recording_id == "sub000"
    assert qa.adapter_version == "faced-v1"
    assert qa.source_path == "faced/Data.zip:Data/sub000/data.bdf"
    assert qa.artifact.status == "skipped_no_ocular_reference"
    assert qa.original_reference == "CPz-acquisition-reference"
    assert qa.original_unit == "µV"
    assert qa.final_unit == "uV"
    assert len(qa.source_checksum) == 64
    assert qa.failures == ()


@requires_counters
def test_counters_batch_writes_aggregate_report(tmp_path):
    report = process_counters_dataset(RAW_ROOT, tmp_path)

    assert report.gate_passed is True
    assert len(report.recordings) == 72
    assert (tmp_path / "counters" / "dataset-qa.json").exists()


@requires_imaginers
def test_real_imaginers_recording_meets_tensor_and_qa_contract():
    result, qa = process_imaginers_recording(IMAGINERS_SAMPLE, RAW_ROOT)

    assert result.tensor.shape[1:] == (14, 512)
    assert qa.dataset_id == "imaginers"
    assert qa.recording_id == "S001R01"
    assert qa.adapter_version == "imaginers-v1"
    assert qa.artifact.status == "skipped_no_ocular_reference"
    assert qa.original_unit == "µV"
    assert qa.final_unit == "uV"
    assert len(qa.source_checksum) == 64
    assert qa.failures == ()


@requires_listeners
def test_real_listeners_recording_meets_tensor_and_qa_contract():
    result, qa = process_listeners_recording(LISTENERS_SAMPLE, RAW_ROOT)

    assert result.tensor.shape[1:] == (14, 512)
    assert qa.dataset_id == "listeners"
    assert qa.recording_id == "ds002722/sub-01/eeg/sub-01_task-run1_eeg"
    assert qa.adapter_version == "listeners-v1"
    assert qa.artifact.status == "skipped_no_ocular_reference"
    assert qa.original_reference == "FCz-acquisition-reference"
    assert qa.original_unit == "µV"
    assert qa.final_unit == "uV"
    assert len(qa.source_checksum) == 32
    assert qa.failures == ()


@requires_lonely
def test_real_lonely_recording_meets_tensor_and_qa_contract():
    result, qa = process_lonely_recording(LONELY_SAMPLE, RAW_ROOT)

    assert result.tensor.shape[1:] == (14, 512)
    assert qa.dataset_id == "lonely"
    assert qa.recording_id == "ds007827/sub-01/eeg/sub-01_task-RovingOddball_eeg"
    assert qa.adapter_version == "lonely-v1"
    assert qa.artifact.status == "skipped_ocular_ica_deferred"
    assert qa.original_reference == "BioSemi-CMS-DRL; BIDS-EEGReference-n/a"
    assert qa.original_unit == "µV"
    assert qa.final_unit == "uV"
    assert len(qa.source_checksum) == 64
    assert qa.failures == ()
