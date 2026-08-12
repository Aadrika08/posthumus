"""Validate and package the access-controlled private-preview fallback."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path
from typing import Any, Iterable, Mapping

from pipeline.corpus.validator import validate_corpus, validate_semantics

CONTACT = "hello@aadrikas.space"
FORBIDDEN_PREVIEW_KEYS = {
    "curator",
    "primary_reviewer",
    "secondary_reviewer",
    "session_id",
    "source_path",
    "source_recordings",
    "waveform_ref",
}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def validate_private_preview(
    corpus: Mapping[str, Any],
    *,
    expected_subjects: int = 265,
) -> list[str]:
    errors: list[str] = []
    try:
        validate_corpus(dict(corpus))
    except Exception as exc:
        errors.append(f"schema validation failed: {exc}")
        return errors
    errors.extend(validate_semantics(dict(corpus)))
    subjects = corpus.get("subjects", [])
    if len(subjects) != expected_subjects:
        errors.append(f"expected {expected_subjects} subjects, found {len(subjects)}")
    for subject in subjects:
        corpus_id = subject["corpus_id"]
        letter = subject.get("letter")
        if not isinstance(letter, Mapping):
            errors.append(f"{corpus_id}: missing letter")
            continue
        if letter.get("status") != "generated":
            errors.append(f"{corpus_id}: preview letter status must be generated")
        if letter.get("reviewed") is not False:
            errors.append(f"{corpus_id}: preview letter must be unreviewed")
        if letter.get("publication_ready") is not False:
            errors.append(f"{corpus_id}: preview letter cannot be publication-ready")
        if not letter.get("draft_text") or not letter.get("text_sha256"):
            errors.append(f"{corpus_id}: preview letter text/hash is missing")
        if letter.get("raw_ref") is not None or letter.get("curator") is not None:
            errors.append(f"{corpus_id}: restricted editorial metadata leaked")
        qc_result = letter.get("qc_result", {})
        if qc_result.get("passed") is not True:
            qc_errors = qc_result.get("errors")
            if (
                not isinstance(qc_errors, list)
                or not qc_errors
                or not all(isinstance(error, str) and error for error in qc_errors)
            ):
                errors.append(
                    f"{corpus_id}: failed preview QC lacks actionable error metadata"
                )
        if "waveform_ref" in subject:
            errors.append(f"{corpus_id}: waveform_ref is not cleared for preview")

    serialized = json.dumps(corpus, ensure_ascii=False, sort_keys=True)
    for key in FORBIDDEN_PREVIEW_KEYS:
        if f'"{key}"' in serialized and key not in {"curator"}:
            errors.append(f"preview contains restricted key: {key}")
    if "/home/" in serialized or "\\Users\\" in serialized:
        errors.append("preview contains a local filesystem path")
    return errors


REVIEWED_STATUSES = {"curated", "double-read"}


def validate_publication(
    corpus: Mapping[str, Any],
    *,
    expected_subjects: int = 265,
) -> list[str]:
    """Validate a corpus that records completed human review.

    The preview validator asserts every letter is unreviewed; once a human has
    read them that assertion is false, so publication gets its own contract.
    The invariant that carries over unchanged is the one about identity: a
    reviewer's name never ships in the corpus, only in the review ledger.
    """
    errors: list[str] = []
    try:
        validate_corpus(dict(corpus))
    except Exception as exc:
        errors.append(f"schema validation failed: {exc}")
        return errors
    errors.extend(validate_semantics(dict(corpus)))
    subjects = corpus.get("subjects", [])
    if len(subjects) != expected_subjects:
        errors.append(f"expected {expected_subjects} subjects, found {len(subjects)}")
    for subject in subjects:
        corpus_id = subject["corpus_id"]
        letter = subject.get("letter")
        if not isinstance(letter, Mapping):
            errors.append(f"{corpus_id}: missing letter")
            continue
        if letter.get("status") not in REVIEWED_STATUSES:
            errors.append(
                f"{corpus_id}: published letter status must record the reads performed"
            )
        if letter.get("reviewed") is not True:
            errors.append(f"{corpus_id}: published letter must be reviewed")
        if not letter.get("draft_text") or not letter.get("text_sha256"):
            errors.append(f"{corpus_id}: published letter text/hash is missing")
        if letter.get("raw_ref") is not None or letter.get("curator") is not None:
            errors.append(f"{corpus_id}: restricted editorial metadata leaked")
        qc_result = letter.get("qc_result", {})
        # A reader approving a flagged draft records that they read it. It does
        # not clear writing the project says cannot advance as written.
        if letter.get("publication_ready") is True and qc_result.get("passed") is not True:
            errors.append(
                f"{corpus_id}: publication-ready despite an unresolved automated finding"
            )
        if qc_result.get("passed") is not True:
            qc_errors = qc_result.get("errors")
            if (
                not isinstance(qc_errors, list)
                or not qc_errors
                or not all(isinstance(error, str) and error for error in qc_errors)
            ):
                errors.append(f"{corpus_id}: failed QC lacks actionable error metadata")
        if "waveform_ref" in subject:
            errors.append(f"{corpus_id}: waveform_ref is not cleared for publication")

    serialized = json.dumps(corpus, ensure_ascii=False, sort_keys=True)
    for key in FORBIDDEN_PREVIEW_KEYS:
        if f'"{key}"' in serialized and key not in {"curator"}:
            errors.append(f"publication corpus contains restricted key: {key}")
    if "/home/" in serialized or "\\Users\\" in serialized:
        errors.append("publication corpus contains a local filesystem path")
    return errors


def _zip_text(archive: zipfile.ZipFile, name: str, text: str) -> None:
    info = zipfile.ZipInfo(name, date_time=(2026, 7, 26, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    archive.writestr(info, text.encode("utf-8"))


def package_private_preview(
    *,
    corpus_path: Path,
    web_out: Path,
    destination_dir: Path,
) -> tuple[Path, str]:
    corpus_bytes = corpus_path.read_bytes()
    corpus = json.loads(corpus_bytes)
    errors = validate_private_preview(corpus)
    if errors:
        raise ValueError("private-preview gate failed: " + "; ".join(errors[:20]))
    if not (web_out / "index.html").exists():
        raise ValueError(f"{web_out}: static web export is missing")

    corpus_hash = sha256_bytes(corpus_bytes)
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        capture_output=True,
        check=True,
        text=True,
    ).stdout.strip()
    destination_dir.mkdir(parents=True, exist_ok=True)
    archive_path = destination_dir / f"letters-private-preview-{corpus_hash[:12]}.zip"
    access_note = f"""# Private review preview

