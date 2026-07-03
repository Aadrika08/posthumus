import numpy as np
import pytest

from pipeline.model.config import FEATURE_ORDER
from pipeline.model.features import differential_entropy_features


def test_differential_entropy_features_return_locked_shape_and_order():
    rng = np.random.default_rng(23)
    tensor = rng.normal(size=(3, 14, 512)).astype(np.float32)

    features, order = differential_entropy_features(tensor, sfreq=128.0)

    assert features.shape == (3, 70)
    assert order == FEATURE_ORDER
    assert np.isfinite(features).all()


def test_differential_entropy_features_are_deterministic():
    rng = np.random.default_rng(23)
    tensor = rng.normal(size=(2, 14, 512)).astype(np.float32)

    first, first_order = differential_entropy_features(tensor, sfreq=128.0)
    second, second_order = differential_entropy_features(tensor, sfreq=128.0)

    np.testing.assert_array_equal(first, second)
    assert first_order == second_order


def test_differential_entropy_rejects_wrong_tensor_shape():
    tensor = np.zeros((2, 13, 512), dtype=np.float32)

    with pytest.raises(ValueError, match="expected tensor shape"):
        differential_entropy_features(tensor, sfreq=128.0)


def test_differential_entropy_rejects_non_finite_input():
    tensor = np.zeros((2, 14, 512), dtype=np.float32)
    tensor[0, 0, 0] = np.nan

    with pytest.raises(ValueError, match="input tensor contains non-finite values"):
        differential_entropy_features(tensor, sfreq=128.0)


@pytest.mark.parametrize("sfreq", [0.0, -1.0, float("nan"), 80.0])
def test_differential_entropy_rejects_invalid_sampling_frequency(sfreq: float):
    tensor = np.zeros((2, 14, 512), dtype=np.float32)

    with pytest.raises(ValueError, match="sampling frequency"):
        differential_entropy_features(tensor, sfreq=sfreq)
