"""Task Envelope contract tests: prepare-stage builds a schema-valid envelope
with the right skills/inputs/todos/tools/outputs/gate; missing required input
artifacts refuse preparation.
"""

import json

import pytest
import jsonschema

from lib.host_agent.task_envelope import (
    build_stage_envelope,
    load_task_schema,
    validate_task_envelope,
)
from tests.host_agent.conftest import write_artifact, minimal_brief, minimal_generation_workflow


def test_envelope_for_first_stage_schema_valid(project):
    d = project["dir"]
    manifest = project["manifest"]
    envelope = build_stage_envelope(
        d, manifest, "idea", pipeline="script-to-video", project_id=project["id"]
    )
    # Contract validation must pass.
    validate_task_envelope(envelope)

    assert envelope["protocol_version"] == "1.0"
    assert envelope["stage"] == "idea"
    assert envelope["stage_run_id"].startswith("run-")
    assert envelope["skills"]["director"] == "pipelines/script-to-video/idea-director"
    assert envelope["gate"]["human_approval_default"] is True  # idea gates
    assert "brief" in {o["artifact"] for o in envelope["outputs_expected"]}
    assert len(envelope["todos"]) >= 1
    assert isinstance(envelope["tools_allowed"], list)


def test_envelope_schema_negative_contract():
    """A broken envelope fails the protocol contract (additionalProperties: false)."""
    schema = load_task_schema()
    bad = {
        "protocol_version": "2.0",  # wrong version
        "project_id": "p",
        "pipeline": "script-to-video",
        "stage": "idea",
        "stage_run_id": "run-x",
    }
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=bad, schema=schema)

    extra = {
        "protocol_version": "1.0",
        "project_id": "p",
        "pipeline": "script-to-video",
        "stage": "idea",
        "stage_run_id": "run-x",
        "skills": {"executive_producer": "ep", "director": "dir"},
        "inputs": {},
        "todos": [{"id": "t"}],
        "tools_allowed": [],
        "outputs_expected": [{"artifact": "brief", "path": "p", "schema": "s"}],
        "gate": {"human_approval_default": True},
        "surprise_field": 1,  # additionalProperties: false
    }
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=extra, schema=schema)


def test_envelope_requires_previous_artifacts_for_second_stage(project):
    """prepare-stage for proposal refuses when brief/generation_workflow absent."""
    d = project["dir"]
    manifest = project["manifest"]
    with pytest.raises(ValueError, match="input artifact"):
        build_stage_envelope(d, manifest, "proposal", pipeline="script-to-video", project_id=project["id"])


def test_envelope_second_stage_after_inputs_present(project):
    d = project["dir"]
    manifest = project["manifest"]
    # Complete the idea stage first (claim -> validating -> awaiting -> approve).
    from lib.host_agent.state_machine import (
        approve_stage,
        claim_stage,
        enter_validating,
        record_revision,
    )

    order = project["stage_order"]
    claimed = claim_stage(d, "idea", order)
    enter_validating(d, "idea", claimed["stage_run_id"])
    record_revision(d, "idea", claimed["stage_run_id"], "awaiting_human", project_id=project["id"])
    approve_stage(d, "idea")

    # Now supply the idea artifacts on disk so proposal's inputs resolve.
    write_artifact(d, "brief", minimal_brief())
    write_artifact(d, "generation_workflow", minimal_generation_workflow(project["id"]))

    envelope = build_stage_envelope(d, manifest, "proposal", pipeline="script-to-video", project_id=project["id"])
    validate_task_envelope(envelope)
    assert envelope["stage"] == "proposal"
    # brief is a small artifact -> inlined into the envelope (not a path ref).
    assert isinstance(envelope["inputs"]["brief"], dict)
    assert "path" not in envelope["inputs"]["brief"]
    assert envelope["inputs"]["brief"]["title"] == "Test brief"
    assert "proposal_packet" in {o["artifact"] for o in envelope["outputs_expected"]}
    # proposal is also a human gate.
    assert envelope["gate"]["human_approval_default"] is True


def test_envelope_unknown_stage_rejected(project):
    d = project["dir"]
    manifest = project["manifest"]
    with pytest.raises(ValueError, match="not declared"):
        build_stage_envelope(d, manifest, "nonsense", pipeline="script-to-video", project_id=project["id"])
