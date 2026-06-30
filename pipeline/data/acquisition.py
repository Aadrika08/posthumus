"""Dataset acquisition-manifest parsing and local verification."""

import csv
import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path

ANNEX_KEY = re.compile(
    r"^(?P<backend>SHA256E|MD5E)-s(?P<size>\d+)--"
    r"(?P<digest>[0-9a-f]+)(?:\.[^/]+)?$"
)


@dataclass(frozen=True)
class ManifestEntry:
    path: str
    algorithm: str
    digest: str
    size: int


@dataclass(frozen=True)
class AnnexObject:
    algorithm: str
    digest: str
    size: int


def parse_annex_key(key: str) -> AnnexObject:
    match = ANNEX_KEY.fullmatch(key)
    if match is None:
        raise ValueError(f"unsupported git-annex key: {key}")
    backend = match.group("backend")
    algorithm = {"SHA256E": "sha256", "MD5E": "md5"}[backend]
    return AnnexObject(
        algorithm=algorithm,
        digest=match.group("digest"),
        size=int(match.group("size")),
    )


def load_manifest(path: Path) -> list[ManifestEntry]:
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        return [
            ManifestEntry(
                path=row["path"],
                algorithm=row["algorithm"],
                digest=row["digest"],
                size=int(row["size"]),
            )
            for row in reader
        ]


def annex_manifest(root: Path, paths: list[Path]) -> list[ManifestEntry]:
    entries: list[ManifestEntry] = []
    for path in sorted(paths):
        key = Path(os.readlink(path)).name
        parsed = parse_annex_key(key)
        entries.append(
            ManifestEntry(
                path=str(path.relative_to(root)),
                algorithm=parsed.algorithm,
                digest=parsed.digest,
                size=parsed.size,
            )
        )
    return entries


def physionet_manifest(checksums: Path, data_root: Path) -> list[ManifestEntry]:
    entries: list[ManifestEntry] = []
    for line in checksums.read_text().splitlines():
        digest, relative = line.split(maxsplit=1)
        relative = relative.lstrip("*")
        entries.append(
            ManifestEntry(
                path=relative,
                algorithm="sha256",
                digest=digest,
                size=(data_root / relative).stat().st_size,
            )
        )
    return entries


def write_manifest(path: Path, entries: list[ManifestEntry]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["path", "algorithm", "digest", "size"])
        for entry in entries:
            writer.writerow([entry.path, entry.algorithm, entry.digest, entry.size])


def _digest(path: Path, algorithm: str) -> str:
    hasher = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def verify_manifest(root: Path, entries: list[ManifestEntry]) -> list[str]:
    problems: list[str] = []
    for entry in entries:
        path = root / entry.path
        if not path.exists():
            problems.append(f"missing: {entry.path}")
        elif path.stat().st_size != entry.size:
            problems.append(f"size mismatch: {entry.path}")
        elif _digest(path, entry.algorithm) != entry.digest:
            problems.append(f"checksum mismatch: {entry.path}")
    return problems
