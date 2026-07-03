"""Local model bundle helpers."""

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy
import scipy
import sklearn


def bundle_sha256(path: Path) -> str:
    """Return the SHA-256 digest for a local model bundle file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_bundle_manifest(
    *,
    bundle_path: Path,
    manifest_path: Path,
    metrics: dict,
    feature_count: int,
    class_order: tuple[str, ...],
    project_root: Path | None = None,
) -> dict[str, Any]:
    """Write committed metadata for an ignored local model bundle."""
    root = (Path.cwd() if project_root is None else Path(project_root)).resolve()
    resolved_bundle = Path(bundle_path).resolve()
    try:
        relative_bundle = resolved_bundle.relative_to(root)
    except ValueError as error:
        raise ValueError("bundle_path must be inside project_root") from error

    payload: dict[str, Any] = {
        "model_version": "v0.3.0",
        "bundle_path": relative_bundle.as_posix(),
        "sha256": bundle_sha256(resolved_bundle),
        "feature_count": feature_count,
        "class_order": list(class_order),
        "dependency_versions": {
            "numpy": numpy.__version__,
            "scipy": scipy.__version__,
            "scikit-learn": sklearn.__version__,
        },
        "metrics": metrics,
        "redistribution": "local-only; derived from account-gated FACED data",
    }
    destination = Path(manifest_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return payload
