"""Host Stage Task Envelope builder (prepare-stage).

The envelope is the kernel's formal handoff to a host agent: it names the
skills to read, the input artifacts to consume (with resolved paths), the
todos to complete, the tools the stage may use, the outputs the kernel
expects (with schema contracts), and the gate policy. The host builds no
part of the envelope — it reads it and works against it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

import jsonschema

from lib.host_agent.state_machine import claim_stage, read_stage_state

PROTOCOL_SCHEMA_DIR = Path(__file__).resolve().parent.parent.parent / "schemas" / "protocols"

TASK_ENVELOPE_SCHEMA = PROTOCOL_SCHEMA_DIR / "host_stage_task.schema.json"

#: Artifact names whose payload is small and routinely needed inline (brief,
#: script text, decisions). Everything else is referenced by path only.
_INLINE_ARTIFACTS = frozenset({"brief", "decision_log"})


def _load_protocol_schema(name: str) -> dict[str, Any]:
    path = PROTOCOL_SCHEMA_DIR / f"{name}.schema.json"
    with open(path) as f:
        return json.load(f)


def load_task_schema() -> dict[str, Any]:
    return _load_protocol_schema("host_stage_task")


def validate_task_envelope(envelope: dict[str, Any]) -> None:
    """Validate an envelope against the protocol contract. Raises on failure."""
    jsonschema.validate(instance=envelope, schema=load_task_schema())


def _resolve_artifact_inputs(
    project_dir: Path, artifact_names: list[str]
) -> dict[str, Any]:
    """Resolve required input artifacts to project-relative paths.

    Artifacts live at ``projects/<id>/artifacts/<name>.json`` (legacy
    convention) — the same location the Backlot board reads. Missing inputs
    are reported as paths that do not exist; the envelope still names them so
    the host knows what was expected, but the kernel refuses to prepare a
    stage whose required inputs are missing (see build_stage_envelope).
    """
    inputs: dict[str, Any] = {}
    for name in artifact_names:
        path = project_dir / "artifacts" / f"{name}.json"
        if path.exists():
            if name in _INLINE_ARTIFACTS:
                try:
                    with open(path) as f:
                        inputs[name] = json.load(f)
                    continue
                except (json.JSONDecodeError, OSError):
                    pass  # fall through to path reference
            inputs[name] = {"path": str(path)}
        else:
            inputs[name] = {"path": str(path), "exists": False}
    return inputs


def _stage_from_manifest(manifest: dict[str, Any], stage: str) -> Optional[dict[str, Any]]:
    for s in manifest.get("stages", []):
        if s.get("name") == stage:
            return s
    return None


def _default_todos(stage_cfg: dict[str, Any], manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Derive concrete todos from the manifest stage contract."""
    produces = stage_cfg.get("produces", [])
    required_in = stage_cfg.get("required_artifacts_in", [])
    review_focus = stage_cfg.get("review_focus", [])
    todos: list[dict[str, Any]] = [
        {
            "id": "read-skills",
            "title": "Read the stage director skill and any referenced Layer 3 skills",
            "detail": f"Directors: {stage_cfg.get('skill', 'unknown')}",
        },
        {
            "id": "read-inputs",
            "title": "Read required input artifacts",
            "detail": ", ".join(required_in) if required_in else "(first stage: no required inputs)",
        },
        {
            "id": "produce-artifacts",
            "title": "Produce and write all expected artifacts",
            "detail": ", ".join(produces) if produces else "(no artifacts declared)",
        },
        {
            "id": "self-review",
            "title": "Self-review against the manifest review_focus",
            "detail": "; ".join(review_focus[:3]) if review_focus else "manifest declares no review_focus",
        },
        {
            "id": "submit",
            "title": "Submit a versioned StageResult via submit-stage",
            "detail": "decision=submit, outputs_written with sha256, tool_run_ids from invoke-tool",
        },
    ]
    return todos


def build_stage_envelope(
    project_dir: Path,
    manifest: dict[str, Any],
    stage: str,
    *,
    pipeline: str,
    project_id: str,
    lease_owner: str = "host-agent",
) -> dict[str, Any]:
    """Build (and validate) the Task Envelope for a stage, claiming it.

    Raises ValueError when the stage is unknown or its required inputs are
    missing (the kernel refuses to hand out work that cannot be done).
    """
    stage_cfg = _stage_from_manifest(manifest, stage)
    if stage_cfg is None:
        raise ValueError(f"Stage {stage!r} not declared in pipeline {pipeline!r}")

    required_in = stage_cfg.get("required_artifacts_in", [])
    inputs = _resolve_artifact_inputs(project_dir, required_in)
    missing = [k for k, v in inputs.items() if isinstance(v, dict) and v.get("exists") is False]
    if missing:
        raise ValueError(
            f"Stage {stage!r} requires input artifact(s) {missing} which do not exist "
            f"under {project_dir / 'artifacts'}. Complete the previous stage first."
        )

    stage_order = [s["name"] for s in manifest.get("stages", [])]
    claimed = claim_stage(project_dir, stage, stage_order, lease_owner=lease_owner)

    produces = stage_cfg.get("produces", []) or []
    outputs_expected = [
        {
            "artifact": name,
            "path": str(project_dir / "artifacts" / f"{name}.json"),
            "schema": f"schemas/artifacts/{name}.schema.json",
        }
        for name in produces
    ]
    if not outputs_expected:
        raise ValueError(f"Stage {stage!r} declares no produces — envelope cannot be built")

    ep_skill = None
    orch = manifest.get("orchestration", {})
    if orch.get("skill"):
        ep_skill = orch["skill"]
    director = stage_cfg.get("skill")

    envelope = {
        "protocol_version": "1.0",
        "project_id": project_id,
        "pipeline": pipeline,
        "stage": stage,
        "stage_run_id": claimed["stage_run_id"],
        "skills": {
            "executive_producer": ep_skill or "",
            "director": director or "",
        },
        "inputs": inputs,
        "todos": _default_todos(stage_cfg, manifest),
        "tools_allowed": list(dict.fromkeys(stage_cfg.get("tools_available", []) or [])),
        "outputs_expected": outputs_expected,
        "policies": stage_cfg.get("policies", []) or [],
        "gate": {
            "human_approval_default": bool(stage_cfg.get("human_approval_default", False)),
            "checkpoint_required": bool(stage_cfg.get("checkpoint_required", True)),
        },
        "context_budget": {"max_revisions_per_stage": manifest.get("orchestration", {}).get("max_revisions_per_stage", 3)},
    }
    validate_task_envelope(envelope)
    return envelope


def current_run_id(project_dir: Path, stage: str) -> Optional[str]:
    """The stage's active stage_run_id, if the stage is in_progress/validating."""
    state = read_stage_state(project_dir, stage)
    return state.get("stage_run_id")
