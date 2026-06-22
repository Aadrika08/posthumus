# tests/data/test_inventory.py
from pipeline.config.target_channels import TARGET_CHANNELS
from pipeline.data.evidence import load_compatibility
from pipeline.data.inventory import (
    MAX_INTERPOLATED_CHANNELS,
    MAX_MISSING,
    channel_compat,
)


def test_target_is_fourteen_channels():
    assert len(TARGET_CHANNELS) == 14


def test_full_match_is_usable():
    r = channel_compat(TARGET_CHANNELS + ["Cz", "Pz"])
    assert r["missing"] == []
    assert r["n_present"] == 14
    assert r["usable"] is True


def test_too_many_missing_is_unusable():
    available = TARGET_CHANNELS[: 14 - (MAX_MISSING + 1)]  # drop MAX_MISSING+1 channels
    r = channel_compat(available)
    assert r["n_missing"] == MAX_MISSING + 1
    assert r["usable"] is False


def test_max_missing_alias_matches_binding_interpolation_limit():
    assert MAX_MISSING == MAX_INTERPOLATED_CHANNELS == 2


def test_watchers_are_rejected_by_committed_matrix():
    watchers = load_compatibility()["watchers"]
    assert watchers.usable is False
    assert watchers.present == ["O1", "O2"]
    assert watchers.n_missing == 12


def test_scientifically_usable_projection_cohorts_are_explicit():
    report = load_compatibility()
    usable = {
        dataset_id
        for dataset_id in (
            "sleepers",
            "counters",
            "imaginers",
            "watchers",
            "lonely",
            "listeners",
            "recovered",
        )
        if report[dataset_id].usable
    }
    assert usable == {"counters", "imaginers", "lonely", "listeners"}
