# tests/data/test_rights.py
from pipeline.data.registry import load_registry
from pipeline.data.rights import load_ledger, cleared_cohorts, ledger_complete


def test_ledger_covers_every_registered_dataset():
    assert ledger_complete(load_ledger(), load_registry()) == []


def test_cleared_requires_both_available_and_rights():
    ledger = load_ledger()
    cleared = cleared_cohorts(ledger)
    for ds_id, rec in ledger.items():
        if ds_id in cleared:
            assert rec.available and rec.rights_ok
        else:
            assert not (rec.available and rec.rights_ok)
