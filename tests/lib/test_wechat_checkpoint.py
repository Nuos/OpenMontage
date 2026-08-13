"""Checkpoint integration tests for the wechat-article pipeline (devplan test plan C).

Verifies the pipeline-aware canonical artifact map, stage validation, gate
enforcement, resume behaviour, and that the legacy video pipeline is untouched.
"""

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
sys.path.insert(0, PROJECT_ROOT)

from lib.checkpoint import (
    CheckpointValidationError,
    PIPELINE_CANONICAL_STAGE_ARTIFACTS,
    get_completed_stages,
    get_next_stage,
    read_checkpoint,
    write_checkpoint,
)


def intake() -> dict:
    return {
        "version": "1.0", "platform": "wechat_official_account",
        "purpose": "测试", "target_audience": "读者",
        "publish_intent": "local_package",
    }


def topic_eval() -> dict:
    return {
        "version": "1.0", "topic_name": "t", "topic_type": "analysis",
        "admission": {"passed": True, "mode": "normal"},
        "scores": {}, "risk": {"total": 0}, "final_score": 85, "grade": "A",
    }


def research_brief() -> dict:
    return {
        "version": "1.0", "claims": [], "sources": [],
    }


def proposal() -> dict:
    return {
        "version": "1.0", "surface_topic": "s", "mid_level_topic": "m",
        "deep_topic": "d", "core_question": "q", "central_judgment": "j",
        "options": [{"id": "o1", "angle": "a"}, {"id": "o2", "angle": "b"}, {"id": "o3", "angle": "c"}],
        "selected_direction": "o1",
    }


def outline() -> dict:
    return {
        "version": "1.0",
        "modules": [{
            "module_id": "m1", "title": "t", "unique_function": "f",
            "reader_question": "q", "claim_ids": [], "reader_state_change": "s",
        }],
    }


def draft() -> dict:
    return {"version": "1.0", "title": "t", "body_markdown": "正文"}


def fact_check() -> dict:
    return {
        "version": "1.0", "claim_checks": [], "hard_blockers": [],
        "unsupported_publishable_claims": [], "credential_leak_detected": False,
    }


def editorial() -> dict:
    return {
        "version": "1.0", "title": "t", "digest": "d", "body_markdown": "正文",
        "dedup_report": {"passed": True},
    }


def visual_plan() -> dict:
    return {
        "version": "1.0",
        "cover": {"aspect_ratio": "4:3", "status": "concept"},
        "illustrations": [],
    }


def bundle() -> dict:
    return {
        "version": "1.0", "export_dir": "/tmp/b", "body_fragment_path": "/tmp/b/f.html",
        "draft_payload_path": "/tmp/b/p.json", "media_manifest_path": "/tmp/b/m.json",
        "quality_report": {"hard_failures": 0},
        "bundle_hash": "b" * 64, "file_hashes": {},
    }


def final_review() -> dict:
    return {
        "version": "1.0", "reviewed_bundle_hash": "b" * 64,
        "hard_blockers": [], "recommendation": "approve",
    }


def draft_record() -> dict:
    return {
        "version": "1.0", "account_alias": "main", "appid_fingerprint": "abc123",
        "draft_media_id": "D1", "uploaded_bundle_hash": "b" * 64,
        "draft_content_hash": "c" * 64, "secret_redaction_passed": True,
    }


def publish_preview() -> dict:
    return {
        "version": "1.0", "account_alias": "main", "draft_media_id": "D1",
        "bundle_hash": "b" * 64, "draft_content_hash": "c" * 64,
        "approval_fingerprint": "f" * 64,
    }


def publish_receipt() -> dict:
    return {
        "version": "1.0", "publish_id": "P1", "submitted_media_id": "D1",
        "approval_fingerprint": "f" * 64, "stale_approval_detected": False,
    }


def publish_report() -> dict:
    return {
        "version": "1.0", "status": "published", "publish_id": "P1",
        "verification": {"matched": True},
    }


ARTIFACTS = {
    "intake": ("article_intake", intake),
    "topic": ("topic_evaluation", topic_eval),
    "research": ("article_research_brief", research_brief),
    "proposal": ("article_proposal", proposal),
    "outline": ("article_outline", outline),
    "draft": ("article_draft", draft),
    "fact_check": ("fact_check_report", fact_check),
    "edit": ("editorial_article", editorial),
    "visuals": ("article_visual_plan", visual_plan),
    "package": ("wechat_publish_bundle", bundle),
    "final_review": ("article_final_review", final_review),
    "draft_upload": ("wechat_draft_record", draft_record),
    "publish_preview": ("wechat_publish_preview", publish_preview),
    "publish_commit": ("wechat_publish_receipt", publish_receipt),
    "publish_verify": ("wechat_publish_report", publish_report),
}

GATED = {"topic", "proposal", "outline", "visuals", "final_review", "publish_preview"}


def write_stage(pipeline_dir, project_id, stage, *, approved=False, status="completed"):
    name, factory = ARTIFACTS[stage]
    return write_checkpoint(
        pipeline_dir, project_id, stage, status,
        {name: factory()},
        pipeline_type="wechat-article",
        human_approval_required=stage in GATED,
        human_approved=approved,
    )


def test_pipeline_aware_canonical_map():
    assert PIPELINE_CANONICAL_STAGE_ARTIFACTS["wechat-article"]["research"] == "article_research_brief"
    assert PIPELINE_CANONICAL_STAGE_ARTIFACTS["wechat-article"]["proposal"] == "article_proposal"
    assert PIPELINE_CANONICAL_STAGE_ARTIFACTS["wechat-article"]["edit"] == "editorial_article"
    assert PIPELINE_CANONICAL_STAGE_ARTIFACTS["wechat-article"]["publish_verify"] == "wechat_publish_report"


