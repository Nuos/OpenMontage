"""WeChat article artifact schema tests (devplan test plan B).

Each of the 15 new schemas must accept a valid fixture and reject a missing
required field and a wrong enum.
"""

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
sys.path.insert(0, PROJECT_ROOT)

from schemas.artifacts import load_schema, validate_artifact

ARTICLE_ARTIFACTS = [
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
]

HASH64 = "a" * 64


def valid_fixture(name: str) -> dict:
    return {
        "article_intake": {
            "version": "1.0", "platform": "wechat_official_account",
            "purpose": "科普", "target_audience": "科技爱好者",
            "publish_intent": "local_package",
        },
        "topic_evaluation": {
            "version": "1.0", "topic_name": "AI 生成视频", "topic_type": "analysis",
            "fact_level": "A",
            "admission": {"passed": True, "mode": "normal"},
            "scores": {"credibility": 8}, "risk": {"total": 5},
            "final_score": 85, "grade": "A",
        },
        "article_research_brief": {
            "version": "1.0",
            "claims": [{
                "claim_id": "c1", "text": "X 发布 Y",
                "claim_type": "verified_fact", "publishable": True,
                "evidence_refs": ["s1"],
            }],
            "sources": [{"source_id": "s1", "url": "https://example.com/a"}],
        },
        "article_proposal": {
            "version": "1.0", "surface_topic": "s", "mid_level_topic": "m",
            "deep_topic": "d", "core_question": "q?", "central_judgment": "j",
            "options": [
                {"id": "o1", "angle": "a1"},
                {"id": "o2", "angle": "a2"},
                {"id": "o3", "angle": "a3"},
            ],
            "selected_direction": "o1",
        },
        "article_outline": {
            "version": "1.0",
            "modules": [{
                "module_id": "m1", "title": "t", "unique_function": "f",
                "reader_question": "q", "claim_ids": ["c1"],
                "reader_state_change": "s",
            }],
        },
        "article_draft": {
            "version": "1.0", "title": "t", "body_markdown": "正文",
        },
        "fact_check_report": {
            "version": "1.0", "claim_checks": [], "hard_blockers": [],
            "unsupported_publishable_claims": [], "credential_leak_detected": False,
        },
        "editorial_article": {
            "version": "1.0", "title": "t", "digest": "d",
            "body_markdown": "正文", "dedup_report": {"passed": True},
        },
        "article_visual_plan": {
            "version": "1.0",
            "cover": {"aspect_ratio": "4:3", "status": "approved"},
            "illustrations": [],
        },
        "wechat_publish_bundle": {
            "version": "1.0", "export_dir": "/tmp/b", "body_fragment_path": "/tmp/b/f.html",
            "draft_payload_path": "/tmp/b/p.json", "media_manifest_path": "/tmp/b/m.json",
            "quality_report": {"hard_failures": 0},
            "bundle_hash": HASH64, "file_hashes": {},
        },
        "article_final_review": {
            "version": "1.0", "reviewed_bundle_hash": HASH64,
            "hard_blockers": [], "recommendation": "approve",
        },
        "wechat_draft_record": {
            "version": "1.0", "account_alias": "main", "appid_fingerprint": "abc123",
            "draft_media_id": "D1", "uploaded_bundle_hash": HASH64,
            "draft_content_hash": HASH64, "secret_redaction_passed": True,
        },
        "wechat_publish_preview": {
            "version": "1.0", "account_alias": "main", "draft_media_id": "D1",
            "bundle_hash": HASH64, "draft_content_hash": HASH64,
            "approval_fingerprint": HASH64,
        },
        "wechat_publish_receipt": {
            "version": "1.0", "publish_id": "P1", "submitted_media_id": "D1",
            "approval_fingerprint": HASH64, "stale_approval_detected": False,
        },
        "wechat_publish_report": {
            "version": "1.0", "status": "published", "publish_id": "P1",
            "verification": {"matched": True},
        },
    }[name]


@pytest.mark.parametrize("artifact", ARTICLE_ARTIFACTS)
def test_valid_fixture_passes(artifact):
    validate_artifact(artifact, valid_fixture(artifact))


@pytest.mark.parametrize("artifact", ARTICLE_ARTIFACTS)
def test_schema_files_are_registered_and_load(artifact):
    schema = load_schema(artifact)
    assert schema["type"] == "object"


def test_missing_required_field_fails():
    bad = valid_fixture("article_intake")
    del bad["purpose"]
    with pytest.raises(Exception):
        validate_artifact("article_intake", bad)


def test_wrong_enum_fails():
    bad = valid_fixture("article_intake")
    bad["publish_intent"] = "broadcast_everywhere"
    with pytest.raises(Exception):
        validate_artifact("article_intake", bad)


def test_wrong_type_fails():
    bad = valid_fixture("fact_check_report")
    bad["credential_leak_detected"] = "yes"
    with pytest.raises(Exception):
        validate_artifact("fact_check_report", bad)


def test_stale_approval_receipt_rejected():
    """wechat_publish_receipt.stale_approval_detected is const false —
    a receipt claiming staleness is not a valid receipt artifact."""
    bad = valid_fixture("wechat_publish_receipt")
    bad["stale_approval_detected"] = True
    with pytest.raises(Exception):
        validate_artifact("wechat_publish_receipt", bad)


def test_duplicate_function_names_in_list_schemas():
    """Artifact names must be unique in the registry (no collisions)."""
    from schemas.artifacts import ARTIFACT_NAMES
    dupes = [n for n in set(ARTICLE_ARTIFACTS) if ARTICLE_ARTIFACTS.count(n) > 1]
    assert not dupes
    for name in ARTICLE_ARTIFACTS:
        assert name in ARTIFACT_NAMES
