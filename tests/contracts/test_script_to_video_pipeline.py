from __future__ import annotations

from pathlib import Path

import jsonschema
import pytest

from lib.delivery_promise import PromiseType, classify_from_brief
from lib.pipeline_loader import get_stage_order, load_pipeline
from schemas.artifacts import load_schema


ROOT = Path(__file__).resolve().parent.parent.parent


def test_script_to_video_manifest_and_directors_are_complete():
    manifest = load_pipeline("script-to-video")
    assert get_stage_order(manifest) == [
        "idea", "proposal", "script", "scene_plan", "assets", "edit", "compose", "publish"
    ]
    assert manifest["stability"] == "beta"
    assert "video_selector" in next(s for s in manifest["stages"] if s["name"] == "assets")["required_tools"]
    for stage in manifest["stages"]:
        skill = ROOT / "skills" / f"{stage['skill']}.md"
        assert skill.is_file(), skill


def test_script_to_video_defaults_to_motion_led_delivery():
    promise = classify_from_brief("script-to-video", {})
    assert promise.promise_type == PromiseType.MOTION_LED
    assert promise.motion_required is True


def test_generation_workflow_requires_all_00_to_15_phases():
    schema = load_schema("generation_workflow")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({
            "version": "1.0", "project_id": "demo", "pipeline": "script-to-video",
            "provider_policy": {"selection": "auto", "secrets_policy": "environment_only"},
            "phases": {},
            "traceability": {"prompt_hashes": [], "payload_hashes": [], "task_ids": [], "gate_report_refs": []},
        }, schema)


def test_gate_review_cannot_pass_with_p0_or_p1():
    schema = load_schema("gate_review")
    invalid = {
        "version": "1.0",
        "project_id": "demo",
        "reports": [{
            "gate_id": "GATE_02", "shot_id": "E01-S01", "decision": "PASS",
            "summary": {"p0": 0, "p1": 1, "p2": 0}, "checks": [], "next_action": "LOCK",
        }],
    }
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(invalid, schema)
