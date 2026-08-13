"""StageResult submission and kernel validation (submit-stage).

The kernel re-validates every fact the host claims: schema conformance of
the StageResult itself, stage_run_id match against the active lease, SHA-256
re-hash of every output file, existence of all expected artifacts, presence
of every tool_run_id in the project's tool-run ledger, and media existence.
The host may request ``validating``; the kernel decides the outcome
(completed / awaiting_human / revision_required / blocked) and records an
append-only revision checkpoint. The host can never mark a stage completed
by declaration.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Optional

import jsonschema

from schemas.artifacts import ARTIFACT_NAMES, validate_artifact
from lib.host_agent.state_machine import (
    enter_validating,
    record_revision,
    read_stage_state,
)
from lib.host_agent.tool_menu import load_result_schema

OUTCOME_STATUSES = ("completed", "awaiting_human", "revision_required", "blocked")


class StageValidationError(ValueError):
    """Raised when a StageResult fails contract or fact validation."""


# ---------------------------------------------------------------------------
# Fact verification helpers
# ---------------------------------------------------------------------------


def sha256_of(path: Path) -> str:
    """SHA-256 of a file (streamed; safe for large media)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_outputs_written(
    result: dict[str, Any], project_dir: Path
) -> list[dict[str, Any]]:
    """Re-hash every claimed output and verify existence.

    Returns a list of per-output verification records:
    {artifact, path, expected_sha256, actual_sha256, ok}.
    Raises StageValidationError on structural problems (missing path/sha256).
    """
    reports: list[dict[str, Any]] = []
    for out in result.get("outputs_written", []):
        artifact = out.get("artifact")
        rel_path = out.get("path")
        expected = out.get("sha256")
        if not artifact or not rel_path or not expected:
            raise StageValidationError(
                f"outputs_written entry missing artifact/path/sha256: {out!r}"
            )
        full = Path(rel_path)
        if not full.is_absolute():
            full = project_dir / rel_path
        if not full.exists():
            reports.append(
                {
                    "artifact": artifact,
                    "path": str(full),
                    "expected_sha256": expected,
                    "actual_sha256": None,
                    "ok": False,
                    "reason": "file does not exist",
                }
            )
            continue
        actual = sha256_of(full)
        reports.append(
            {
                "artifact": artifact,
                "path": str(full),
                "expected_sha256": expected,
                "actual_sha256": actual,
                "ok": actual == expected,
                "reason": None if actual == expected else "sha256 mismatch",
            }
        )
    return reports


def verify_media_created(
    result: dict[str, Any], project_dir: Path
) -> list[dict[str, Any]]:
    """Verify every media_created path exists and is non-empty."""
    reports: list[dict[str, Any]] = []
    for media in result.get("media_created", []):
        rel_path = media.get("path")
        if not rel_path:
            reports.append({"path": None, "ok": False, "reason": "missing path"})
            continue
        full = Path(rel_path)
        if not full.is_absolute():
            full = project_dir / rel_path
        reports.append(
            {
                "path": str(full),
                "ok": full.exists() and full.stat().st_size > 0,
                "reason": None if full.exists() and full.stat().st_size > 0 else "missing or empty",
            }
        )
    return reports


def verify_tool_run_ledger(
    result: dict[str, Any], project_dir: Path
) -> tuple[list[str], list[str]]:
    """Check every tool_run_id exists in the project's tool-run ledger.

    Returns (missing_ids, verified_ids). The ledger lives at
    projects/<id>/tool_runs/<run_id>.json (written by invoke-tool).
    """
    ledger_dir = project_dir / "tool_runs"
    missing: list[str] = []
    verified: list[str] = []
    for run_id in result.get("tool_run_ids", []) or []:
        if (ledger_dir / f"{run_id}.json").exists():
            verified.append(run_id)
        else:
            missing.append(run_id)
    return missing, verified


