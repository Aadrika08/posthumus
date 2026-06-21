# tests/data/test_rights.py
from pipeline.data.registry import load_registry
from pathlib import Path

from pipeline.data.rights import (
    cleared_cohorts,
    ledger_complete,
    load_ledger,
    rights_problems,
)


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


def test_provisional_ledger_is_not_release_ready():
    problems = rights_problems(load_ledger())
    assert {problem.split(":", 1)[0] for problem in problems} == set(load_ledger())


def test_final_rights_record_is_release_ready(tmp_path: Path):
    ledger_path = tmp_path / "rights.toml"
    ledger_path.write_text(
        """
[watchers]
available = true
rights_ok = true
decision = "go"
reviewed_on = "2026-06-21"
source_url = "https://example.test/license"
license = "Example-1.0"
artistic_display = true
derivative_text = true
waveform_redistribution = true
basis = "The cited license permits use, adaptation, and redistribution."
redistribution_note = "Attribution is required."
""".strip()
    )

    assert rights_problems(load_ledger(ledger_path)) == []
