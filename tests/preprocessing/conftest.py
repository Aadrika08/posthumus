import mne
import numpy as np
import pytest

from pipeline.preprocessing.adapters import normalize_counters_channels


@pytest.fixture
def counters_raw():
    names = [
        "Fp1",
        "Fp2",
        "F3",
        "F4",
        "F7",
        "F8",
        "T3",
        "T4",
        "C3",
        "C4",
        "P3",
        "P4",
        "O1",
        "O2",
        "ECG",
    ]
    types = ["eeg"] * 14 + ["ecg"]
    info = mne.create_info(names, sfreq=500.0, ch_types=types)
    times = np.arange(5000) / 500.0
    data = np.vstack(
        [20e-6 * np.sin(2 * np.pi * (index + 2) * times) for index in range(14)]
        + [1e-3 * np.sin(2 * np.pi * times)]
    )
    return mne.io.RawArray(data, info, verbose="ERROR")


@pytest.fixture
def normalized_counters_raw(counters_raw):
    normalized, _, _ = normalize_counters_channels(counters_raw)
    return normalized
