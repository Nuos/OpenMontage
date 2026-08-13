"""Contract tests for the video-analysis-assets pipeline.

Covers the TEST_PLAN.md contract surface that is testable without installed
ML backends: manifest + skill + prompt presence, registry discovery and
tool contract fields, artifact schema validation against fixtures, and the
deterministic multimodal_timeline_builder / video_understand_selector logic.
"""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from lib.pipeline_loader import get_stage_order, load_pipeline
from schemas.artifacts import load_schema
from tools.analysis.multimodal_timeline_builder import MultimodalTimelineBuilder
from tools.analysis.video_understand_selector import (
    KNOWN_BACKENDS,
    PREFERRED_ALIASES,
    VideoUnderstandSelector,
)
from tools.base_tool import ToolTier
from tools.tool_registry import registry

ROOT = Path(__file__).resolve().parent.parent.parent

NEW_TOOLS = [
    "video_understand_selector",
    "minicpm_video_understand",
    "gemini_video_understand",
    "qwen_video_understand",
    "audio_source_separator",
    "music_analyzer",
    "multimodal_timeline_builder",
]

NEW_ARTIFACTS = [
    "source_intake",
    "media_inventory",
    "visual_analysis",
    "audio_music_analysis",
    "dialogue_analysis",
    "multimodal_timeline",
    "film_critique_report",
    "prompt_asset_manifest",
    "screenplay_package",
    "analysis_delivery_report",
]

# ClawHub-sourced Layer 3 skills integrated for this pipeline
# (owner/name on clawhub.ai, installed under .agents/skills/).
CLAWHUB_LAYER3_SKILLS = {
    "video-understanding": ("bill492", ["scripts/analyze_video.py"]),
    "video-analyzer": ("minilozio", ["scripts/analyze_video.py"]),
    "video-to-screenplay": ("hyldmh", ["scripts/video_to_screenplay.py"]),
}


def test_video_analysis_manifest_and_stage_order():
    manifest = load_pipeline("video-analysis-assets")
    assert manifest["stability"] == "beta"
    assert get_stage_order(manifest) == [
        "intake",
        "decompose",
        "visual_analysis",
        "audio_music_analysis",
        "dialogue_analysis",
        "multimodal_fusion",
        "report",
        "prompt_assets",
        "screenplay_assets",
        "package",
    ]
    # Reference input is a first-class supported entry point.
    assert manifest["reference_input"]["supported"] is True
    assert manifest["reference_input"]["analysis_depth"] == "deep"


def test_video_analysis_stage_skills_and_prompts_exist():
    manifest = load_pipeline("video-analysis-assets")
    for stage in manifest["stages"]:
        skill = ROOT / "skills" / f"{stage['skill']}.md"
        assert skill.is_file(), f"Missing director skill: {skill}"
    # Gateway skill + all prompt contracts exist.
    assert (ROOT / "skills/meta/video-analysis-gateway.md").is_file()
    for prompt in [
        "intake", "decompose", "visual-analysis", "audio-analysis",
        "dialogue-analysis", "fusion", "gateway", "report",
        "prompt-assets", "screenplay", "package",
    ]:
        assert (ROOT / "prompts" / f"{prompt}.prompt.md").is_file(), prompt


def test_video_analysis_required_skills_registered_in_index():
    index = (ROOT / "skills/INDEX.md").read_text(encoding="utf-8")
    assert "video-analysis-assets" in index
    assert "meta/video-analysis-gateway" in index


@pytest.mark.parametrize("tool_name", NEW_TOOLS)
def test_new_tools_discovered_with_full_contract(tool_name):
    registry.ensure_discovered()
    tool = registry.get(tool_name)
    assert tool is not None, f"{tool_name} not discovered by ToolRegistry"
    info = tool.get_info()
    assert info["name"] == tool_name
    assert info["tier"] == ToolTier.ANALYZE.value
    assert info["capability"] == "analysis"
    assert info["input_schema"].get("type") == "object"
    assert info["output_schema"].get("type") == "object"
    assert isinstance(info["dependencies"], list)
    assert isinstance(info["fallback_tools"], list)
    assert isinstance(info["user_visible_verification"], list)
    assert isinstance(info["resource_profile"], dict)


