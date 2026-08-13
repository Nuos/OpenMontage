"""Protocol contract tests: schemas under schemas/protocols/ load, validate
against the doc-package contract (protocol_version 1.0, required keys), and
reject malformed documents.
"""

import json
from pathlib import Path

import jsonschema
import pytest

PROTOCOL_DIR = Path(__file__).resolve().parent.parent.parent / "schemas" / "protocols"


def _load(name):
    with open(PROTOCOL_DIR / name) as f:
        return json.load(f)


@pytest.mark.parametrize(
    "schema_file",
    ["host_stage_task.schema.json", "host_stage_result.schema.json", "host_stage_checkpoint.schema.json"],
)
def test_protocol_schemas_are_valid_json_schema(schema_file):
    schema = _load(schema_file)
    jsonschema.Draft202012Validator.check_schema(schema)


def test_task_schema_requires_protocol_version_10():
    schema = _load("host_stage_task.schema.json")
    assert schema["properties"]["protocol_version"]["const"] == "1.0"
    for key in ("stage_run_id", "skills", "inputs", "todos", "tools_allowed", "outputs_expected", "gate"):
        assert key in schema["required"]


def test_result_schema_requires_protocol_version_10_and_decision():
    schema = _load("host_stage_result.schema.json")
    assert schema["properties"]["protocol_version"]["const"] == "1.0"
    assert "decision" in schema["required"]
    assert set(schema["properties"]["decision"]["enum"]) == {"submit", "blocked", "cancelled"}
    assert schema["properties"]["requested_transition"]["enum"] == ["validating", "blocked"]


def test_checkpoint_schema_revision_minimum_1():
    schema = _load("host_stage_checkpoint.schema.json")
    assert schema["properties"]["revision"]["minimum"] == 1
    assert set(schema["properties"]["status"]["enum"]) == {
        "revision_required",
        "blocked",
        "awaiting_human",
        "completed",
    }
    for key in ("stage_run_id", "inputs", "outputs", "validation", "created_at"):
        assert key in schema["required"]


def test_result_schema_rejects_bad_sha256():
    schema = _load("host_stage_result.schema.json")
    bad = {
        "protocol_version": "1.0",
        "stage_run_id": "run-1",
        "decision": "submit",
        "outputs_written": [{"artifact": "brief", "path": "p.json", "sha256": "not-a-hash"}],
        "media_created": [],
        "tool_run_ids": [],
        "findings": [],
        "requested_transition": "validating",
    }
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=bad, schema=schema)
