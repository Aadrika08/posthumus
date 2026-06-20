from pathlib import Path
from pipeline.data.gate_report import gate_report


def test_gate_report_contract_checks_pass(tmp_path: Path):
    r = gate_report(tmp_path)
    assert r["ledger_complete"] is True
    assert r["fake_corpus_valid"] is True
    assert r["schema_version"] == "1.0.0"
    assert isinstance(r["cleared"], list)
