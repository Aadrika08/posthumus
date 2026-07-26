"""Validate corpus documents against the versioned JSON Schema."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_VERSION = "1.1.0"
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
    subjects = doc.get("subjects", [])
    corpus_ids = [s.get("corpus_id") for s in subjects]
    ids = set(corpus_ids)
    if len(ids) != len(corpus_ids):
        errors.append("duplicate corpus_id")

    for s in subjects:
        sid = s["subject_id"]
        expected_corpus_id = f"{s['cohort']}/{sid}"
        if s.get("corpus_id") != expected_corpus_id:
            errors.append(
                f"{sid}: corpus_id {s.get('corpus_id')!r} != {expected_corpus_id!r}"
            )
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

        letter = s.get("letter")
        if letter is not None:
            status = letter["status"]
            reviewed = letter.get("reviewed")
            publication_ready = letter.get("publication_ready")
            if status == "generated" and reviewed is not False:
                errors.append(f"{expected_corpus_id}: generated letter must be unreviewed")
            if status == "generated" and publication_ready is not False:
                errors.append(
                    f"{expected_corpus_id}: generated letter cannot be publication-ready"
                )
            if letter.get("draft_text") is not None:
                from hashlib import sha256

                actual_hash = sha256(letter["draft_text"].encode("utf-8")).hexdigest()
                if letter.get("text_sha256") != actual_hash:
                    errors.append(f"{expected_corpus_id}: letter text_sha256 mismatch")

    seen_edges: set[str] = set()
    for e in doc.get("edges", []):
        if e["source"] == e["target"]:
            errors.append(f"self-edge on {e['source']} ({e['edge_id']})")
        canonical_source, canonical_target = sorted((e["source"], e["target"]))
        expected_edge_id = f"{canonical_source}--{canonical_target}"
        if e["source"] != canonical_source or e["target"] != canonical_target:
            errors.append(f"edge {e['edge_id']} endpoints are not canonical")
        if e["edge_id"] != expected_edge_id:
            errors.append(f"edge {e['edge_id']} id does not match endpoints")
        if e["edge_id"] in seen_edges:
            errors.append(f"duplicate edge_id {e['edge_id']}")
        seen_edges.add(e["edge_id"])
        for endpoint in (e["source"], e["target"]):
            if endpoint not in ids:
                errors.append(f"edge {e['edge_id']} references unknown subject {endpoint}")

    subject_by_id = {s["corpus_id"]: s for s in subjects}
    edge_lookup = {
        (e["source"], e["target"]): float(e["similarity"])
        for e in doc.get("edges", [])
    }
    for subject in subjects:
        owner = subject["corpus_id"]
        seen_kin: set[str] = set()
        for kin in subject.get("top_kin", []):
            target = kin["corpus_id"]
            if target in seen_kin:
                errors.append(f"{owner}: duplicate top_kin {target}")
            seen_kin.add(target)
            target_subject = subject_by_id.get(target)
            if target_subject is None:
                errors.append(f"{owner}: top_kin references unknown subject {target}")
                continue
            if kin["subject_id"] != target_subject["subject_id"]:
                errors.append(f"{owner}: top_kin subject_id mismatch for {target}")
            if kin["cohort"] != target_subject["cohort"]:
                errors.append(f"{owner}: top_kin cohort mismatch for {target}")
            pair = tuple(sorted((owner, target)))
            edge_similarity = edge_lookup.get(pair)
            if edge_similarity is None:
                errors.append(f"{owner}: top_kin {target} has no edge")
            elif abs(edge_similarity - float(kin["similarity"])) > 1e-6:
                errors.append(f"{owner}: top_kin similarity mismatch for {target}")
    return errors
