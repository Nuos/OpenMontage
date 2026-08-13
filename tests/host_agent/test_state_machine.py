"""State machine contract tests: legal/illegal transitions, revision
append-only semantics, claim -> submit -> approve lifecycle, next-stage
blocking, and the guard against direct state editing.
"""

import json

import pytest

from lib.host_agent.state_machine import (
    IllegalTransition,
    all_legal_transitions,
    approve_stage,
    assert_legal_transition,
    cancel_run,
    claim_stage,
    enter_validating,
    get_next_stage,
    read_stage_state,
    record_revision,
    revision_path,
    stage_is_ready_for_claim,
    write_stage_state,
)


# ---------------------------------------------------------------------------
# Transition table
# ---------------------------------------------------------------------------


def test_legal_transition_table_matches_protocol():
    legal = set(all_legal_transitions())
    assert ("pending", "ready") in legal
    assert ("ready", "in_progress") in legal
    assert ("in_progress", "validating") in legal
    assert ("validating", "completed") in legal
    assert ("validating", "awaiting_human") in legal
    assert ("validating", "revision_required") in legal
    assert ("validating", "blocked") in legal
    assert ("revision_required", "validating") in legal
    assert ("blocked", "ready") in legal
    assert ("awaiting_human", "completed") in legal
    assert ("awaiting_human", "revision_required") in legal


def test_illegal_transitions_rejected():
    # The host can never jump straight to completed from in_progress.
    assert_legal_transition("in_progress", "validating")
    with pytest.raises(IllegalTransition):
        assert_legal_transition("in_progress", "completed")
    # No transition out of completed.
    with pytest.raises(IllegalTransition):
        assert_legal_transition("completed", "ready")
    # No skipping: ready cannot go straight to validating.
    with pytest.raises(IllegalTransition):
        assert_legal_transition("ready", "validating")
    # No direct state edit from pending to completed.
    with pytest.raises(IllegalTransition):
        assert_legal_transition("pending", "completed")


def test_unknown_states_rejected():
    with pytest.raises(IllegalTransition):
        assert_legal_transition("nonsense", "ready")
    with pytest.raises(IllegalTransition):
        assert_legal_transition("ready", "nonsense")


# ---------------------------------------------------------------------------
# Claim lifecycle
# ---------------------------------------------------------------------------


def test_first_stage_claimable_from_pending(project):
    d = project["dir"]
    order = project["stage_order"]
    assert get_next_stage(d, order) == order[0]
    assert stage_is_ready_for_claim(d, order[0], order)

    claimed = claim_stage(d, order[0], order)
    assert claimed["status"] == "in_progress"
    assert claimed["stage_run_id"].startswith("run-")
    assert claimed["revision"] == 1

    state = read_stage_state(d, order[0])
    assert state["status"] == "in_progress"


def test_later_stage_not_claimable_until_previous_completed(project):
    d = project["dir"]
    order = project["stage_order"]
    second = order[1]
    assert not stage_is_ready_for_claim(d, second, order)
    with pytest.raises(IllegalTransition):
        claim_stage(d, second, order)


def test_double_claim_rejected(project):
    d = project["dir"]
    order = project["stage_order"]
    claim_stage(d, order[0], order)
    with pytest.raises(IllegalTransition):
        claim_stage(d, order[0], order)


def test_claim_requires_matching_run_for_submit(project):
    d = project["dir"]
    order = project["stage_order"]
    claimed = claim_stage(d, order[0], order)
    with pytest.raises(IllegalTransition):
        enter_validating(d, order[0], "run-bogus")


# ---------------------------------------------------------------------------
# Revision append-only semantics
# ---------------------------------------------------------------------------


