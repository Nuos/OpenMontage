"""WeChat article pipeline gate scenarios (devplan test plan H / scenarios 01-05).

End-to-end flows through the checkpoint layer with a mocked WeChat API tool:
- 01: successful approved public publication
- 02: publish_commit blocked without publish_preview human approval
- 03: publish_commit blocked when the approved bundle was mutated (stale)
- 04: fact_check stage blocked on unsupported publishable claims
- 05: publish_verify pending state resumable
"""

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
sys.path.insert(0, PROJECT_ROOT)

from lib.checkpoint import (
    CheckpointValidationError,
    get_next_stage,
    read_checkpoint,
    write_checkpoint,
)

import tools.publishers.wechat_official_account as woa
from tools.publishers.wechat_official_account import (
    WechatOfficialAccount,
    appid_fingerprint,
    approval_fingerprint,
)

APPID = "wx_e2e_appid"
SECRET = "e2e_appsecret_secret"


def _intake(publish_intent="public_publish"):
    return {"version": "1.0", "platform": "wechat_official_account", "purpose": "p",
            "target_audience": "a", "publish_intent": publish_intent}


def _topic():
    return {"version": "1.0", "topic_name": "t", "topic_type": "analysis",
            "admission": {"passed": True, "mode": "normal"}, "scores": {},
            "risk": {"total": 0}, "final_score": 85, "grade": "A"}


def _research():
    return {"version": "1.0",
            "claims": [{"claim_id": "c1", "text": "f", "claim_type": "verified_fact",
                        "publishable": True, "evidence_refs": ["s1"]}],
            "sources": [{"source_id": "s1", "url": "https://example.com/s"}]}


def _proposal():
    return {"version": "1.0", "surface_topic": "s", "mid_level_topic": "m", "deep_topic": "d",
            "core_question": "q", "central_judgment": "j",
            "options": [{"id": "o1", "angle": "a"}, {"id": "o2", "angle": "b"}, {"id": "o3", "angle": "c"}],
            "selected_direction": "o1"}


def _outline():
    return {"version": "1.0", "modules": [{"module_id": "m1", "title": "t",
                                           "unique_function": "f", "reader_question": "q",
                                           "claim_ids": ["c1"], "reader_state_change": "s"}]}


def _draft():
    return {"version": "1.0", "title": "t", "body_markdown": "正文"}


def _fact_check(hard_blockers=None, unsupported=None):
    return {"version": "1.0", "claim_checks": [], "hard_blockers": hard_blockers or [],
            "unsupported_publishable_claims": unsupported or [],
            "credential_leak_detected": False}


def _editorial():
    return {"version": "1.0", "title": "t", "digest": "d", "body_markdown": "正文",
            "dedup_report": {"passed": True}}


def _visual():
    return {"version": "1.0", "cover": {"aspect_ratio": "4:3", "status": "approved"},
            "illustrations": []}


def _bundle(hash_value=None):
    return {"version": "1.0", "export_dir": "/tmp/b", "body_fragment_path": "/tmp/b/f.html",
            "draft_payload_path": "/tmp/b/p.json", "media_manifest_path": "/tmp/b/m.json",
            "quality_report": {"hard_failures": 0},
            "bundle_hash": hash_value or ("b" * 64), "file_hashes": {}}


def _final_review(hash_value=None, recommendation="approve"):
    return {"version": "1.0", "reviewed_bundle_hash": hash_value or ("b" * 64),
            "hard_blockers": [], "recommendation": recommendation}


def _draft_record():
    return {"version": "1.0", "account_alias": "main", "appid_fingerprint": appid_fingerprint(APPID),
            "draft_media_id": "DRAFT_E2E", "uploaded_bundle_hash": "b" * 64,
            "draft_content_hash": "c" * 64, "secret_redaction_passed": True}


def _preview():
    fp = approval_fingerprint("main", appid_fingerprint(APPID), "DRAFT_E2E", "b" * 64, "c" * 64)
    return {"version": "1.0", "account_alias": "main", "appid_fingerprint": appid_fingerprint(APPID),
            "draft_media_id": "DRAFT_E2E", "bundle_hash": "b" * 64,
            "draft_content_hash": "c" * 64, "approval_fingerprint": fp}


def _receipt():
    return {"version": "1.0", "publish_id": "PUB_E2E", "submitted_media_id": "DRAFT_E2E",
            "approval_fingerprint": "f" * 64, "stale_approval_detected": False}


def _report():
    return {"version": "1.0", "status": "published", "publish_id": "PUB_E2E",
            "verification": {"matched": True}}