def validate_expected_artifacts(
    result: dict[str, Any],
    expected_names: list[str],
    project_dir: Path,
) -> list[dict[str, Any]]:
    """Schema-validate every expected artifact the host claims to have written.

    Loads each artifact from its declared path, runs validate_artifact
    against schemas/artifacts/, and reports pass/fail per artifact.
    """
    written = {out.get("artifact"): out for out in result.get("outputs_written", [])}
    reports: list[dict[str, Any]] = []
    for name in expected_names:
        if name not in written:
            reports.append(
                {"artifact": name, "ok": False, "reason": "expected artifact not in outputs_written"}
            )
            continue
        out = written[name]
        full = Path(out["path"])
        if not full.is_absolute():
            full = project_dir / out["path"]
        if not full.exists():
            reports.append({"artifact": name, "ok": False, "reason": "file missing"})
            continue
        try:
            with open(full) as f:
                data = json.load(f)
            if name in ARTIFACT_NAMES:
                validate_artifact(name, data)
            reports.append({"artifact": name, "ok": True, "reason": None})
        except Exception as exc:  # JSON decode + schema validation
            reports.append({"artifact": name, "ok": False, "reason": str(exc)})
    return reports


def validate_stage_result(result: dict[str, Any]) -> None:
    """Validate the StageResult against the protocol contract. Raises on failure."""
    jsonschema.validate(instance=result, schema=load_result_schema())


# ---------------------------------------------------------------------------
# Submission entry point
# ---------------------------------------------------------------------------


