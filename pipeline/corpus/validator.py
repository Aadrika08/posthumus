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
