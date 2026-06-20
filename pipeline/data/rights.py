# pipeline/data/rights.py
"""Rights + availability ledger. A cohort is `cleared` only when both pass."""
import tomllib
from dataclasses import dataclass
from pathlib import Path

from pipeline.data.registry import DatasetEntry

LEDGER_PATH = Path(__file__).parent / "rights_ledger.toml"


@dataclass
class RightsRecord:
    available: bool
    rights_ok: bool
    license: str
    redistribution_note: str


def load_ledger(path: Path = LEDGER_PATH) -> dict[str, RightsRecord]:
    with path.open("rb") as fh:
        raw = tomllib.load(fh)
    return {
        k: RightsRecord(v["available"], v["rights_ok"], v["license"], v["redistribution_note"])
        for k, v in raw.items()
    }


def cleared_cohorts(ledger: dict[str, RightsRecord]) -> set[str]:
    return {k for k, r in ledger.items() if r.available and r.rights_ok}


def ledger_complete(ledger: dict[str, RightsRecord],
                    registry: dict[str, DatasetEntry]) -> list[str]:
    return [ds_id for ds_id in registry if ds_id not in ledger]
