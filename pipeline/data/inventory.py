# pipeline/data/inventory.py
"""Inventory + channel-compatibility policy."""
from pipeline.config.target_channels import TARGET_CHANNELS

# Binding v0.1 scientific limit. More than two synthetic target electrodes
# would make cross-dataset spatial comparisons too dependent on interpolation.
MAX_INTERPOLATED_CHANNELS = 2
MAX_MISSING = MAX_INTERPOLATED_CHANNELS


def channel_compat(available: list[str]) -> dict:
    avail = set(available)
    present = [c for c in TARGET_CHANNELS if c in avail]
    missing = [c for c in TARGET_CHANNELS if c not in avail]
    return {
        "present": present,
        "missing": missing,
        "n_present": len(present),
        "n_missing": len(missing),
        "usable": len(missing) <= MAX_MISSING,
    }
