"""Evidence-backed v0.1 acceptance and operator release gate."""

import argparse
import sys
from pathlib import Path

from pipeline.corpus.fixtures.fake_corpus import build_fake_corpus
from pipeline.corpus.validator import SCHEMA_VERSION, validate_corpus, validate_semantics
from pipeline.data.evidence import (
    CompatibilityRecord,
    InventoryRecord,
    evidence_problems,
    load_compatibility,
    load_inventory,
)
from pipeline.data.registry import (
    REGISTRY_PATH,
    DatasetEntry,
    load_registry,
    verify_registered_dataset,
)
from pipeline.data.rights import (
    RightsRecord,
    ledger_complete,
    load_ledger,
    rights_problems,
)


def _contract_ready() -> bool:
    fake = build_fake_corpus()
    try:
        validate_corpus(fake)
        return validate_semantics(fake) == []
    except Exception:
        return False


def gate_report(
    raw_root: Path,
    *,
    verify_data: bool = False,
    registry: dict[str, DatasetEntry] | None = None,
    ledger: dict[str, RightsRecord] | None = None,
    inventory: dict[str, InventoryRecord] | None = None,
    compatibility: dict[str, CompatibilityRecord] | None = None,
    manifest_root: Path = REGISTRY_PATH.parent,
) -> dict:
    registry = load_registry() if registry is None else registry
    ledger = load_ledger() if ledger is None else ledger
    inventory = load_inventory() if inventory is None else inventory
    compatibility = load_compatibility() if compatibility is None else compatibility

    missing_ledger = ledger_complete(ledger, registry)
    rights_issues = rights_problems(ledger)
    evidence_issues = evidence_problems(registry, inventory, compatibility)
    contract_ready = _contract_ready()

    eligible_cohorts = sorted(
        dataset_id
        for dataset_id, entry in registry.items()
        if entry.kind == "projection"
        and ledger[dataset_id].rights_ok
        and compatibility[dataset_id].usable
    )
    rejected_cohorts: dict[str, list[str]] = {}
    for dataset_id, entry in registry.items():
        if entry.kind != "projection" or dataset_id in eligible_cohorts:
            continue
        reasons = []
        if not ledger[dataset_id].rights_ok:
            reasons.append("rights-or-availability-no-go")
        if not compatibility[dataset_id].usable:
            reasons.append("scientifically-incompatible")
        rejected_cohorts[dataset_id] = reasons

    required_datasets = sorted(
        {
            *(
                dataset_id
                for dataset_id, entry in registry.items()
                if entry.kind == "training" and entry.release_required
            ),
            *eligible_cohorts,
        }
    )
    deferred_datasets = sorted(
        dataset_id
        for dataset_id, entry in registry.items()
        if not entry.release_required
    )
    data_problems: dict[str, list[str]] = {}
    if verify_data:
        for dataset_id in required_datasets:
            problems = verify_registered_dataset(
                registry[dataset_id],
                raw_root,
                manifest_root,
            )
            if problems:
                data_problems[dataset_id] = problems

    rights_ready = not missing_ledger and not rights_issues
    evidence_ready = not evidence_issues
    release_ready = (
        verify_data
        and contract_ready
        and rights_ready
        and evidence_ready
        and not data_problems
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "contract_ready": contract_ready,
        "rights_ready": rights_ready,
        "evidence_ready": evidence_ready,
        "release_ready": release_ready,
        "eligible_cohorts": eligible_cohorts,
        "cleared": eligible_cohorts,
        "rejected_cohorts": rejected_cohorts,
        "required_datasets": required_datasets,
        "deferred_datasets": deferred_datasets,
        "data_problems": data_problems,
        "rights_problems": [*missing_ledger, *rights_issues],
        "evidence_problems": evidence_issues,
    }


def _print_report(report: dict, verify_data: bool) -> None:
    print("=== v0.1 gate report ===")
    print(f"schema version      : {report['schema_version']}")
    print(f"contract ready      : {report['contract_ready']}")
    print(f"rights decisions    : {report['rights_ready']}")
    print(f"inventory + matrix  : {report['evidence_ready']}")
    print(f"eligible cohorts    : {report['eligible_cohorts']}")
    print(f"rejected cohorts    : {report['rejected_cohorts']}")
    print(f"required datasets   : {report['required_datasets']}")
    print(f"deferred datasets   : {report['deferred_datasets']}")
    if report["rights_problems"]:
        print(f"rights problems     : {report['rights_problems']}")
    if report["evidence_problems"]:
        print(f"evidence problems   : {report['evidence_problems']}")
    if verify_data:
        print(f"data problems       : {report['data_problems'] or '(none)'}")
        print("RELEASE READY:", "YES" if report["release_ready"] else "NO")
    else:
        ready = (
            report["contract_ready"]
            and report["rights_ready"]
            and report["evidence_ready"]
        )
        print("COMMITTED EVIDENCE:", "PASS" if ready else "FAIL")
        print("Run with --release to verify ignored local datasets.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--release",
        action="store_true",
        help="verify ignored local datasets and enforce the operator release gate",
    )
    parser.add_argument(
        "--raw-root",
        type=Path,
        default=Path("pipeline/data/raw"),
    )
    args = parser.parse_args(argv)
    report = gate_report(args.raw_root, verify_data=args.release)
    _print_report(report, args.release)
    if args.release:
        return 0 if report["release_ready"] else 1
    committed_ready = (
        report["contract_ready"]
        and report["rights_ready"]
        and report["evidence_ready"]
    )
    return 0 if committed_ready else 1


if __name__ == "__main__":
    sys.exit(main())
