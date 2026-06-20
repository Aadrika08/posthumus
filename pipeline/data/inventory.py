# pipeline/data/inventory.py
"""Inventory + channel-compatibility reporting.

MAX_MISSING is the max channels that may be absent (and later interpolated)
before a cohort is ruled scientifically unusable. The value here is a
provisional default; the binding value is set against v0.1 inventory + v0.2 QA
data per spec §6a and recorded in the v0.2 gate checklist.
"""
from pipeline.config.target_channels import TARGET_CHANNELS

MAX_MISSING = 2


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
