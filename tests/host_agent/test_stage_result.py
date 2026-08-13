"""submit-stage kernel validation tests: contract rejection, lease match,
SHA-256 re-hash verification, artifact schema validation, tool-run ledger
check, gate -> awaiting_human, ungated -> completed, and revision_required
on failures. The kernel never trusts the host's claims.
"""

import json

import pytest

from lib.host_agent.state_machine import claim_stage
from lib.host_agent.stage_result import (
    StageValidationError,
    submit_stage,
    verify_outputs_written,
)
from lib.host_agent.task_envelope import build_stage_envelope
from tests.host_agent.conftest import write_artifact, minimal_brief, minimal_generation_workflow

# From tools/base_tool.py: sha256 helper in stage_result.
from lib.host_agent.stage_result import sha256_of


def _stage_result(run_id, outputs_written, **overrides):
    result = {
        "protocol_version": "1.0",
        "stage_run_id": run_id,
        "decision": "submit",
        "outputs_written": outputs_written,
        "media_created": [],
        "tool_run_ids": [],
        "findings": [],
        "requested_transition": "validating",
    }
    result.update(overrides)
    return result


def _write_and_hash(project_dir, name, data):
    path = write_artifact(project_dir, name, data)
    return {"artifact": name, "path": str(path), "sha256": sha256_of(path)}


def _complete_idea(project):
    """Run idea through prepare -> submit -> approve; returns stage_run_id."""
    d = project["dir"]
    envelope = build_stage_envelope(
        d, project["manifest"], "idea", pipeline="script-to-video", project_id=project["id"]
    )
    return envelope["stage_run_id"]


# ---------------------------------------------------------------------------
# Contract rejection (never trust the host)
# ---------------------------------------------------------------------------


def test_submit_rejects_bad_protocol_version(project):
    d = project["dir"]
    run_id = _complete_idea(project)
    bad = _stage_result(run_id, [], protocol_version="2.0")
    with pytest.raises(Exception):  # jsonschema ValidationError
        submit_stage(
            d, bad, project_id=project["id"], pipeline="script-to-video",
            manifest=project["manifest"], stage_order=project["stage_order"],
        )


def test_submit_rejects_direct_completed_request(project):
    """The host cannot request completed — the contract only allows
    requested_transition in {validating, blocked}."""
    d = project["dir"]
    run_id = _complete_idea(project)
    bad = _stage_result(run_id, [], requested_transition="completed")
    with pytest.raises(Exception):
        submit_stage(
            d, bad, project_id=project["id"], pipeline="script-to-video",
            manifest=project["manifest"], stage_order=project["stage_order"],
        )


def test_submit_rejects_bogus_run_id(project):
    d = project["dir"]
    result = _stage_result("run-does-not-exist", [])
    with pytest.raises(StageValidationError, match="No active run"):
        submit_stage(
            d, result, project_id=project["id"], pipeline="script-to-video",
            manifest=project["manifest"], stage_order=project["stage_order"],
        )


def test_submit_requires_lease(project):
    """Submitting without claiming the stage is rejected."""
    d = project["dir"]
    result = _stage_result("run-orphan", [])
    with pytest.raises(StageValidationError):
        submit_stage(
            d, result, project_id=project["id"], pipeline="script-to-video",
            manifest=project["manifest"], stage_order=project["stage_order"],
        )


# ---------------------------------------------------------------------------
# Fact verification
# ---------------------------------------------------------------------------


def test_hash_mismatch_detected(project):
    d = project["dir"]
    run_id = _complete_idea(project)
    path = write_artifact(d, "brief", minimal_brief())
    forged = {
        "artifact": "brief",
        "path": str(path),
        "sha256": "0" * 64,  # wrong hash
    }
    result = _stage_result(run_id, [forged])
    report = submit_stage(
        d, result, project_id=project["id"], pipeline="script-to-video",
        manifest=project["manifest"], stage_order=project["stage_order"],
    )
    assert report["outcome"] == "revision_required"
    bad = [o for o in report["validations"]["outputs"] if not o["ok"]]
    assert any("sha256 mismatch" in (o.get("reason") or "") for o in bad)