def submit_stage(
    project_dir: Path,
    result: dict[str, Any],
    *,
    project_id: str,
    pipeline: str,
    manifest: dict[str, Any],
    stage_order: list[str],
) -> dict[str, Any]:
    """Submit a StageResult: validate contract, verify facts, decide outcome.

    Returns a submission report:
    {
      "stage", "stage_run_id", "decision", "outcome",
      "validations": {contract, run_match, outputs, media, tool_runs, artifacts},
      "findings": [...], "next_action": ..., "revision_path": ...
    }

    Raises StageValidationError for contract or lease violations (the host
    cannot request completed directly; that is rejected at the contract
    level before any validation runs).
    """
    # 1. Contract — the result must be a legal StageResult.
    validate_stage_result(result)

    stage = result["stage_run_id"] and _stage_for_run(project_dir, stage_order, result["stage_run_id"])
    if stage is None:
        raise StageValidationError(
            f"No active run matches stage_run_id {result['stage_run_id']!r}"
        )

    # 2. Lease — the submitting run must be the active in_progress run.
    state = read_stage_state(project_dir, stage)
    if state.get("status") not in {"in_progress", "validating"}:
        raise StageValidationError(
            f"Stage {stage!r} is {state.get('status')!r}; submit-stage requires "
            "an in_progress lease (claim the stage with prepare-stage first)"
        )
    if state.get("stage_run_id") != result["stage_run_id"]:
        raise StageValidationError(
            f"stage_run_id {result['stage_run_id']!r} does not match the active "
            f"run {state.get('stage_run_id')!r} for stage {stage!r}"
        )

    # A submit with decision=blocked/cancelled does not enter validating.
    decision = result.get("decision")
    if decision == "cancelled":
        from lib.host_agent.state_machine import cancel_run

        cancel_run(project_dir, stage, result["stage_run_id"])
        return {
            "stage": stage,
            "stage_run_id": result["stage_run_id"],
            "decision": "cancelled",
            "outcome": "cancelled",
            "validations": {},
            "findings": result.get("findings", []),
            "next_action": "stage is back to ready; claim again with prepare-stage",
            "revision_path": None,
        }
    if decision == "blocked":
        enter_validating(project_dir, stage, result["stage_run_id"])
        rev_path = record_revision(
            project_dir,
            stage,
            result["stage_run_id"],
            "blocked",
            inputs=[],
            outputs=[],
            tool_run_ids=result.get("tool_run_ids", []),
            validation={"reason": result.get("blocked_reason")},
            next_action="blocked by host; human must clear the blocker before the stage can be re-claimed",
            project_id=project_id,
            pipeline=pipeline,
        )
        return {
            "stage": stage,
            "stage_run_id": result["stage_run_id"],
            "decision": "blocked",
            "outcome": "blocked",
            "validations": {"contract": {"ok": True}},
            "findings": result.get("findings", []),
            "next_action": "blocked — human intervention required",
            "revision_path": str(rev_path),
        }

    # 3. Enter validating — the kernel now owns the outcome.
    enter_validating(project_dir, stage, result["stage_run_id"])

    # 4. Fact verification.
    outputs_report = verify_outputs_written(result, project_dir)
    media_report = verify_media_created(result, project_dir)
    missing_runs, verified_runs = verify_tool_run_ledger(result, project_dir)

    stage_cfg = next((s for s in manifest.get("stages", []) if s.get("name") == stage), {})
    expected_names = list(stage_cfg.get("produces", []) or [])
    artifacts_report = validate_expected_artifacts(result, expected_names, project_dir)

    # 5. Outcome decision.
    findings: list[dict[str, Any]] = []
    failures: list[str] = []

    bad_outputs = [r for r in outputs_report if not r["ok"]]
    if bad_outputs:
        failures.append(f"{len(bad_outputs)} output file(s) failed existence/hash verification")
        findings.append({"category": "critical", "detail": "outputs", "items": bad_outputs})

    bad_media = [r for r in media_report if not r["ok"]]
    if bad_media:
        failures.append(f"{len(bad_media)} media file(s) missing or empty")
        findings.append({"category": "critical", "detail": "media", "items": bad_media})

    if missing_runs:
        failures.append(f"tool_run_ids not in ledger: {missing_runs}")
        findings.append({"category": "critical", "detail": "tool_runs", "items": missing_runs})

    bad_artifacts = [r for r in artifacts_report if not r["ok"]]
    if bad_artifacts:
        failures.append(f"{len(bad_artifacts)} expected artifact(s) failed schema validation")
        findings.append({"category": "critical", "detail": "artifacts", "items": bad_artifacts})

    # Host self-review findings feed the record but do not decide the outcome.
    for f in result.get("findings", []) or []:
        findings.append({"category": f.get("category", "suggestion"), "detail": "host-self-review", "items": f})

    if failures:
        outcome = "revision_required"
        next_action = "fix the failing validations and resubmit (new revision is recorded)"
    else:
        gated = bool(stage_cfg.get("human_approval_default", False))
        outcome = "awaiting_human" if gated else "completed"
        next_action = "awaiting human approval" if gated else "proceed to next stage"

    rev_path = record_revision(
        project_dir,
        stage,
        result["stage_run_id"],
        outcome,
        inputs=[
            {"artifact": a, "path": str(project_dir / "artifacts" / f"{a}.json")}
            for a in (stage_cfg.get("required_artifacts_in", []) or [])
        ],
        outputs=[
            {"artifact": r["artifact"], "path": r["path"], "sha256": r.get("actual_sha256")}
            for r in outputs_report
        ],
        tool_run_ids=result.get("tool_run_ids", []),
        validation={
            "contract": {"ok": True},
            "outputs": outputs_report,
            "media": media_report,
            "tool_runs": {"missing": missing_runs, "verified": verified_runs},
            "artifacts": artifacts_report,
        },
        next_action=next_action,
        project_id=project_id,
        pipeline=pipeline,
    )

    return {
        "stage": stage,
        "stage_run_id": result["stage_run_id"],
        "decision": "submit",
        "outcome": outcome,
        "validations": {
            "contract": {"ok": True},
            "outputs": outputs_report,
            "media": media_report,
            "tool_runs": {"missing": missing_runs, "verified": verified_runs},
            "artifacts": artifacts_report,
        },
        "findings": findings,
        "next_action": next_action,
        "revision_path": str(rev_path),
    }


def _stage_for_run(project_dir: Path, stage_order: list[str], run_id: str) -> Optional[str]:
    """Find which stage owns a given stage_run_id (or None)."""
    for stage in stage_order:
        state = read_stage_state(project_dir, stage)
        if state.get("stage_run_id") == run_id:
            return stage
    return None
