from __future__ import annotations

from pathlib import Path

import jsonschema
import pytest

from lib.checkpoint import CheckpointValidationError, validate_checkpoint
from lib.pipeline_loader import get_stage_order, load_pipeline
from lib.story_lab_contract import (
    validate_manifest_artifact_flow,
    validate_story_lab_checkpoint,
)
from schemas.artifacts import ARTIFACT_NAMES, load_schema


ROOT = Path(__file__).resolve().parent.parent.parent

STORY_LAB_ARTIFACTS = [
    "creative_intake",
    "concept_analysis",
    "creative_proposal",
    "story_bible",
    "story_architecture",
    "screenplay_draft",
    "screenplay_final",
    "rewrite_report",
    "creative_final_review",
    "delivery_manifest",
]


def test_story_lab_manifest_stage_order_and_flow():
    manifest = load_pipeline("story-lab")
    assert manifest["stability"] == "beta"
    assert get_stage_order(manifest) == [
        "intake",
        "analysis",
        "creative_proposal",
        "story_bible",
        "architecture",
        "screenplay",
        "rewrite",
        "final_qa",
        "delivery",
    ]
    assert validate_manifest_artifact_flow(manifest) == []


def test_story_lab_director_and_support_skills_exist():
    manifest = load_pipeline("story-lab")
    for skill_ref in manifest["required_skills"]:
        if skill_ref.startswith("pipelines/story-lab/"):
            assert (ROOT / "skills" / f"{skill_ref}.md").is_file(), skill_ref


@pytest.mark.parametrize("artifact_name", STORY_LAB_ARTIFACTS)
def test_story_lab_artifacts_registered_and_schemas_valid(artifact_name):
    assert artifact_name in ARTIFACT_NAMES
    jsonschema.Draft202012Validator.check_schema(load_schema(artifact_name))


def test_story_lab_custom_stage_checkpoint_passes_base_schema():
    checkpoint = {
        "version": "1.0",
        "project_id": "story-lab-contract-smoke",
        "pipeline_type": "story-lab",
        "stage": "analysis",
        "status": "in_progress",
        "timestamp": "2026-08-12T00:00:00+00:00",
        "artifacts": {},
    }
    validate_checkpoint(checkpoint)


def test_story_lab_rewrite_requires_all_manifest_declared_outputs():
    manifest = load_pipeline("story-lab")
    checkpoint = {
        "pipeline_type": "story-lab",
        "stage": "rewrite",
        "status": "completed",
        "artifacts": {"screenplay_final": {}},
    }
    with pytest.raises(CheckpointValidationError):
        validate_story_lab_checkpoint(
            checkpoint,
            manifest,
            STORY_LAB_ARTIFACTS,
            CheckpointValidationError,
        )
