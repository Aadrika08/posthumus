"""Validate corpus documents against the versioned JSON Schema."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_VERSION = "1.0.0"
SCHEMA_PATH = Path(__file__).parent / "schema" / "corpus-v1.schema.json"

with SCHEMA_PATH.open() as fh:
    _SCHEMA = json.load(fh)
_VALIDATOR = Draft202012Validator(_SCHEMA)


def validate_corpus(doc: dict) -> None:
    """Raise jsonschema.ValidationError if doc is invalid; return None if valid."""
    _VALIDATOR.validate(doc)
EMOTION_ORDER = ["amusement", "inspiration", "joy", "tenderness", "anger",
                 "fear", "disgust", "sadness", "neutral"]


def validate_semantics(doc: dict) -> list[str]:
    """Return list of semantic errors (empty list = valid). Assumes doc already passed schema validation."""
    errors: list[str] = []
    ids = {s["subject_id"] for s in doc.get("subjects", [])}

    for s in doc.get("subjects", []):
        sid = s["subject_id"]
        pred = s.get("prediction")
        if pred is None:
            continue
        dist = pred["distribution"]
        total = sum(dist[e] for e in EMOTION_ORDER)
        if abs(total - 1.0) > 1e-6:
            errors.append(f"{sid}: distribution does not sum to 1 (got {total})")
        argmax = max(EMOTION_ORDER, key=lambda e: dist[e])
        if pred["dominant_emotion"] != argmax:
            errors.append(f"{sid}: dominant_emotion {pred['dominant_emotion']} != argmax {argmax}")
        dur = s["duration_seconds"]
        for key in ("highest_confidence_moment", "lowest_confidence_moment"):
            if pred[key]["t_seconds"] > dur:
                errors.append(f"{sid}: {key} t_seconds exceeds duration ({dur}s)")

    for e in doc.get("edges", []):
        if e["source"] == e["target"]:
            errors.append(f"self-edge on {e['source']} ({e['edge_id']})")
        for endpoint in (e["source"], e["target"]):
            if endpoint not in ids:
                errors.append(f"edge {e['edge_id']} references unknown subject {endpoint}")
    return errors
