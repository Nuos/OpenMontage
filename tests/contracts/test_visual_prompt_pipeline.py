from pathlib import Path

from lib.pipeline_loader import load_pipeline
from schemas.artifacts import load_schema


ROOT = Path(__file__).resolve().parents[2]


def test_visual_prompt_pipeline_loads_and_references_existing_skills():
    manifest = load_pipeline("visual-prompt")

    assert manifest["name"] == "visual-prompt"
    assert len(manifest["stages"]) == 10
    assert all(stage.get("tools_available") == [] for stage in manifest["stages"])

    for skill in manifest.get("required_skills", []):
        if not skill.startswith("meta/"):
            assert (ROOT / "skills" / f"{skill}.md").exists(), skill

    for stage in manifest["stages"]:
        assert (ROOT / "skills" / f"{stage['skill']}.md").exists(), stage["skill"]
        for artifact in stage.get("produces", []):
            load_schema(artifact)


def test_visual_prompt_pipeline_does_not_reuse_visual_production_preflight_schema():
    manifest = load_pipeline("visual-prompt")
    produced = {
        artifact
        for stage in manifest["stages"]
        for artifact in stage.get("produces", [])
    }

    assert "visual_prompt_preflight_report" in produced
    assert "prompt_preflight_report" not in produced
    assert load_schema("visual_prompt_preflight_report")["$id"] == (
        "openmontage/artifacts/visual_prompt_preflight_report"
    )