def test_missing_file_detected(project):
    d = project["dir"]
    run_id = _complete_idea(project)
    result = _stage_result(
        run_id,
        [{"artifact": "brief", "path": str(d / "artifacts" / "nope.json"), "sha256": "0" * 64}],
    )
    report = submit_stage(
        d, result, project_id=project["id"], pipeline="script-to-video",
        manifest=project["manifest"], stage_order=project["stage_order"],
    )
    assert report["outcome"] == "revision_required"
    assert any("does not exist" in (o.get("reason") or "") for o in report["validations"]["outputs"])


def test_artifact_schema_violation_detected(project):
    d = project["dir"]
    run_id = _complete_idea(project)
    # brief missing required field 'title' -> schema violation.
    bad_brief = {"version": "1.0", "hook": "no title"}
    out = _write_and_hash(d, "brief", bad_brief)
    result = _stage_result(run_id, [out])
    report = submit_stage(
        d, result, project_id=project["id"], pipeline="script-to-video",
        manifest=project["manifest"], stage_order=project["stage_order"],
    )
    assert report["outcome"] == "revision_required"
    bad = [a for a in report["validations"]["artifacts"] if not a["ok"]]
    assert any(a["artifact"] == "brief" for a in bad)


def test_tool_run_ledger_verified(project):
    d = project["dir"]
    run_id = _complete_idea(project)
    # Fake a tool_run ledger entry.
    ledger = d / "tool_runs"
    ledger.mkdir(exist_ok=True)
    (ledger / "tr-real.json").write_text(json.dumps({"tool_run_id": "tr-real"}))

    # Submit with a missing ledger id -> revision_required and the missing id listed.
    bad = _stage_result(run_id, [], tool_run_ids=["tr-missing"])
    bad_report = submit_stage(
        d, bad, project_id=project["id"], pipeline="script-to-video",
        manifest=project["manifest"], stage_order=project["stage_order"],
    )
    assert "tr-missing" in bad_report["validations"]["tool_runs"]["missing"]
    assert bad_report["outcome"] == "revision_required"

    # A known id passes ledger verification (idea still fails on missing
    # brief/generation_workflow artifacts, but ledger must be clean).
    # Resubmit via the legal resume path: revision_required -> validating.
    from lib.host_agent.state_machine import enter_validating
    enter_validating(d, "idea", run_id)
    good = _stage_result(run_id, [], tool_run_ids=["tr-real"])
    good_report = submit_stage(
        d, good, project_id=project["id"], pipeline="script-to-video",
        manifest=project["manifest"], stage_order=project["stage_order"],
    )
    assert good_report["validations"]["tool_runs"]["missing"] == []


def test_verify_outputs_written_rehashes(project):
    d = project["dir"]
    path = write_artifact(d, "brief", minimal_brief())
    out = {"artifact": "brief", "path": str(path), "sha256": sha256_of(path)}
    reports = verify_outputs_written({"outputs_written": [out]}, d)
    assert reports[0]["ok"] is True
    assert reports[0]["actual_sha256"] == out["sha256"]


# ---------------------------------------------------------------------------
# Outcome decision
# ---------------------------------------------------------------------------


