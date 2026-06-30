# pipeline/data/rights.py
"""Rights + availability ledger. A cohort is `cleared` only when both pass."""
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pipeline.data.registry import DatasetEntry

LEDGER_PATH = Path(__file__).parent / "rights_ledger.toml"


@dataclass
class RightsRecord:
    available: bool
    rights_ok: bool
    license: str
    redistribution_note: str
    decision: str = ""
    reviewed_on: str = ""
    source_url: str = ""
    artistic_display: bool = False
    derivative_text: bool = False
    waveform_redistribution: bool = False
    basis: str = ""


def load_ledger(path: Path = LEDGER_PATH) -> dict[str, RightsRecord]:
    with path.open("rb") as fh:
        raw = tomllib.load(fh)
    return {
        k: RightsRecord(
            available=v["available"],
            rights_ok=v["rights_ok"],
            license=v["license"],
            redistribution_note=v["redistribution_note"],
            decision=v.get("decision", ""),
            reviewed_on=v.get("reviewed_on", ""),
            source_url=v.get("source_url", ""),
            artistic_display=v.get("artistic_display", False),
            derivative_text=v.get("derivative_text", False),
            waveform_redistribution=v.get("waveform_redistribution", False),
            basis=v.get("basis", ""),
        )
        for k, v in raw.items()
    }


def cleared_cohorts(ledger: dict[str, RightsRecord]) -> set[str]:
    return {k for k, r in ledger.items() if r.available and r.rights_ok}


def ledger_complete(ledger: dict[str, RightsRecord],
                    registry: dict[str, DatasetEntry]) -> list[str]:
    return [ds_id for ds_id in registry if ds_id not in ledger]


def rights_problems(ledger: dict[str, RightsRecord]) -> list[str]:
    """Return one release-blocking evidence problem per incomplete dataset."""
    problems: list[str] = []
    for dataset_id, record in ledger.items():
        complete = True
        if record.decision not in {"go", "no-go"}:
            complete = False
        try:
            date.fromisoformat(record.reviewed_on)
        except ValueError:
            complete = False
        if not record.source_url.startswith("https://"):
            complete = False
        if not record.license or "TBD" in record.license:
            complete = False
        if not record.basis.strip() or not record.redistribution_note.strip():
            complete = False
        permissions = (
            record.artistic_display,
            record.derivative_text,
            record.waveform_redistribution,
        )
        if record.decision == "go" and (not all(permissions) or not record.rights_ok):
            complete = False
        if record.decision == "no-go" and record.rights_ok:
            complete = False
        if not complete:
            problems.append(f"{dataset_id}: incomplete or inconsistent rights decision")
    return problems
