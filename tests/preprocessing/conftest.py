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
    normalized, _, _, _ = normalize_counters_channels(counters_raw)
    return normalized


@pytest.fixture
def imaginers_raw():
    names = [
        "Fc5.",
        "Fc3.",
        "Fc1.",
        "Fcz.",
        "Fc2.",
        "Fc4.",
        "Fc6.",
        "C5..",
        "C3..",
        "C1..",
        "Cz..",
        "C2..",
        "C4..",
        "C6..",
        "Cp5.",
        "Cp3.",
        "Cp1.",
        "Cpz.",
        "Cp2.",
        "Cp4.",
        "Cp6.",
        "Fp1.",
        "Fpz.",
        "Fp2.",
        "Af7.",
        "Af3.",
        "Afz.",
        "Af4.",
        "Af8.",
        "F7..",
        "F5..",
        "F3..",
        "F1..",
        "Fz..",
        "F2..",
        "F4..",
        "F6..",
        "F8..",
        "Ft7.",
        "Ft8.",
        "T7..",
        "T8..",
        "T9..",
        "T10.",
        "Tp7.",
        "Tp8.",
        "P7..",
        "P5..",
        "P3..",
        "P1..",
        "Pz..",
        "P2..",
        "P4..",
        "P6..",
        "P8..",
        "Po7.",
        "Po3.",
        "Poz.",
        "Po4.",
        "Po8.",
        "O1..",
        "Oz..",
        "O2..",
        "Iz..",
    ]
    info = mne.create_info(names, sfreq=160.0, ch_types="eeg")
    times = np.arange(1600) / 160.0
    data = np.vstack(
        [15e-6 * np.sin(2 * np.pi * (index + 2) * times) for index in range(64)]
    )
    return mne.io.RawArray(data, info, verbose="ERROR")


@pytest.fixture
def listeners_raw():
    names = [
        "FP1",
        "FPz",
        "FP2",
        "F7",
        "F3",
        "Fz",
        "F4",
        "F8",
        "FT9",
        "FC5",
        "FC1",
        "FC2",
        "FC6",
        "FT10",
        "T7",
        "C3",
        "Cz",
        "C4",
        "T8",
        "TP9",
        "CP5",
        "CP1",
        "CP2",
        "CP6",
        "TP10",
        "P7",
        "P3",
        "Pz",
        "P4",
        "P8",
        "O1",
        "O2",
        "GSR",
        "ECG",
        "VA1",
        "VA2",
        "VAtarg",
    ]
    info = mne.create_info(names, sfreq=1000.0, ch_types="eeg")
    times = np.arange(4000) / 1000.0
    data = np.vstack(
        [10e-6 * np.sin(2 * np.pi * (index + 2) * times) for index in range(37)]
    )
    return mne.io.RawArray(data, info, verbose="ERROR")


@pytest.fixture
def faced_raw():
    names = [
        "Fp1",
        "Fp2",
        "Fz",
        "F3",
        "F4",
        "F7",
        "F8",
        "FC1",
        "FC2",
        "FC5",
        "FC6",
        "Cz",
        "C3",
        "C4",
        "T3",
        "T4",
        "A1",
        "A2",
        "CP1",
        "CP2",
        "CP5",
        "CP6",
        "Pz",
        "P3",
        "P4",
        "T5",
        "T6",
        "PO3",
        "PO4",
        "Oz",
        "O1",
        "O2",
    ]
    info = mne.create_info(names, sfreq=1000.0, ch_types="eeg")
    times = np.arange(4000) / 1000.0
    data = np.vstack(
        [8e-6 * np.sin(2 * np.pi * (index + 2) * times) for index in range(32)]
    )
    return mne.io.RawArray(data, info, verbose="ERROR")


@pytest.fixture
def lonely_raw():
    names = [
        "Fp1",
        "AF7",
        "AF3",
        "F1",
        "F3",
        "F5",
        "F7",
        "FT7",
        "FC5",
        "FC3",
        "FC1",
        "C1",
        "C3",
        "C5",
        "T7",
        "TP7",
        "CP5",
        "CP3",
        "CP1",
        "P1",
        "P3",
        "P5",
        "P7",
        "P9",
        "PO7",
        "PO3",
        "O1",
        "Iz",
        "Oz",
        "POz",
        "Pz",
        "CPz",
        "Fpz",
        "Fp2",
        "AF8",
        "AF4",
        "AFz",
        "Fz",
        "F2",
        "F4",
        "F6",
        "F8",
        "FT8",
        "FC6",
        "FC4",
        "FC2",
        "FCz",
        "Cz",
        "C2",
        "C4",
        "C6",
        "T8",
        "TP8",
        "CP6",
        "CP4",
        "CP2",
        "P2",
        "P4",
        "P6",
        "P8",
        "P10",
        "PO8",
        "PO4",
        "O2",
        "lMast",
        "rMast",
        "vEOG-0",
        "vEOG-1",
        "hEOG-0",
        "hEOG-1",
        "ECG1",
        "ECG2",
        "Status",
    ]
    types = ["eeg"] * 72 + ["stim"]
    info = mne.create_info(names, sfreq=2048.0, ch_types=types)
    times = np.arange(8192) / 2048.0
    data = np.vstack(
        [12e-6 * np.sin(2 * np.pi * (index + 2) * times) for index in range(73)]
    )
    raw = mne.io.RawArray(data, info, verbose="ERROR")
    raw.info["bads"] = ["O2", "vEOG-0"]
    return raw