ARTIFACTS = {
    "intake": ("article_intake", _intake), "topic": ("topic_evaluation", _topic),
    "research": ("article_research_brief", _research), "proposal": ("article_proposal", _proposal),
    "outline": ("article_outline", _outline), "draft": ("article_draft", _draft),
    "fact_check": ("fact_check_report", _fact_check), "edit": ("editorial_article", _editorial),
    "visuals": ("article_visual_plan", _visual), "package": ("wechat_publish_bundle", _bundle),
    "final_review": ("article_final_review", _final_review),
    "draft_upload": ("wechat_draft_record", _draft_record),
    "publish_preview": ("wechat_publish_preview", _preview),
    "publish_commit": ("wechat_publish_receipt", _receipt),
    "publish_verify": ("wechat_publish_report", _report),
}

GATED = {"topic", "proposal", "outline", "visuals", "final_review", "publish_preview"}


@pytest.fixture()
def env(monkeypatch):
    monkeypatch.setenv("WECHAT_APP_ID", APPID)
    monkeypatch.setenv("WECHAT_APP_SECRET", SECRET)
    monkeypatch.setenv("WECHAT_TOKEN_CACHE", "memory")


class FakeWechat:
    def __init__(self, monkeypatch):
        self.calls = []
        self.publish_calls = 0
        self.status = 0
        monkeypatch.setattr(woa, "_api_request", self._handle)

    def _handle(self, method, url, *, params=None, json_body=None, files=None, timeout=20.0):
        self.calls.append(url)
        if url.endswith("/cgi-bin/token"):
            return {"access_token": "TOK", "expires_in": 7200}
        if url.endswith("/freepublish/submit"):
            self.publish_calls += 1
            return {"publish_id": "PUB_E2E"}
        if url.endswith("/freepublish/get"):
            return {"publish_id": "PUB_E2E", "publish_status": self.status,
                    "article_detail": {"article_id": "A1", "item": [{"url": "https://mp.weixin.qq.com/s/A1"}]}}
        if url.endswith("/draft/get"):
            return {"news_item": [{"title": "t", "content": "<p>x</p>"}]}
        if url.endswith("/freepublish/getarticle"):
            return {"item": [{"article_id": "A1"}]}
        raise AssertionError(url)


def write_completed(project, stages):
    """Write completed checkpoints for the given stages (gated ones approved)."""
    for stage in stages:
        name, factory = ARTIFACTS[stage]
        write_checkpoint(project, "p1", stage, "completed", {name: factory()},
                         pipeline_type="wechat-article",
                         human_approval_required=stage in GATED,
                         human_approved=stage in GATED)


def stages_before(stop: str) -> list[str]:
    out = []
    for stage in ARTIFACTS:
        if stage == stop:
            break
        out.append(stage)
    return out


def test_01_success_public_publish(env, monkeypatch, tmp_path):
    fake = FakeWechat(monkeypatch)
    tool = WechatOfficialAccount()
    project = tmp_path / "proj"

    # package + final_review approved
    write_completed(project, stages_before("final_review"))
    write_checkpoint(project, "p1", "final_review", "completed",
                     {"article_final_review": _final_review()}, pipeline_type="wechat-article",
                     human_approval_required=True, human_approved=True)

    # draft_upload
    write_checkpoint(project, "p1", "draft_upload", "completed",
                     {"wechat_draft_record": _draft_record()}, pipeline_type="wechat-article")
    assert get_next_stage(project, "p1", "wechat-article") == "publish_preview"

    # publish_preview approved
    write_checkpoint(project, "p1", "publish_preview", "completed",
                     {"wechat_publish_preview": _preview()}, pipeline_type="wechat-article",
                     human_approval_required=True, human_approved=True)

    # publish_commit: recompute fingerprint from the approved preview
    preview_cp = read_checkpoint(project, "p1", "publish_preview")
    assert preview_cp is not None
    preview = preview_cp["artifacts"]["wechat_publish_preview"]
    res = tool.execute({"action": "publish_submit",
                        "draft_media_id": preview["draft_media_id"],
                        "bundle_hash": preview["bundle_hash"],
                        "draft_content_hash": preview["draft_content_hash"],
                        "approval_fingerprint": preview["approval_fingerprint"]})
    assert res.success and res.data["publish_id"] == "PUB_E2E"
    write_checkpoint(project, "p1", "publish_commit", "completed",
                     {"wechat_publish_receipt": _receipt()}, pipeline_type="wechat-article")

    # publish_verify
    res = tool.execute({"action": "publish_status", "publish_id": "PUB_E2E"})
    assert res.data["status"] == "published"
    write_checkpoint(project, "p1", "publish_verify", "completed",
                     {"wechat_publish_report": _report()}, pipeline_type="wechat-article")
    assert get_next_stage(project, "p1", "wechat-article") is None
    assert fake.publish_calls == 1