def test_semantic_analyzer_registered_and_deepseek():
    """semantic_analyzer 工具必须被注册表发现，且为 deepseek 云端后端（文本语义分析）。"""
    from tools.tool_registry import registry
    registry.ensure_discovered()
    tool = registry.get("semantic_analyzer")
    assert tool is not None
    assert tool.capability == "analysis"
    assert tool.provider == "deepseek"
    assert tool.runtime.value == "api"
    # 无凭据时必须如实报错（不伪造结果）
    home = Path.home()
    cfg = home / ".hellollm" / "config.json"
    if not cfg.exists():
        r = tool.execute({"evidence": "test"})
        assert not r.success
        assert "config.json" in (r.error or "")


def test_init_project_layout_includes_intermediate(tmp_path):
    """init_project 骨架必须含 intermediate/（临时/缓存统一收纳）与交付目录。"""
    from lib.checkpoint import init_project
    p = init_project("layout-test", pipeline_dir=Path(tmp_path),
                     title="layout", pipeline_type="video-analysis-assets")
    for sub in ("artifacts", "intermediate/raw", "intermediate/work", "intermediate/logs",
                "reports", "story", "deliverables", "assets/prompts", "renders"):
        assert (Path(p) / sub).is_dir(), f"missing {sub}"


def test_manifest_required_tools_all_registered():
    manifest = load_pipeline("video-analysis-assets")
    registry.ensure_discovered()
    for stage in manifest["stages"]:
        for tool_name in stage.get("required_tools", []):
            assert registry.get(tool_name) is not None, (
                f"stage {stage['name']} requires unregistered tool {tool_name}"
            )


# ----------------------------------------------------------------------
# ClawHub Layer 3 skills — presence, validity, and tool wiring
# ----------------------------------------------------------------------


@pytest.mark.parametrize("skill_name", sorted(CLAWHUB_LAYER3_SKILLS))
def test_clawhub_layer3_skills_present_and_valid(skill_name):
    """Each integrated ClawHub skill ships a valid SKILL.md + its scripts."""
    owner, scripts = CLAWHUB_LAYER3_SKILLS[skill_name]
    skill_dir = ROOT / ".agents" / "skills" / skill_name
    assert skill_dir.is_dir(), f"Missing ClawHub skill dir: {skill_dir}"
    skill_md = skill_dir / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8")
    assert text.startswith("---"), f"{skill_name}: SKILL.md missing YAML frontmatter"
    assert "name:" in text.split("---")[1], f"{skill_name}: frontmatter lacks name"
    assert "description:" in text.split("---")[1], f"{skill_name}: frontmatter lacks description"
    # The integration note records the ClawHub owner for provenance.
    assert f"@{owner}" in text, f"{skill_name}: missing ClawHub provenance note"
    for script in scripts:
        assert (skill_dir / script).is_file(), f"{skill_name}: missing {script}"


@pytest.mark.parametrize("skill_name", sorted(CLAWHUB_LAYER3_SKILLS))
def test_clawhub_layer3_scripts_are_syntactically_valid(skill_name):
    """Downloaded scripts must parse; the redaction bug class is caught here."""
    import ast

    _, scripts = CLAWHUB_LAYER3_SKILLS[skill_name]
    for script in scripts:
        path = ROOT / ".agents" / "skills" / skill_name / script
        source = path.read_text(encoding="utf-8")
        ast.parse(source, filename=str(path))
        # ClawHub secret-redaction corruption pattern: `{api_key}` -> `***}`.
        # (An intentional `key == "***"` placeholder check is allowed.)
        assert "***}" not in source, (
            f"{skill_name}/{script}: redaction corrupted a format expression"
        )


def test_gemini_tool_agent_skills_reference_clawhub_skill():
    registry.ensure_discovered()
    tool = registry.get("gemini_video_understand")
    assert tool is not None
    assert "video-understanding" in tool.agent_skills
    selector = registry.get("video_understand_selector")
    assert selector is not None
    assert "video-understanding" in selector.agent_skills


@pytest.mark.parametrize("artifact_name", NEW_ARTIFACTS)
def test_new_artifact_schemas_registered_and_validate_fixtures(artifact_name):
    """Each new schema exists, registers, and accepts a minimal fixture."""
    schema = load_schema(artifact_name)
    fixture = _minimal_fixture(artifact_name)
    jsonschema.validate(fixture, schema)


