"""Shared fixtures for Host-Agent protocol tests."""

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from lib.checkpoint import init_project  # noqa: E402
from lib.pipeline_loader import get_stage_order, load_pipeline_readonly  # noqa: E402

PIPELINE = "script-to-video"


def minimal_brief() -> dict:
    return {
        "version": "1.0",
        "title": "Test brief",
        "hook": "A hook",
        "key_points": ["point one", "point two"],
        "tone": "informative",
        "style": "clean-professional",
        "target_platform": "youtube",
        "target_duration_seconds": 60,
    }


def minimal_generation_workflow(project_id: str) -> dict:
    """Schema-valid generation_workflow (16 phases, full traceability)."""
    phase = {
        "status": "NOT_STARTED",
        "todos": [],
        "outputs": [],
        "exit_criteria_met": False,
    }
    return {
        "version": "1.0",
        "project_id": project_id,
        "pipeline": PIPELINE,
        "phases": {f"{i:02d}": dict(phase) for i in range(16)},
        "provider_policy": {
            "selection": "auto",
            "preferred_provider": None,
            "locked_provider": None,
            "locked_model": None,
            "secrets_policy": "environment_only",
        },
        "traceability": {
            "prompt_hashes": [],
            "payload_hashes": [],
            "task_ids": [],
            "gate_report_refs": [],
        },
    }


def write_artifact(project_dir: Path, name: str, data: dict) -> Path:
    path = project_dir / "artifacts" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return path


def minimal_proposal_packet() -> dict:
    def concept(cid: str) -> dict:
        return {
            "id": cid,
            "title": f"Concept {cid}",
            "hook": "A hook that grabs attention",
            "narrative_structure": "story",
            "visual_approach": "cinematic stills with motion",
            "target_duration_seconds": 60,
            "key_points": ["point one", "point two"],
            "why_this_works": "grounded in the brief",
        }

    return {
        "version": "1.0",
        "concept_options": [concept("c1"), concept("c2"), concept("c3")],
        "selected_concept": {"concept_id": "c1", "rationale": "best fit"},
        "production_plan": {
            "pipeline": "script-to-video",
            "stages": [
                {
                    "stage": "idea",
                    "tools": [],
                    "approach": "follow the director skill",
                }
            ],
            "render_runtime": "ffmpeg",
        },
        "cost_estimate": {
            "total_estimated_usd": 1.0,
            "line_items": [],
            "budget_verdict": "within_budget",
        },
        "approval": {"status": "pending"},
    }


def minimal_decision_log() -> dict:
    return {"version": "1.0", "project_id": "p", "decisions": []}


def minimal_script() -> dict:
    return {
        "version": "1.0",
        "title": "Test script",
        "total_duration_seconds": 60,
        "sections": [
            {
                "id": "s1",
                "text": "Hello and welcome.",
                "start_seconds": 0.0,
                "end_seconds": 10.0,
            }
        ],
    }


def minimal_scene_plan() -> dict:
    return {
        "version": "1.0",
        "scenes": [
            {
                "id": "sc1",
                "type": "generated",
                "description": "Opening",
                "start_seconds": 0.0,
                "end_seconds": 10.0,
            }
        ],
    }


def minimal_shot_contracts() -> dict:
    """Schema-valid shot_contracts (character-animation shot contract)."""
    return {
        "version": "1.0",
        "project_id": "p",
        "shots": [
            {
                "shot_id": "shot-1",
                "shot_function": "establish",
                "theme_lock_refs": [],
                "start_state": {},
                "main_action": {
                    "actor_id": "actor-1",
                    "direction": "center",
                    "range": "medium",
                    "speed": "normal",
                    "count": 1,
                },
                "end_state": {},
                "fixed_variables": [],
                "allowed_changes": [],
                "forbidden_changes": [],
                "camera": {"movement": "static"},
                "previous_interface": {},
                "next_interface": {},
                "acceptance_thresholds": {},
            }
        ],
    }


def minimal_edit_decisions() -> dict:
    return {
        "version": "1.0",
        "cuts": [
            {
                "id": "cut-1",
                "source": "shot-1",
                "in_seconds": 0.0,
                "out_seconds": 5.0,
            }
        ],
        "render_runtime": "ffmpeg",
    }


def minimal_gate_review() -> dict:
    return {"version": "1.0", "project_id": "p", "reports": []}


def minimal_asset_manifest() -> dict:
    return {
        "version": "1.0",
        "assets": [
            {
                "id": "asset-1",
                "type": "video",
                "path": "assets/video/asset-1.mp4",
                "source_tool": "test",
                "scene_id": "sc1",
            }
        ],
    }


@pytest.fixture
def project(tmp_path):
    """A fresh initialized project under tmp_path (uses real script-to-video manifest)."""
    pid = "host-agent-test"
    project_dir = init_project(
        pid, title="Host Agent Test", pipeline_type=PIPELINE, pipeline_dir=tmp_path
    )
    manifest = load_pipeline_readonly(PIPELINE)
    return {
        "id": pid,
        "dir": project_dir,
        "manifest": manifest,
        "stage_order": get_stage_order(manifest),
    }