def test_revisions_append_never_overwrite(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claimed = claim_stage(d, stage, order)
    run_id = claimed["stage_run_id"]
    enter_validating(d, stage, run_id)

    p1 = record_revision(d, stage, run_id, "revision_required", project_id=project["id"])
    # revision_required -> validating is the only legal resume; the new
    # revision then records a fresh outcome. Old revisions are never touched.
    enter_validating(d, stage, run_id)
    p2 = record_revision(d, stage, run_id, "completed", project_id=project["id"])

    assert p1.name == "revision-0001.json"
    assert p2.name == "revision-0002.json"
    assert p1.exists() and p2.exists()

    r1 = json.loads(p1.read_text())
    r2 = json.loads(p2.read_text())
    assert r1["status"] == "revision_required"
    assert r2["status"] == "completed"
    assert r1["revision"] == 1
    assert r2["revision"] == 2


def test_revision_requires_matching_run(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claim_stage(d, stage, order)
    with pytest.raises(IllegalTransition):
        record_revision(d, stage, "run-bogus", "completed")


def test_revision_status_must_be_kernel_outcome(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claimed = claim_stage(d, stage, order)
    with pytest.raises(IllegalTransition):
        record_revision(d, stage, claimed["stage_run_id"], "in_progress")


# ---------------------------------------------------------------------------
# Approval
# ---------------------------------------------------------------------------


def test_approve_only_from_awaiting_human(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claimed = claim_stage(d, stage, order)
    enter_validating(d, stage, claimed["stage_run_id"])
    record_revision(d, stage, claimed["stage_run_id"], "awaiting_human", project_id=project["id"])

    assert read_stage_state(d, stage)["status"] == "awaiting_human"
    approved = approve_stage(d, stage, approver="tester", comment="looks good")
    assert approved["status"] == "completed"

    # The approval is attached to the latest revision checkpoint.
    latest = d / "checkpoints" / stage / "revision-0001.json"
    record = json.loads(latest.read_text())
    assert record["approval"]["approver"] == "tester"


def test_approve_rejected_when_not_awaiting(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claim_stage(d, stage, order)
    with pytest.raises(IllegalTransition):
        approve_stage(d, stage)


def test_approve_then_next_stage_advances(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claimed = claim_stage(d, stage, order)
    enter_validating(d, stage, claimed["stage_run_id"])
    record_revision(d, stage, claimed["stage_run_id"], "awaiting_human", project_id=project["id"])
    approve_stage(d, stage)
    assert get_next_stage(d, order) == order[1]


# ---------------------------------------------------------------------------
# Blocked / cancelled / revision flows
# ---------------------------------------------------------------------------


def test_blocked_returns_to_ready_after_human_clear(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claimed = claim_stage(d, stage, order)
    enter_validating(d, stage, claimed["stage_run_id"])
    record_revision(d, stage, claimed["stage_run_id"], "blocked", project_id=project["id"])
    assert read_stage_state(d, stage)["status"] == "blocked"
    assert get_next_stage(d, order) == stage  # blocked still holds the rail

    # Kernel clears the blocker: blocked -> ready -> claimable again.
    write_stage_state(d, stage, "ready", note="human cleared blocker")
    assert stage_is_ready_for_claim(d, stage, order)


def test_cancelled_run_returns_to_ready(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claimed = claim_stage(d, stage, order)
    cancel_run(d, stage, claimed["stage_run_id"])
    assert read_stage_state(d, stage)["status"] == "cancelled"
    # cancelled -> ready is legal; then the stage can be re-claimed.
    write_stage_state(d, stage, "ready", note="re-claimable")
    assert stage_is_ready_for_claim(d, stage, order)


def test_revision_required_still_blocks_next_stage(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claimed = claim_stage(d, stage, order)
    enter_validating(d, stage, claimed["stage_run_id"])
    record_revision(d, stage, claimed["stage_run_id"], "revision_required", project_id=project["id"])
    assert get_next_stage(d, order) == stage


def test_revision_required_resubmit_records_new_revision(project):
    d = project["dir"]
    order = project["stage_order"]
    stage = order[0]
    claimed = claim_stage(d, stage, order)
    run_id = claimed["stage_run_id"]

    enter_validating(d, stage, run_id)
    record_revision(d, stage, run_id, "revision_required", project_id=project["id"])

    # revision_required -> validating is the only legal resume.
    enter_validating(d, stage, run_id)
    p2 = record_revision(d, stage, run_id, "completed", project_id=project["id"])
    assert p2.name == "revision-0002.json"


def test_revision_path_format(project):
    d = project["dir"]
    assert revision_path(d, "idea", 3).name == "revision-0003.json"
