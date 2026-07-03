import numpy as np
import pytest

from pipeline.model.dataset import build_labeled_feature_rows
from pipeline.model.faced_labels import StimulusInterval
from pipeline.preprocessing.stages import PreprocessingResult


def _result() -> PreprocessingResult:
    tensor = np.ones((4, 14, 512), dtype=np.float32)
    return PreprocessingResult(
        tensor=tensor,
        epoch_starts_seconds=np.array([10.0, 12.0, 30.0, 100.0]),
        channel_order=tuple(f"ch{i}" for i in range(14)),
        sfreq=128.0,
        unit="uV",
        reference="common-average",
        l_freq=0.5,
        h_freq=45.0,
        candidate_epochs=4,
        retained_epochs=4,
        rejected_epochs=0,
        rejection_fraction=0.0,
        source_duration_seconds=120.0,
        retained_coverage_seconds=10.0,
    )


def test_build_labeled_feature_rows_skips_unlabeled_epochs():
    rows = build_labeled_feature_rows(
        subject_id="sub000",
        result=_result(),
        intervals=(
            StimulusInterval(1, "joy", 10.0, 20.0),
            StimulusInterval(2, "neutral", 30.0, 40.0),
        ),
    )

    assert rows.features.shape == (3, 70)
    assert rows.labels == ("joy", "joy", "neutral")
    assert rows.groups == ("sub000", "sub000", "sub000")
    assert rows.audit["unlabeled_epochs"] == 1


def test_build_labeled_feature_rows_rejects_subject_with_no_labeled_epochs():
    with pytest.raises(ValueError, match="sub000 has no labeled retained epochs"):
        build_labeled_feature_rows(
            subject_id="sub000",
            result=_result(),
            intervals=(StimulusInterval(1, "joy", 200.0, 220.0),),
        )


def test_build_labeled_feature_rows_rejects_epoch_count_mismatch():
    result = _result()
    mismatched = PreprocessingResult(
        tensor=result.tensor[:3],
        epoch_starts_seconds=result.epoch_starts_seconds,
        channel_order=result.channel_order,
        sfreq=result.sfreq,
        unit=result.unit,
        reference=result.reference,
        l_freq=result.l_freq,
        h_freq=result.h_freq,
        candidate_epochs=result.candidate_epochs,
        retained_epochs=3,
        rejected_epochs=result.rejected_epochs,
        rejection_fraction=result.rejection_fraction,
        source_duration_seconds=result.source_duration_seconds,
        retained_coverage_seconds=result.retained_coverage_seconds,
    )

    with pytest.raises(ValueError, match="epoch start count does not match tensor rows"):
        build_labeled_feature_rows(
            subject_id="sub000",
            result=mismatched,
            intervals=(StimulusInterval(1, "joy", 10.0, 20.0),),
        )