def _minimal_fixture(name: str) -> dict:
    if name == "source_intake":
        return {
            "version": "1.0", "project_id": "demo",
            "source": {"type": "local_file", "uri": "/tmp/a.mp4",
                       "fingerprint": "abc", "status": "ready"},
            "analysis_contract": {"depth": "standard", "outputs": ["report"], "language": "zh"},
            "privacy": {"mode": "local_only", "cloud_upload_allowed": False},
        }
    if name == "media_inventory":
        return {
            "version": "1.0", "project_id": "demo",
            "source_metadata": {"duration_seconds": 30.0},
            "assets": [{
                "asset_id": "a1", "kind": "video", "path": "/tmp/a.mp4",
                "sha256": "x", "producer_tool": "video_analyzer", "status": "ready",
            }],
            "coverage": {},
        }
    if name == "visual_analysis":
        return {
            "version": "1.0", "backend": {"provider": "minicpm"},
            "scenes": [{
                "scene_id": "s1", "start": 0.0, "end": 5.0,
                "five_aspects": {
                    "subject": "A", "subject_motion": "N/A", "scene": "room",
                    "spatial_framing": "close-up", "camera": "static",
                },
                "evidence_refs": [],
            }],
            "characters": [], "locations": [], "uncertainties": [],
        }
    if name == "audio_music_analysis":
        return {
            "version": "1.0", "technical": {},
            "segments": [{
                "start": 0.0, "end": 5.0, "layers": ["music"], "evidence": {},
            }],
            "coverage": 1.0,
        }
    if name == "dialogue_analysis":
        return {
            "version": "1.0",
            "segments": [{
                "start": 0.0, "end": 2.0, "speaker_id": "u",
                "raw_text": "hi", "normalized_text": "hi", "confidence": 0.9,
            }],
            "speakers": [], "classic_line_candidates": [],
        }
    if name == "multimodal_timeline":
        return {
            "version": "1.0", "duration_seconds": 5.0,
            "beats": [{
                "beat_id": "b1", "start": 0.0, "end": 5.0,
                "narrative_function": "unclassified", "evidence_refs": [],
            }],
            "relations": [], "uncertainty_register": [],
        }
    if name == "film_critique_report":
        return {
            "version": "1.0", "synopsis": "S",
            "critique_sections": [{
                "title": "T", "observed_facts": [], "interpretation": "",
                "evaluation": "", "evidence_refs": [],
            }],
            "classic_plots": [], "evidence_index": [],
        }
    if name == "prompt_asset_manifest":
        return {
            "version": "1.0", "characters": [], "scenes": [],
            "classic_plots": [], "canonical_descriptors": {},
        }
    if name == "screenplay_package":
        return {
            "version": "1.0", "mode": "analysis_reconstruction",
            "logline": "L", "scenes": [], "shots": [], "continuity": {},
        }
    if name == "analysis_delivery_report":
        return {
            "version": "1.0", "release_status": "pass",
            "artifacts": [], "validation": {}, "reproduction": {},
        }
    raise KeyError(name)


# ----------------------------------------------------------------------
# multimodal_timeline_builder — deterministic logic
# ----------------------------------------------------------------------


def _timeline_fixture() -> dict:
    visual = {
        "scenes": [
            {"scene_id": "s1", "start": 0.0, "end": 4.0,
             "characters": ["c1"], "narrative_function": "establish",
             "confidence": 0.9},
            {"scene_id": "s2", "start": 4.0, "end": 10.0,
             "characters": ["c2"], "confidence": 0.7},
        ],
        "characters": [{"character_cluster_id": "c1"}, {"character_cluster_id": "c2"}],
        "locations": [],
    }
    audio = {
        "segments": [
            {"start": 0.0, "end": 4.0, "layers": ["music"]},
            {"start": 4.0, "end": 10.0, "layers": ["speech", "music"]},
        ]
    }
    dialogue = {
        "segments": [
            {"start": 4.5, "end": 6.0, "speaker_id": "c2", "raw_text": "hi",
             "normalized_text": "hi", "confidence": 0.9},
            {"start": 6.2, "end": 7.0, "speaker_id": "cX", "raw_text": "hello",
             "normalized_text": "hello", "confidence": 0.9},
        ]
    }
    return {"visual": visual, "audio": audio, "dialogue": dialogue}