def test_ungated_stage_submit_completes_directly(project):
    """edit is human_approval_default: false -> completed without approval."""
    d = project["dir"]
    # Drive idea -> completed first (gated, then approved).
    idea_envelope = build_stage_envelope(
        d, project["manifest"], "idea", pipeline="script-to-video", project_id=project["id"]
    )
    idea_run = idea_envelope["stage_run_id"]
    idea_out = [
        _write_and_hash(d, "brief", minimal_brief()),
        _write_and_hash(d, "generation_workflow", minimal_generation_workflow(project["id"])),
    ]
    idea_report = submit_stage(
        d, _stage_result(idea_run, idea_out), project_id=project["id"],
        pipeline="script-to-video", manifest=project["manifest"],
        stage_order=project["stage_order"],
    )
    assert idea_report["outcome"] == "awaiting_human"  # idea gates

    from lib.host_agent.state_machine import approve_stage
    approve_stage(d, "idea")

    # Now build enough of the chain for edit. Edit requires scene_plan,
    # shot_contracts, asset_manifest, gate_review, generation_workflow.
    # We submit the intermediate stages via their gated/ungated flows,
    # but only with real schema-valid artifacts that produce them.

    # proposal gates; produces proposal_packet, decision_log, generation_workflow.
    prop_env = build_stage_envelope(
        d, project["manifest"], "proposal", pipeline="script-to-video", project_id=project["id"]
    )
    # Minimal schema-valid proposal_packet + decision_log:
    from tests.host_agent.conftest import minimal_proposal_packet, minimal_decision_log
    prop_out = [
        _write_and_hash(d, "proposal_packet", minimal_proposal_packet()),
        _write_and_hash(d, "decision_log", minimal_decision_log()),
        _write_and_hash(d, "generation_workflow", minimal_generation_workflow(project["id"])),
    ]
    prop_report = submit_stage(
        d, _stage_result(prop_env["stage_run_id"], prop_out), project_id=project["id"],
        pipeline="script-to-video", manifest=project["manifest"],
        stage_order=project["stage_order"],
    )
    assert prop_report["outcome"] == "awaiting_human"
    approve_stage(d, "proposal")

    # script gates; produces script + generation_workflow.
    script_env = build_stage_envelope(
        d, project["manifest"], "script", pipeline="script-to-video", project_id=project["id"]
    )
    from tests.host_agent.conftest import minimal_script
    script_out = [
        _write_and_hash(d, "script", minimal_script()),
        _write_and_hash(d, "generation_workflow", minimal_generation_workflow(project["id"])),
    ]
    script_report = submit_stage(
        d, _stage_result(script_env["stage_run_id"], script_out), project_id=project["id"],
        pipeline="script-to-video", manifest=project["manifest"],
        stage_order=project["stage_order"],
    )
    assert script_report["outcome"] == "awaiting_human"
    approve_stage(d, "script")

    # scene_plan gates; produces scene_plan + shot_contracts + generation_workflow.
    sp_env = build_stage_envelope(
        d, project["manifest"], "scene_plan", pipeline="script-to-video", project_id=project["id"]
    )
    from tests.host_agent.conftest import minimal_scene_plan, minimal_shot_contracts
    sp_out = [
        _write_and_hash(d, "scene_plan", minimal_scene_plan()),
        _write_and_hash(d, "shot_contracts", minimal_shot_contracts()),
        _write_and_hash(d, "generation_workflow", minimal_generation_workflow(project["id"])),
    ]
    sp_report = submit_stage(
        d, _stage_result(sp_env["stage_run_id"], sp_out), project_id=project["id"],
        pipeline="script-to-video", manifest=project["manifest"],
        stage_order=project["stage_order"],
    )
    assert sp_report["outcome"] == "awaiting_human"
    approve_stage(d, "scene_plan")

    # assets gates; produces asset_manifest + gate_review + generation_workflow.
    assets_env = build_stage_envelope(
        d, project["manifest"], "assets", pipeline="script-to-video", project_id=project["id"]
    )
    from tests.host_agent.conftest import minimal_asset_manifest, minimal_gate_review
    assets_out = [
        _write_and_hash(d, "asset_manifest", minimal_asset_manifest()),
        _write_and_hash(d, "gate_review", minimal_gate_review()),
        _write_and_hash(d, "generation_workflow", minimal_generation_workflow(project["id"])),
    ]
    assets_report = submit_stage(
        d, _stage_result(assets_env["stage_run_id"], assets_out), project_id=project["id"],
        pipeline="script-to-video", manifest=project["manifest"],
        stage_order=project["stage_order"],
    )
    assert assets_report["outcome"] == "awaiting_human"
    approve_stage(d, "assets")

    # edit: ungated -> completed directly.
    edit_env = build_stage_envelope(
        d, project["manifest"], "edit", pipeline="script-to-video", project_id=project["id"]
    )
    from tests.host_agent.conftest import minimal_edit_decisions, minimal_gate_review
    edit_out = [
        _write_and_hash(d, "edit_decisions", minimal_edit_decisions()),
        _write_and_hash(d, "gate_review", minimal_gate_review()),
        _write_and_hash(d, "prompt_patch", {"version": "1.0", "project_id": project["id"], "patches": []}),
        _write_and_hash(d, "generation_workflow", minimal_generation_workflow(project["id"])),
    ]
    edit_report = submit_stage(
        d, _stage_result(edit_env["stage_run_id"], edit_out), project_id=project["id"],
        pipeline="script-to-video", manifest=project["manifest"],
        stage_order=project["stage_order"],
    )
    assert edit_report["outcome"] == "completed"
    assert edit_report["next_action"] == "proceed to next stage"

    # Revision checkpoint recorded for edit.
    cp = d / "checkpoints" / "edit" / "revision-0001.json"
    assert cp.exists()
    record = json.loads(cp.read_text())
    assert record["status"] == "completed"
    assert record["stage"] == "edit"
