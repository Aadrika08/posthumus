# tests/data/test_inventory.py
from pipeline.config.target_channels import TARGET_CHANNELS
from pipeline.data.inventory import channel_compat, MAX_MISSING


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
