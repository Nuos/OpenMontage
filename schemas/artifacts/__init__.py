"""Artifact schema loading and validation utilities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema

SCHEMA_DIR = Path(__file__).parent

ARTIFACT_NAMES = [
    "research_brief",
    "proposal_packet",
    "brief",
    "script",
    "character_design",
    "rig_plan",
    "pose_library",
    "scene_plan",
    "action_timeline",
    "asset_manifest",
    "edit_decisions",
    "render_report",
    "publish_log",
    "review",
    "cost_log",
    "decision_log",
    "source_media_review",
    "final_review",
    "character_qa_report",
    "video_analysis_brief",
    "generation_workflow",
    "shot_contracts",
    "gate_review",
    "prompt_patch",
    "reference_manifest",
    # video-analysis-assets pipeline artifacts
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
    # wechat-article pipeline artifacts
    "article_intake",
    "topic_evaluation",
    "article_research_brief",
    "article_proposal",
    "article_outline",
    "article_draft",
    "fact_check_report",
    "editorial_article",
    "article_visual_plan",
    "wechat_publish_bundle",
    "article_final_review",
    "wechat_draft_record",
    "wechat_publish_preview",
    "wechat_publish_receipt",
    "wechat_publish_report",
    # director + cinematography extension artifacts
    "production_brief",
    "dramatic_breakdown",
    "directorial_concept",
    "department_alignment_plan",
    "scene_state_model",
    "blocking_plan",
    "shot_intent_plan",
    "continuity_contract",
    "storyboard_prompt_package",
    "director_handoff",
    "cinematography_bible",
    "camera_plan",
    "lighting_plan",
    "exposure_color_plan",
    "camera_movement_plan",
    "technical_shot_plan",
    "camera_test_report",
    "cinematography_handoff",
    "casting_reality_contract",
    "character_reality_contract",
    "final_visual_review",
    "material_albedo_contract",
    "production_design_contract",
    "prompt_preflight_report",
    "visual_production_handoff",
    "visual_reality_report",
    # visual-prompt pipeline artifacts
    "visual_prompt_brief",
    "visual_ir",
    "visual_blueprint_draft",
    "visual_design_review",
    "visual_blueprint_final",
    "prompt_draft",
    "prompt_fidelity_review",
    "prompt_revision",
    "visual_prompt_preflight_report",
    "final_prompt_packet",
    "genre_profile",
    "publication_history_check",
    "article_strategy",
    "article_decision_log",
    "research_plan",
    "evidence_ledger",
    "thesis_card",
    "evidence_review_report",
    "content_review_report",
    "publication_artifact",
    "article_event",
    "article_version_log",
    "publication_history_entry",
    "wechat_render_report",
]


def load_schema(name: str) -> dict:
    """Load a JSON schema by artifact name."""
    path = SCHEMA_DIR / f"{name}.schema.json"
    if not path.exists():
        raise FileNotFoundError(f"Schema not found: {path}")
    with open(path) as f:
        return json.load(f)


def validate_artifact(name: str, data: dict[str, Any]) -> None:
    """Validate artifact data against its schema. Raises on failure."""
    schema = load_schema(name)
    jsonschema.validate(instance=data, schema=schema)


def list_schemas() -> list[str]:
    """List all available artifact schema names."""
    return [p.stem.replace(".schema", "") for p in SCHEMA_DIR.glob("*.schema.json")]

# >>> STORY-LAB V2 ARTIFACT REGISTRY >>>
ARTIFACT_NAMES = sorted(set(ARTIFACT_NAMES) | {'story_bible', 'concept_analysis', 'creative_intake', 'story_architecture', 'screenplay_final', 'creative_final_review', 'screenplay_draft', 'delivery_manifest', 'rewrite_report', 'creative_proposal'})
# <<< STORY-LAB V2 ARTIFACT REGISTRY <<<