This archive contains 265 AI-generated, unreviewed drafts. Some are explicitly
flagged for editorial repair. It is not a public release, participant testimony,
or publication-ready editorial work.

- Allowed viewers: the project team and reviewers they explicitly authorize.
- Access mechanism: possession of this local archive; store it only in an
  access-controlled location.
- Do not reshare or publish.
- Review/expiry date: 2026-08-02.
- Withdrawal or correction: {CONTACT}

All 265 drafts require primary human review. All 99 Lonely drafts require a
distinct second reader before any public release.
"""
    manifest = {
        "kind": "private-preview",
        "source_commit": commit,
        "corpus_sha256": corpus_hash,
        "subjects": len(corpus["subjects"]),
        "letters": sum("letter" in subject for subject in corpus["subjects"]),
        "reviewed_letters": 0,
        "automated_qc_passed": sum(
            subject["letter"]["qc_result"]["passed"] is True
            for subject in corpus["subjects"]
        ),
        "automated_qc_needs_human": sum(
            subject["letter"]["qc_result"]["passed"] is not True
            for subject in corpus["subjects"]
        ),
        "contact": CONTACT,
        "review_date": "2026-08-02",
    }
    with zipfile.ZipFile(archive_path, "w") as archive:
        for path in sorted(web_out.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(web_out).as_posix())
        _zip_text(archive, "PRIVATE_PREVIEW_ACCESS.md", access_note)
        _zip_text(
            archive,
            "PRIVATE_PREVIEW_MANIFEST.json",
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        )
    bundle_hash = sha256_bytes(archive_path.read_bytes())
    checksum_path = archive_path.with_suffix(archive_path.suffix + ".sha256")
    checksum_path.write_text(
        f"{bundle_hash}  {archive_path.name}\n",
        encoding="utf-8",
    )
    return archive_path, bundle_hash


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("web/public/corpus.json"))
    parser.add_argument("--web-out", type=Path, default=Path("web/out"))
    parser.add_argument("--destination", type=Path, default=Path("dist/private-preview"))
    parser.add_argument("--validate-only", action="store_true")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    corpus = json.loads(args.corpus.read_text(encoding="utf-8"))
    errors = validate_private_preview(corpus)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    if args.validate_only:
        print("private-preview corpus gate passed")
        return 0
    archive, digest = package_private_preview(
        corpus_path=args.corpus,
        web_out=args.web_out,
        destination_dir=args.destination,
    )
    print(f"archive: {archive}")
    print(f"sha256 : {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
