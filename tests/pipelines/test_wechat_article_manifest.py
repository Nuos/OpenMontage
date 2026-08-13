"""WeChat article pipeline manifest tests (devplan test plan A)."""

import sys
from pathlib import Path

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
sys.path.insert(0, PROJECT_ROOT)

from lib.pipeline_loader import (
    get_stage_human_approval_default,
    get_stage_order,
    list_pipelines,
    load_pipeline,
)

EXPECTED_STAGES = [
    "intake", "topic", "research", "proposal", "outline", "draft",
    "fact_check", "edit", "visuals", "package", "final_review",
    "draft_upload", "publish_preview", "publish_commit", "publish_verify",
]

HUMAN_GATED_STAGES = {"topic", "proposal", "outline", "visuals", "final_review", "publish_preview"}


def test_manifest_loads_and_is_discovered():
    assert "wechat-article" in list_pipelines()
    manifest = load_pipeline("wechat-article")
    assert manifest["name"] == "wechat-article"
    assert manifest["category"] == "custom"
    assert manifest["stability"] == "beta"


def test_stage_order_is_exactly_15():
    manifest = load_pipeline("wechat-article")
    assert get_stage_order(manifest) == EXPECTED_STAGES
    assert len(EXPECTED_STAGES) == 15


def test_all_skill_paths_exist():
    manifest = load_pipeline("wechat-article")
    root = Path(__file__).resolve().parent.parent.parent / "skills"
    for required in manifest["required_skills"]:
        path = root / f"{required}.md"
        assert path.exists(), f"required skill missing: {required}"
    for stage in manifest["stages"]:
        skill = stage.get("skill")
        if skill:
            assert (root / f"{skill}.md").exists(), f"stage skill missing: {skill}"


def test_every_produced_artifact_has_schema():
    manifest = load_pipeline("wechat-article")
    schema_dir = Path(__file__).resolve().parent.parent.parent / "schemas" / "artifacts"
    for stage in manifest["stages"]:
        for artifact in stage.get("produces", []):
            if artifact == "decision_log":
                continue  # shared auxiliary artifact, not a per-pipeline schema
            assert (schema_dir / f"{artifact}.schema.json").exists(), (
                f"stage {stage['name']} produces {artifact} but no schema exists"
            )


def test_expected_human_gates():
    manifest = load_pipeline("wechat-article")
    for stage in manifest["stages"]:
        name = stage["name"]
        gated = get_stage_human_approval_default(manifest, name)
        if name in HUMAN_GATED_STAGES:
            assert gated is True, f"{name} must be human-gated"
        else:
            assert gated is False, f"{name} must auto-proceed"


def test_publish_commit_gate_contract():
    """The public-publish side effect is protected: preview gates, commit not."""
    manifest = load_pipeline("wechat-article")
    stages = {s["name"]: s for s in manifest["stages"]}
    assert stages["publish_preview"]["human_approval_default"] is True
    assert stages["publish_commit"]["human_approval_default"] is False
    assert "wechat_publish_preview" in stages["publish_preview"]["produces"]
    assert "wechat_publish_receipt" in stages["publish_commit"]["produces"]
    assert "wechat_official_account" in stages["publish_commit"]["required_tools"]


def test_required_tools_declared():
    manifest = load_pipeline("wechat-article")
    stages = {s["name"]: s for s in manifest["stages"]}
    assert "wechat_html_packager" in stages["package"]["required_tools"]
    assert "wechat_official_account" in stages["draft_upload"]["required_tools"]
