import json

from pipeline.preprocessing.artifacts import counters_artifact_outcome
from pipeline.preprocessing.qa import (
    RecordingQA,
    aggregate_dataset_qa,
    write_dataset_qa,
)


def _record(recording_id: str, candidate: int, rejected: int) -> RecordingQA:
    retained = candidate - rejected
    coverage = retained / candidate
    return RecordingQA(
        dataset_id="counters",
        recording_id=recording_id,
        adapter_version="counters-v1",
        source_path=f"counters/{recording_id}.edf",
        source_checksum="abc",
        original_channels=("Fp1", "T3", "ECG"),
        normalized_channels=("Fp1", "T7"),
        aliases={"T3": "T7"},
        dropped_channels=("ECG",),
        original_sfreq=500.0,
        final_sfreq=128.0,
        original_reference="interconnected-ear-reference",
        final_reference="common-average",
        original_unit="uV",
        final_unit="uV",
        l_freq=0.5,
        h_freq=45.0,
        artifact=counters_artifact_outcome(),
        bad_channels=(),
        candidate_epochs=candidate,
        retained_epochs=retained,
        rejected_epochs=rejected,
        reject_peak_to_peak_uv=1000.0,
        rejection_reasons={"peak_to_peak_amplitude": rejected},
        rejection_fraction=rejected / candidate,
        source_duration_seconds=10.0,
        retained_duration_seconds=10.0 * coverage,
        coverage_fraction=coverage,
        tensor_shape=(retained, 14, 512),
        tensor_dtype="float32",
        warnings=(),
        failures=(),
    )


def test_aggregate_qa_enforces_dataset_rejection_ceiling():
    passing = aggregate_dataset_qa([_record("a", 10, 1), _record("b", 10, 2)], 0.20)
    failing = aggregate_dataset_qa([_record("a", 10, 3)], 0.20)

    assert passing.gate_passed is True
    assert passing.rejection_ceiling == 0.20
    assert failing.gate_passed is False
    assert "aggregate rejection" in failing.gate_failures[0]


def test_aggregate_qa_enforces_expected_recording_count():
    report = aggregate_dataset_qa(
        [_record("a", 10, 1)],
        0.20,
        expected_recordings=2,
    )

    assert report.gate_passed is False
    assert "expected 2 recordings, found 1" in report.gate_failures


def test_qa_json_is_deterministic(tmp_path):
    report = aggregate_dataset_qa([_record("b", 10, 1), _record("a", 10, 0)], 0.20)
    first = write_dataset_qa(report, tmp_path / "report.json")
    second = write_dataset_qa(report, tmp_path / "report-2.json")

    assert first.read_text() == second.read_text()
    assert [item["recording_id"] for item in json.loads(first.read_text())["recordings"]] == [
        "a",
        "b",
    ]
    assert json.loads(first.read_text())["rejection_ceiling"] == 0.2
