"""Draft 2020-12 schema validation for v2.2 intermediate contracts."""

from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

VAULT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = VAULT / "schemas"

SCHEMA_FILES = {
    "n4_evidence_response_v2_2": "n4_evidence_response_v2_2.schema.json",
    "n5_document_report_response_v2_2": "n5_document_report_response_v2_2.schema.json",
    "document_report_v2_2": "document_report_v2_2.schema.json",
    "n5b_accumulation_patch_v2_2": "n5b_accumulation_patch_v2_2.schema.json",
    "project_context_v2_2": "project_context_v2_2.schema.json",
}


class SchemaFailure(ValueError):
    def __init__(self, schema_name: str, message: str):
        self.schema_name = schema_name
        super().__init__(f"schema_failure:{schema_name}:{message}")


def load_schema(schema_name: str, vault: Path | None = None) -> dict:
    root = (vault or VAULT) / "schemas"
    path = root / SCHEMA_FILES[schema_name]
    return json.loads(path.read_text(encoding="utf-8"))


def validate_instance(schema_name: str, payload: dict, vault: Path | None = None) -> dict:
    schema = load_schema(schema_name, vault)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(payload), key=lambda item: list(item.path))
    if errors:
        first = errors[0]
        loc = ".".join(str(part) for part in first.path) or "$"
        raise SchemaFailure(schema_name, f"{loc}: {first.message}")
    return payload
