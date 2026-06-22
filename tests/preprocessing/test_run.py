from pathlib import Path

import pytest

from pipeline.preprocessing.run import (
    process_counters_dataset,
    process_counters_recording,
)

RAW_ROOT = Path("pipeline/data/raw")
SAMPLE = RAW_ROOT / "counters" / "Subject00_1.edf"
requires_counters = pytest.mark.skipif(
    not SAMPLE.exists(),
    reason="ignored Counters data is unavailable",
)


@requires_counters
def test_real_counters_recording_meets_tensor_and_qa_contract():
    result, qa = process_counters_recording(SAMPLE, RAW_ROOT)

    assert result.tensor.shape[1:] == (14, 512)
    assert qa.recording_id == "Subject00_1"
    assert qa.artifact.status == "skipped_no_ocular_reference"
    assert qa.original_unit == "µV"
    assert qa.final_unit == "uV"
    assert qa.failures == ()


@requires_counters
def test_recording_qa_uses_committed_manifest_checksum():
    _, qa = process_counters_recording(SAMPLE, RAW_ROOT)

    assert len(qa.source_checksum) == 64


@requires_counters
def test_counters_batch_writes_aggregate_report(tmp_path):
    report = process_counters_dataset(RAW_ROOT, tmp_path)

    assert report.gate_passed is True
    assert len(report.recordings) == 72
    assert (tmp_path / "counters" / "dataset-qa.json").exists()
