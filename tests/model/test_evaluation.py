import numpy as np

from pipeline.model.evaluation import (
    expected_calibration_error,
    leave_one_subject_out_splits,
    run_loso_logistic_regression,
)


def test_leave_one_subject_out_splits_have_no_group_overlap():
    groups = np.array(["s1", "s1", "s2", "s2", "s3", "s3"])

    splits = list(leave_one_subject_out_splits(groups))

    assert len(splits) == 3
    for train, test in splits:
        assert set(groups[train]).isdisjoint(set(groups[test]))
        assert len(set(groups[test])) == 1


def test_expected_calibration_error_is_zero_for_perfect_bins():
    y_true = np.array([0, 1, 1, 0])
    y_prob = np.array([0.0, 1.0, 1.0, 0.0])

    assert expected_calibration_error(y_true, y_prob, n_bins=2) == 0.0


def test_run_loso_logistic_regression_returns_metrics_and_predictions():
    features = np.array(
        [
            [0.0, 0.0],
            [0.1, 0.0],
            [2.0, 2.0],
            [2.1, 2.0],
            [0.0, 0.2],
            [2.0, 2.2],
        ],
        dtype=float,
    )
    labels = np.array(["joy", "joy", "sadness", "sadness", "joy", "sadness"])
    groups = np.array(["s1", "s1", "s2", "s2", "s3", "s3"])

    result = run_loso_logistic_regression(features, labels, groups, c_grid=(0.1, 1.0))

    assert result["folds"] == 3
    assert result["classes"] == ["joy", "sadness"]
    assert 0.0 <= result["overall_accuracy"] <= 1.0
    assert 0.0 <= result["balanced_accuracy"] <= 1.0
    assert 0.0 <= result["expected_calibration_error"] <= 1.0
    assert len(result["predictions"]) == 6
    assert len(result["probabilities"]) == 6


def test_run_loso_logistic_regression_uses_single_c_without_inner_grid_search():
    features = np.array(
        [
            [0.0, 0.0],
            [0.1, 0.0],
            [2.0, 2.0],
            [2.1, 2.0],
            [0.0, 0.2],
            [2.0, 2.2],
            [0.2, 0.0],
            [2.2, 2.0],
        ],
        dtype=float,
    )
    labels = np.array(["joy", "joy", "sadness", "sadness", "joy", "sadness", "joy", "sadness"])
    groups = np.array(["s1", "s1", "s2", "s2", "s3", "s3", "s4", "s4"])

    result = run_loso_logistic_regression(features, labels, groups, c_grid=(1.0,))

    assert result["chosen_c_by_subject"] == {
        "s1": 1.0,
        "s2": 1.0,
        "s3": 1.0,
        "s4": 1.0,
    }


def test_run_loso_logistic_regression_rejects_group_length_mismatch():
    features = np.zeros((3, 2), dtype=float)
    labels = np.array(["joy", "joy", "sadness"])
    groups = np.array(["s1", "s1"])

    try:
        run_loso_logistic_regression(features, labels, groups, c_grid=(1.0,))
    except ValueError as error:
        assert "features, labels, and groups must have matching lengths" in str(error)
    else:
        raise AssertionError("length validation did not run")
