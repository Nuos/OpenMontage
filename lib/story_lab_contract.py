"""Story Lab runtime contract helpers.

This module is intentionally small and dependency-free. The installer adds a guarded
wrapper to OpenMontage's checkpoint validator so Story Lab's manifest-declared outputs
are mandatory at runtime. Existing pipelines are unaffected.
"""
from __future__ import annotations
from typing import Any, Iterable

PIPELINE_NAME = "story-lab"
TERMINAL_STAGE_STATUSES = {"completed", "awaiting_human"}


def get_stage(manifest: dict[str, Any], stage_name: str) -> dict[str, Any]:
    for stage in manifest.get("stages", []):
        if stage.get("name") == stage_name:
            return stage
    raise KeyError(f"Stage {stage_name!r} is not declared in the Story Lab manifest")


def declared_outputs(manifest: dict[str, Any], stage_name: str) -> list[str]:
    return list(get_stage(manifest, stage_name).get("produces", []) or [])


def validate_manifest_artifact_flow(manifest: dict[str, Any]) -> list[str]:
    """Return contract errors for required_artifacts_in / produces flow."""
    errors: list[str] = []
    available: set[str] = set()
    for stage in manifest.get("stages", []):
        name = stage.get("name", "<unnamed>")
        required = set(stage.get("required_artifacts_in", []) or [])
        missing = sorted(required - available)
        if missing:
            errors.append(f"{name}: required artifacts are not produced by prior stages: {missing}")
        available.update(stage.get("produces", []) or [])
    return errors


def validate_story_lab_checkpoint(
    checkpoint: dict[str, Any],
    manifest: dict[str, Any],
    registered_artifact_names: Iterable[str],
    error_cls: type[Exception] = ValueError,
) -> None:
    """Enforce Story Lab manifest-declared outputs on completed/gated checkpoints."""
    if checkpoint.get("pipeline_type") != PIPELINE_NAME:
        return
    if checkpoint.get("status") not in TERMINAL_STAGE_STATUSES:
        return
    stage_name = checkpoint.get("stage")
    artifacts = checkpoint.get("artifacts") or {}
    required = declared_outputs(manifest, stage_name)
    missing = [name for name in required if name not in artifacts]
    if missing:
        raise error_cls(
            f"STORY-LAB ARTIFACT CONTRACT VIOLATION: stage {stage_name!r} "
            f"must include manifest-declared outputs {missing}; declared={required}."
        )
    # Semantic stage contract: a completed consultation gate must contain the
    # user's resolved approval, not merely a schema-valid pending proposal.
    if stage_name == "creative_proposal" and checkpoint.get("status") == "completed":
        proposal = artifacts.get("creative_proposal") or {}
        approval = proposal.get("approval") or {}
        if approval.get("status") != "approved":
            raise error_cls(
                "STORY-LAB APPROVAL CONTRACT VIOLATION: creative_proposal cannot "
                "be completed until creative_proposal.approval.status='approved'."
            )
    registered = set(registered_artifact_names)
    unknown = [name for name in required if name not in registered]
    if unknown:
        raise error_cls(
            f"STORY-LAB ARTIFACT REGISTRY VIOLATION: declared outputs are not registered: {unknown}."
        )