def test_timeline_builder_coverage_and_schema_valid():
    f = _timeline_fixture()
    tool = MultimodalTimelineBuilder()
    result = tool.execute({
        "visual_analysis": json.dumps(f["visual"]),
        "audio_music_analysis": json.dumps(f["audio"]),
        "dialogue_analysis": json.dumps(f["dialogue"]),
        "duration_seconds": 10.0,
    })
    assert result.success
    assert result.data["schema_valid"] is True
    assert result.data["coverage"] == 1.0
    # Beats carry visual evidence + attached dialogue/music ids.
    beat1 = result.data["timeline"]["beats"][0]
    assert beat1["music_segment_ids"] == ["music_0000"]
    beat2 = result.data["timeline"]["beats"][1]
    assert set(beat2["dialogue_ids"]) == {"dialogue_0000", "dialogue_0001"}


def test_timeline_builder_preserves_speaker_conflicts_as_uncertainty():
    f = _timeline_fixture()
    tool = MultimodalTimelineBuilder()
    result = tool.execute({
        "visual_analysis": json.dumps(f["visual"]),
        "audio_music_analysis": json.dumps(f["audio"]),
        "dialogue_analysis": json.dumps(f["dialogue"]),
        "duration_seconds": 10.0,
    })
    kinds = [u["kind"] for u in result.data["timeline"]["uncertainty_register"]]
    assert "unmapped_speaker" in kinds
    # The matched speaker is mapped, the unmatched one is not guessed.
    relations = result.data["timeline"]["relations"]
    assert any(r["speaker_id"] == "c2" for r in relations)
    assert not any(r["speaker_id"] == "cX" for r in relations)


def test_timeline_builder_detects_coverage_gap():
    f = _timeline_fixture()
    f["visual"]["scenes"] = [
        {"scene_id": "s1", "start": 0.0, "end": 4.0, "confidence": 0.9},
    ]
    tool = MultimodalTimelineBuilder()
    result = tool.execute({
        "visual_analysis": json.dumps(f["visual"]),
        "audio_music_analysis": json.dumps(f["audio"]),
        "dialogue_analysis": json.dumps(f["dialogue"]),
        "duration_seconds": 10.0,
    })
    assert result.data["coverage"] < 0.99
    kinds = [u["kind"] for u in result.data["timeline"]["uncertainty_register"]]
    assert "coverage_gap" in kinds


# ----------------------------------------------------------------------
# video_understand_selector — routing rules
# ----------------------------------------------------------------------


def test_selector_returns_clean_error_without_backends(monkeypatch, tmp_path):
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"fake")
    tool = VideoUnderstandSelector()
    monkeypatch.setattr(tool, "_candidate_backends", lambda registry=None: [])
    result = tool.execute({"input_path": str(video)})
    assert not result.success
    assert "No video-understanding backend available" in (result.error or "")


def test_selector_local_first_routing(monkeypatch):
    tool = VideoUnderstandSelector()
    # Only minicpm + gemini usable -> local minicpm wins by default.
    monkeypatch.setattr(tool, "_candidate_backends", lambda registry=None: ["minicpm", "gemini"])
    assert tool._pick_backend({"preferred_provider": "auto", "allow_cloud": True}) == "minicpm"
    # Cloud backend requires explicit permission.
    monkeypatch.setattr(tool, "_candidate_backends", lambda registry=None: ["gemini"])
    assert tool._pick_backend({"preferred_provider": "auto", "allow_cloud": False}) is None
    assert tool._pick_backend({"preferred_provider": "auto", "allow_cloud": True}) == "gemini"


def test_selector_preferred_provider_alias(monkeypatch):
    tool = VideoUnderstandSelector()
    monkeypatch.setattr(tool, "_candidate_backends", lambda registry=None: ["gemini"])
    # 'google' is an alias for the gemini backend.
    assert tool._pick_backend({"preferred_provider": "google", "allow_cloud": True}) == "gemini"
    assert PREFERRED_ALIASES["google"] == "gemini"
    assert set(KNOWN_BACKENDS) == {"minicpm", "video_understand", "gemini", "qwen"}


def test_selector_rejects_cloud_without_permission(monkeypatch):
    tool = VideoUnderstandSelector()
    monkeypatch.setattr(tool, "_candidate_backends", lambda registry=None: ["minicpm", "gemini", "qwen"])
    rejected = tool._rejected_list({"preferred_provider": "auto", "allow_cloud": False})
    reasons = {r["backend"]: r["reason"] for r in rejected}
    assert "gemini" in reasons and "cloud" in reasons["gemini"]
    assert "qwen" in reasons and "cloud" in reasons["qwen"]
    assert "minicpm" not in reasons