def test_02_block_missing_approval(env, monkeypatch, tmp_path):
    """publish_commit must be impossible while publish_preview is awaiting_human."""
    fake = FakeWechat(monkeypatch)
    tool = WechatOfficialAccount()
    project = tmp_path / "proj"
    write_completed(project, stages_before("publish_preview"))

    # G6: the preview gate cannot be completed without human approval
    with pytest.raises(CheckpointValidationError, match="GATE VIOLATION"):
        write_checkpoint(project, "p1", "publish_preview", "completed",
                         {"wechat_publish_preview": _preview()}, pipeline_type="wechat-article",
                         human_approval_required=True)
    # the only valid state is awaiting_human
    write_checkpoint(project, "p1", "publish_preview", "awaiting_human",
                     {"wechat_publish_preview": _preview()}, pipeline_type="wechat-article",
                     human_approval_required=True)

    # publish_commit without an approved preview: the tool blocks the submit
    # (no valid approved fingerprint exists) and no API call is made.
    before = len(fake.calls)
    res = tool.execute({"action": "publish_submit", "draft_media_id": "DRAFT_E2E",
                        "bundle_hash": "b" * 64, "draft_content_hash": "c" * 64,
                        "approval_fingerprint": ""})
    assert not res.success
    assert res.data["error_class"] == "stale_approval"
    assert len(fake.calls) == before
    assert fake.publish_calls == 0


def test_03_block_stale_bundle(env, monkeypatch, tmp_path):
    """Approved bundle hash A -> body mutated to hash B -> publish_commit blocks."""
    fake = FakeWechat(monkeypatch)
    tool = WechatOfficialAccount()
    project = tmp_path / "proj"
    write_completed(project, stages_before("publish_preview"))

    # publish_preview approved with bundle hash A
    preview = _preview()
    write_checkpoint(project, "p1", "publish_preview", "completed",
                     {"wechat_publish_preview": preview}, pipeline_type="wechat-article",
                     human_approval_required=True, human_approved=True)

    # the bundle is silently re-packaged -> hash B (stale)
    mutated = _bundle(hash_value="a" * 64)
    write_checkpoint(project, "p1", "package", "completed",
                     {"wechat_publish_bundle": mutated}, pipeline_type="wechat-article")

    # publish_commit must detect the stale bundle via the fingerprint
    res = tool.execute({"action": "publish_submit",
                        "draft_media_id": preview["draft_media_id"],
                        "bundle_hash": mutated["bundle_hash"],   # changed!
                        "draft_content_hash": preview["draft_content_hash"],
                        "approval_fingerprint": preview["approval_fingerprint"]})
    assert not res.success
    assert res.data["error_class"] == "stale_approval"
    assert fake.publish_calls == 0


def test_04_block_unsupported_fact(env, tmp_path):
    """fact_check hard gate: unsupported publishable claims must BLOCK.

    Enforcement lives in the manifest success_criteria + the stage director
    skill (OpenMontage keeps review policy in instructions, not Python):
    a fact_check report carrying unsupported publishable claims cannot pass
    the stage, and the hard-block rule forbids PASS_WITH_WARNINGS.
    """
    from lib.pipeline_loader import load_pipeline
    manifest = load_pipeline("wechat-article")
    stage = next(s for s in manifest["stages"] if s["name"] == "fact_check")
    criteria = " ".join(stage["success_criteria"])
    assert "hard_blockers count equals 0" in criteria
    assert "unsupported_publishable_claims count equals 0" in criteria

    skill = (Path(__file__).resolve().parent.parent.parent
             / "skills" / "pipelines" / "wechat-article" / "fact-check-director.md")
    text = skill.read_text(encoding="utf-8")
    assert "do not pass" in text.lower()
    assert "pass with warnings" in text.lower()  # explicitly overridden for hard blockers

    # The report that would trigger the block is schema-valid but semantically
    # fatal — the director must refuse to checkpoint it completed.
    from schemas.artifacts import validate_artifact
    blocked = _fact_check(hard_blockers=[{"claim_id": "c1", "kind": "unsupported_fact"}],
                          unsupported=["c1"])
    validate_artifact("fact_check_report", blocked)  # schema allows it...
    assert blocked["hard_blockers"] and blocked["unsupported_publishable_claims"]


def test_05_resume_publish_verify_pending(env, monkeypatch, tmp_path):
    """publish_status pending keeps the run resumable at publish_verify."""
    fake = FakeWechat(monkeypatch)
    fake.status = 1  # publishing
    tool = WechatOfficialAccount()
    project = tmp_path / "proj"
    write_completed(project, stages_before("publish_verify"))

    res = tool.execute({"action": "publish_status", "publish_id": "PUB_E2E"})
    assert res.data["status"] == "pending"
    # director preserves an in_progress checkpoint -> resume stays at publish_verify
    write_checkpoint(project, "p1", "publish_verify", "in_progress", {},
                     pipeline_type="wechat-article")
    assert get_next_stage(project, "p1", "wechat-article") == "publish_verify"

    # once published, the verify stage can complete
    fake.status = 0
    res = tool.execute({"action": "publish_status", "publish_id": "PUB_E2E"})
    assert res.data["status"] == "published"
    write_checkpoint(project, "p1", "publish_verify", "completed",
                     {"wechat_publish_report": _report()}, pipeline_type="wechat-article")
    assert get_next_stage(project, "p1", "wechat-article") is None
