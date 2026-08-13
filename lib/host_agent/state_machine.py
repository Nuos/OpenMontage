"""Deterministic pipeline state machine for the Host-Agent protocol.

This module is the Kernel's state authority. It decides which transitions
are legal, what the next stage is, and how revisions are recorded — the
host agent may decide HOW to complete a stage, but never whether a
transition is legal.

The protocol state machine lives side-by-side with the legacy checkpoint
system (lib/checkpoint.py writes ``checkpoint_<stage>.json`` snapshots).
The host protocol writes **append-only revision checkpoints** under
``projects/<project_id>/checkpoints/<stage>/revision-NNNN.json`` and a
small per-stage ``state.json`` holding the current status + lease. Nothing
here mutates the legacy checkpoint files, so existing pipelines, the
Backlot board, and old tests keep working unchanged.

State graph (from the Host-Agent-first protocol design):

    pending ──(kernel: prev stage completed + inputs present)──▶ ready
    ready ──(host claims task: stage_run_id + lease)──▶ in_progress
    in_progress ──(submit-stage)──▶ validating
    validating ──▶ completed | awaiting_human | revision_required | blocked
    revision_required ──(host resubmits, new revision)──▶ validating
    blocked ──(human clears blocker)──▶ ready
    awaiting_human ──(approve-stage)──▶ completed
    awaiting_human ──(human requests changes)──▶ revision_required
    completed ──(terminal)

    cancelled: a run abandoned by the host (decision=cancelled). The run
    is closed without a revision checkpoint and the stage returns to ready
    for a fresh claim.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# ---------------------------------------------------------------------------
# State graph
# ---------------------------------------------------------------------------

#: All protocol states.
STATES = frozenset(
    [
        "pending",
        "ready",
        "in_progress",
        "validating",
        "revision_required",
        "blocked",
        "awaiting_human",
        "completed",
        "cancelled",
    ]
)

#: Legal transitions. Values are the states reachable from the key.
TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"ready"}),
    "ready": frozenset({"in_progress"}),
    "in_progress": frozenset({"validating", "cancelled"}),
    "validating": frozenset({"completed", "awaiting_human", "revision_required", "blocked"}),
    "revision_required": frozenset({"validating"}),
    "blocked": frozenset({"ready"}),
    "awaiting_human": frozenset({"completed", "revision_required"}),
    "completed": frozenset(),
    "cancelled": frozenset({"ready"}),
}

#: States where the host may no longer do stage work without a fresh claim.
TERMINAL_OR_PAUSED = frozenset({"completed", "blocked", "awaiting_human", "cancelled"})


class IllegalTransition(ValueError):
    """Raised when a host (or caller) requests a transition the kernel forbids."""


def assert_legal_transition(current: str, requested: str, stage: str = "") -> None:
    """Raise IllegalTransition unless ``current -> requested`` is legal."""
    if current not in STATES:
        raise IllegalTransition(f"Unknown current state {current!r}")
    if requested not in STATES:
        raise IllegalTransition(f"Unknown requested state {requested!r}")
    if requested not in TRANSITIONS[current]:
        raise IllegalTransition(
            f"Illegal stage transition {current!r} -> {requested!r}"
            + (f" for stage {stage!r}" if stage else "")
        )


def all_legal_transitions() -> list[tuple[str, str]]:
    """Return every legal (from, to) pair — used by the contract tests."""
    return [(frm, to) for frm, tos in TRANSITIONS.items() for to in sorted(tos)]


# ---------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------

REVISION_FILENAME_RE = "revision-"


def checkpoints_dir(project_dir: Path) -> Path:
    """Directory holding per-stage protocol state: checkpoints/<stage>/."""
    return project_dir / "checkpoints"


def stage_dir(project_dir: Path, stage: str) -> Path:
    """Per-stage directory: checkpoints/<stage>/."""
    return checkpoints_dir(project_dir) / stage


def state_file(project_dir: Path, stage: str) -> Path:
    """Current-state + lease file for a stage."""
    return stage_dir(project_dir, stage) / "state.json"


def revision_path(project_dir: Path, stage: str, revision: int) -> Path:
    """Append-only revision checkpoint path: checkpoints/<stage>/revision-NNNN.json."""
    return stage_dir(project_dir, stage) / f"revision-{revision:04d}.json"


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_stage_run_id() -> str:
    """Create a unique stage run id for a task claim."""
    return f"run-{uuid.uuid4().hex[:12]}"


# ---------------------------------------------------------------------------
# Stage state read/write
# ---------------------------------------------------------------------------


def read_stage_state(project_dir: Path, stage: str) -> dict[str, Any]:
    """Return the current protocol state for a stage (empty = pending)."""
    path = state_file(project_dir, stage)
    if not path.exists():
        return {"stage": stage, "status": "pending", "stage_run_id": None, "revision": 0}
    try:
        with open(path) as f:
            state = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {"stage": stage, "status": "pending", "stage_run_id": None, "revision": 0}
    state.setdefault("stage", stage)
    state.setdefault("status", "pending")
    state.setdefault("stage_run_id", None)
    state.setdefault("revision", 0)
    return state


def write_stage_state(
    project_dir: Path,
    stage: str,
    status: str,
    stage_run_id: Optional[str] = None,
    revision: Optional[int] = None,
    *,
    lease_owner: Optional[str] = None,
    note: Optional[str] = None,
) -> dict[str, Any]:
    """Persist a stage's protocol state. Replaces only this stage's state.json."""
    assert_legal_transition(read_stage_state(project_dir, stage)["status"], status, stage)
    state = read_stage_state(project_dir, stage)
    state["status"] = status
    if stage_run_id is not None:
        state["stage_run_id"] = stage_run_id
    if revision is not None:
        state["revision"] = revision
    state["updated_at"] = _utcnow()
    if lease_owner is not None:
        state["lease_owner"] = lease_owner
    if note is not None:
        state["note"] = note
    path = state_file(project_dir, stage)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(state, f, indent=2)
    return state


def next_revision(project_dir: Path, stage: str) -> int:
    """Next revision number for a stage (max existing revision + 1)."""
    highest = 0
    d = stage_dir(project_dir, stage)
    if d.exists():
        for p in d.glob("revision-*.json"):
            try:
                highest = max(highest, int(p.stem.split("-")[1]))
            except (ValueError, IndexError):
                continue
    return highest + 1


# ---------------------------------------------------------------------------
# Kernel actions
# ---------------------------------------------------------------------------


def get_next_stage(project_dir: Path, stage_order: list[str]) -> Optional[str]:
    """Return the first stage in ``stage_order`` that is not completed.

    A stage counts as completed only when its latest revision checkpoint has
    status ``completed`` (human gate satisfied where required). Stages whose
    state is pending/ready/in_progress/revision_required/blocked/awaiting_human
    are all still the "current" stage — the first non-completed stage wins,
    so a stage stuck awaiting approval blocks the pipeline exactly as intended.
    """
    for stage in stage_order:
        state = read_stage_state(project_dir, stage)
        if state.get("status") != "completed":
            return stage
    return None


def stage_is_ready_for_claim(project_dir: Path, stage: str, stage_order: list[str]) -> bool:
    """Whether the host may claim ``stage`` (its state is ready, or pending if first).

    The kernel marks a stage ``ready`` after the previous stage completed and
    the required input artifacts exist. For simplicity the protocol treats a
    pending stage as claimable iff it is the current next stage; the lease
    machinery then guards against concurrent claims.
    """
    idx = stage_order.index(stage) if stage in stage_order else -1
    if idx < 0:
        return False
    state = read_stage_state(project_dir, stage)
    if state.get("status") == "ready":
        return True
    if state.get("status") == "pending":
        # First stage is claimable from pending. Later stages require the
        # previous stage to be completed.
        if idx == 0:
            return True
        prev = read_stage_state(project_dir, stage_order[idx - 1])
        return prev.get("status") == "completed"
    return False


def claim_stage(
    project_dir: Path,
    stage: str,
    stage_order: list[str],
    *,
    lease_owner: str = "host-agent",
) -> dict[str, Any]:
    """Claim a stage for work: create a stage_run_id + lease, status in_progress.

    Raises IllegalTransition when the stage is not claimable (wrong status,
    previous stage not completed, or already leased).
    """
    if not stage_is_ready_for_claim(project_dir, stage, stage_order):
        state = read_stage_state(project_dir, stage)
        raise IllegalTransition(
            f"Stage {stage!r} cannot be claimed: status={state.get('status')!r}. "
            "The kernel must mark it ready (previous stage completed + inputs present)."
        )
    # Refuse to claim an already-in-progress stage — a live lease exists.
    state = read_stage_state(project_dir, stage)
    if state.get("status") == "in_progress":
        raise IllegalTransition(
            f"Stage {stage!r} already in_progress under run "
            f"{state.get('stage_run_id')!r}; submit or cancel that run first."
        )
    # The kernel marks a pending stage ready when it becomes the current next
    # stage; the claim then moves ready -> in_progress. This keeps every
    # write on a legal transition edge (pending -> ready -> in_progress).
    if state.get("status") == "pending":
        write_stage_state(project_dir, stage, "ready", note="kernel: current next stage")
    run_id = new_stage_run_id()
    return write_stage_state(
        project_dir,
        stage,
        "in_progress",
        stage_run_id=run_id,
        revision=next_revision(project_dir, stage),
        lease_owner=lease_owner,
        note="claimed by host agent",
    )


def enter_validating(project_dir: Path, stage: str, stage_run_id: str) -> dict[str, Any]:
    """Move in_progress -> validating after submit-stage is received.

    Idempotent for an already-validating run: a resubmission (revision
    cycle) that is still being validated re-enters validating without
    requiring a state round-trip.
    """
    state = read_stage_state(project_dir, stage)
    if state.get("stage_run_id") != stage_run_id:
        raise IllegalTransition(
            f"stage_run_id {stage_run_id!r} does not match the active run "
            f"{state.get('stage_run_id')!r} for stage {stage!r}"
        )
    if state.get("status") == "validating":
        return state
    return write_stage_state(project_dir, stage, "validating", note="submit-stage received")


def cancel_run(project_dir: Path, stage: str, stage_run_id: str) -> dict[str, Any]:
    """Close an in_progress run without a revision checkpoint (decision=cancelled)."""
    state = read_stage_state(project_dir, stage)
    if state.get("stage_run_id") != stage_run_id:
        raise IllegalTransition(
            f"stage_run_id {stage_run_id!r} does not match the active run "
            f"{state.get('stage_run_id')!r} for stage {stage!r}"
        )
    return write_stage_state(
        project_dir, stage, "cancelled", note="run cancelled by host", lease_owner=None
    )


def record_revision(
    project_dir: Path,
    stage: str,
    stage_run_id: str,
    status: str,
    *,
    inputs: Optional[list[dict[str, Any]]] = None,
    outputs: Optional[list[dict[str, Any]]] = None,
    tool_run_ids: Optional[list[str]] = None,
    validation: Optional[dict[str, Any]] = None,
    approval: Optional[dict[str, Any]] = None,
    cost: Optional[dict[str, Any]] = None,
    next_action: Optional[str] = None,
    project_id: str = "",
    pipeline: str = "",
) -> Path:
    """Write an append-only revision checkpoint for a validating result.

    ``status`` must be one of the four revision states:
    revision_required / blocked / awaiting_human / completed.
    The host may never write a revision directly — this is the kernel's
    record of its own validation outcome.
    """
    if status not in {"revision_required", "blocked", "awaiting_human", "completed"}:
        raise IllegalTransition(
            f"Revision status {status!r} is not a kernel-recordable outcome"
        )
    state = read_stage_state(project_dir, stage)
    if state.get("stage_run_id") != stage_run_id:
        raise IllegalTransition(
            f"stage_run_id {stage_run_id!r} does not match the active run "
            f"{state.get('stage_run_id')!r} for stage {stage!r}"
        )
    revision = next_revision(project_dir, stage)
    checkpoint: dict[str, Any] = {
        "protocol_version": "1.0",
        "project_id": project_id or state.get("project_id", ""),
        "pipeline": pipeline or state.get("pipeline", ""),
        "stage": stage,
        "revision": revision,
        "stage_run_id": stage_run_id,
        "status": status,
        "inputs": inputs or [],
        "outputs": outputs or [],
        "tool_run_ids": tool_run_ids or [],
        "validation": validation or {},
        "approval": approval,
        "cost": cost or {},
        "next_action": next_action,
        "created_at": _utcnow(),
    }
    path = revision_path(project_dir, stage, revision)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(checkpoint, f, indent=2)
    # Advance stage state to the recorded outcome (validating -> outcome).
    if status in {"completed", "awaiting_human"} or status == "revision_required" or status == "blocked":
        write_stage_state(
            project_dir, stage, status, revision=revision, note=f"revision {revision} recorded"
        )
    return path


def approve_stage(
    project_dir: Path,
    stage: str,
    *,
    approver: str = "human",
    comment: Optional[str] = None,
) -> dict[str, Any]:
    """Record explicit human approval: awaiting_human -> completed.

    This is the ONLY legal path from awaiting_human to completed. The
    approval is attached to the latest revision checkpoint for audit.
    """
    state = read_stage_state(project_dir, stage)
    if state.get("status") != "awaiting_human":
        raise IllegalTransition(
            f"approve-stage only applies to awaiting_human; stage {stage!r} "
            f"is {state.get('status')!r}"
        )
    latest = latest_revision_path(project_dir, stage)
    approval = {
        "approver": approver,
        "comment": comment,
        "approved_at": _utcnow(),
    }
    if latest is not None:
        try:
            with open(latest) as f:
                record = json.load(f)
            record["approval"] = approval
            with open(latest, "w") as f:
                json.dump(record, f, indent=2)
        except (json.JSONDecodeError, OSError):
            pass  # approval is still recorded in state.json
    return write_stage_state(
        project_dir,
        stage,
        "completed",
        note=f"approved by {approver}",
    )


def latest_revision_path(project_dir: Path, stage: str) -> Optional[Path]:
    """Path of the stage's highest-numbered revision checkpoint, or None."""
    d = stage_dir(project_dir, stage)
    if not d.exists():
        return None
    revs = []
    for p in d.glob("revision-*.json"):
        try:
            revs.append((int(p.stem.split("-")[1]), p))
        except (ValueError, IndexError):
            continue
    if not revs:
        return None
    return max(revs, key=lambda t: t[0])[1]


def project_status(project_dir: Path, stage_order: list[str]) -> dict[str, Any]:
    """Summarize current state: per-stage status, blockers, next action."""
    stages: list[dict[str, Any]] = []
    next_stage = get_next_stage(project_dir, stage_order)
    for stage in stage_order:
        state = read_stage_state(project_dir, stage)
        stages.append(
            {
                "stage": stage,
                "status": state.get("status"),
                "stage_run_id": state.get("stage_run_id"),
                "revision": state.get("revision"),
                "updated_at": state.get("updated_at"),
                "note": state.get("note"),
            }
        )
    return {
        "next_stage": next_stage,
        "stages": stages,
        "blocked_stages": [
            s["stage"] for s in stages if s["status"] in {"blocked", "awaiting_human", "revision_required"}
        ],
    }