def test_video_pipeline_keeps_legacy_canonical_artifacts():
    """The generic map still resolves research/proposal/edit for video pipelines."""
    from lib.checkpoint import CANONICAL_STAGE_ARTIFACTS
    assert CANONICAL_STAGE_ARTIFACTS["research"] == "research_brief"
    assert CANONICAL_STAGE_ARTIFACTS["proposal"] == "proposal_packet"
    assert CANONICAL_STAGE_ARTIFACTS["edit"] == "edit_decisions"


def test_video_checkpoint_unaffected(tmp_path):
    """Video pipelines must still require the legacy research_brief artifact."""
    from lib.checkpoint import _validate_artifacts_for_stage
    with pytest.raises(CheckpointValidationError, match="research_brief"):
        _validate_artifacts_for_stage(
            "research", "completed",
            {"article_research_brief": research_brief()},  # wrong artifact for video
            pipeline_type="animated-explainer",
        )
    # and the same stage in wechat-article requires the article artifact
    with pytest.raises(CheckpointValidationError, match="article_research_brief"):
        _validate_artifacts_for_stage(
            "research", "completed",
            {"research_brief": {"version": "1.0", "claims": [], "sources": []}},
            pipeline_type="wechat-article",
        )
    # no pipeline_type -> generic map applies (back-compat)
    with pytest.raises(CheckpointValidationError, match="research_brief"):
        _validate_artifacts_for_stage("research", "completed", {})


def test_gated_stage_blocks_completed_without_approval(tmp_path):
    with pytest.raises(CheckpointValidationError, match="GATE VIOLATION"):
        write_stage(tmp_path, "p", "topic", status="completed")


def test_awaiting_human_then_approval(tmp_path):
    write_stage(tmp_path, "p", "topic", status="awaiting_human")
    cp = read_checkpoint(tmp_path, "p", "topic")
    assert cp["status"] == "awaiting_human"
    assert cp["human_approved"] is False
    write_stage(tmp_path, "p", "topic", approved=True)
    cp = read_checkpoint(tmp_path, "p", "topic")
    assert cp["status"] == "completed"
    assert cp["human_approved"] is True


def test_history_preserved_on_gate_transition(tmp_path):
    write_stage(tmp_path, "p", "topic", status="awaiting_human")
    write_stage(tmp_path, "p", "topic", approved=True)
    history = list((tmp_path / "p" / "history").glob("checkpoint_topic_*.json"))
    assert len(history) == 1


def test_wrong_canonical_artifact_rejected(tmp_path):
    with pytest.raises(CheckpointValidationError, match="article_research_brief"):
        write_checkpoint(
            tmp_path, "p", "research", "completed",
            {"research_brief": {"version": "1.0", "claims": [], "sources": []}},
            pipeline_type="wechat-article",
        )


def test_unknown_stage_rejected(tmp_path):
    with pytest.raises(ValueError, match="Invalid stage"):
        write_checkpoint(
            tmp_path, "p", "not_a_stage", "completed", {},
            pipeline_type="wechat-article",
        )


def test_resume_from_fact_check(tmp_path):
    for stage in ["intake", "topic", "research", "proposal", "outline", "draft"]:
        if stage in GATED:
            write_stage(tmp_path, "p", stage, approved=True)
        else:
            write_stage(tmp_path, "p", stage)
    assert get_next_stage(tmp_path, "p", "wechat-article") == "fact_check"


def test_resume_from_publish_verify_pending(tmp_path):
    for stage in ["intake", "topic", "research", "proposal", "outline", "draft",
                  "fact_check", "edit", "visuals", "package", "final_review",
                  "draft_upload", "publish_preview", "publish_commit"]:
        if stage in GATED:
            write_stage(tmp_path, "p", stage, approved=True)
        else:
            write_stage(tmp_path, "p", stage)
    # pending publish_verify keeps the run resumable at publish_verify
    write_checkpoint(
        tmp_path, "p", "publish_verify", "in_progress", {},
        pipeline_type="wechat-article",
    )
    assert get_next_stage(tmp_path, "p", "wechat-article") == "publish_verify"
    assert get_completed_stages(tmp_path, "p", "wechat-article")[-1] == "publish_commit"


def test_completed_stages_ordered_by_manifest(tmp_path):
    write_stage(tmp_path, "p", "intake")
    write_stage(tmp_path, "p", "draft")
    completed = get_completed_stages(tmp_path, "p", "wechat-article")
    assert completed == ["intake", "draft"]


def test_decision_log_merge_via_checkpoint(tmp_path):
    from lib.checkpoint import _decision_log_path
    decision = {
        "decision_id": "d-001",
        "stage": "topic",
        "category": "concept_selection",
        "subject": "selected topic and angle",
        "options_considered": [
            {"option_id": "option-a", "label": "Option A", "score": 0.8, "reason": "fits positioning"},
            {"option_id": "option-b", "label": "Option B", "score": 0.5, "reason": "weaker fit"},
        ],
        "selected": "option-a",
        "reason": "best fit for account positioning",
    }
    write_checkpoint(
        tmp_path, "p", "topic", "awaiting_human",
        {"topic_evaluation": topic_eval(),
         "decision_log": {"version": "1.0", "project_id": "p", "decisions": [decision]}},
        pipeline_type="wechat-article", human_approval_required=True,
    )
    log = json.loads(_decision_log_path(tmp_path, "p").read_text())
    assert log["decisions"][0]["decision_id"] == "d-001"
    assert log["decisions"][0]["category"] == "concept_selection"
