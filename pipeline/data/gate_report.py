"""v0.1 acceptance-gate report. Contract checks (schema + ledger completeness)
must pass in CI; dataset-download/cleared checks are reported (datasets are
operator-downloaded, not present in CI)."""
import sys
from pathlib import Path

from pipeline.corpus.fixtures.fake_corpus import build_fake_corpus
from pipeline.corpus.validator import SCHEMA_VERSION, validate_corpus, validate_semantics
from pipeline.data.registry import load_registry
from pipeline.data.rights import cleared_cohorts, ledger_complete, load_ledger


def gate_report(raw_root: Path) -> dict:
    registry = load_registry()
    ledger = load_ledger()
    missing_entries = ledger_complete(ledger, registry)

    fake = build_fake_corpus()
    try:
        validate_corpus(fake)
        sem = validate_semantics(fake)
        fake_ok = sem == []
    except Exception:
        fake_ok = False

    return {
        "ledger_complete": missing_entries == [],
        "cleared": sorted(cleared_cohorts(ledger)),
        "fake_corpus_valid": fake_ok,
        "schema_version": SCHEMA_VERSION,
    }


def main() -> int:
    r = gate_report(Path("pipeline/data/raw"))
    print("=== v0.1 gate report ===")
    print(f"schema_version      : {r['schema_version']}")
    print(f"ledger complete     : {r['ledger_complete']}")
    print(f"fake corpus valid   : {r['fake_corpus_valid']}")
    print(f"cleared cohorts     : {r['cleared'] or '(none yet — awaiting downloads + license review)'}")
    ok = r["ledger_complete"] and r["fake_corpus_valid"]
    print("CONTRACT CHECKS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
