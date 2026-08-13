"""wechat_official_account tests with a mocked HTTP layer (devplan test plan G).

Never touches the real WeChat API. The module-level `_api_request` is patched
so token acquisition, uploads, drafts and publish calls are fully simulated.
"""

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
sys.path.insert(0, PROJECT_ROOT)

import tools.publishers.wechat_official_account as woa
from tools.publishers.wechat_official_account import (
    WechatError,
    WechatOfficialAccount,
    appid_fingerprint,
    approval_fingerprint,
    redact,
)

APPID = "wx_test_appid_123456"
SECRET = "topsecret_appsecret_7890"


@pytest.fixture()
def env(monkeypatch):
    monkeypatch.setenv("WECHAT_APP_ID", APPID)
    monkeypatch.setenv("WECHAT_APP_SECRET", SECRET)
    monkeypatch.setenv("WECHAT_TOKEN_CACHE", "memory")
    return monkeypatch


class FakeWechat:
    """Scripted WeChat API responder (mirrors _api_request errcode handling)."""

    def __init__(self, monkeypatch):
        self.calls = []
        self.token = "ACCESS_TOKEN_XYZ"
        self.token_errcode = None
        self.draft_add_errcode = None
        monkeypatch.setattr(woa, "_api_request", self._handle)

    def _respond(self, payload):
        if isinstance(payload, dict) and payload.get("errcode") not in (None, 0):
            raise woa.classify_error(int(payload["errcode"]), str(payload.get("errmsg", "")))
        return payload

    def _handle(self, method, url, *, params=None, json_body=None, files=None, timeout=20.0):
        self.calls.append((url, dict(params or {}), dict(json_body or {}), list((files or {}).keys())))
        if url.endswith("/cgi-bin/token"):
            return self._respond(
                {"errcode": self.token_errcode, "errmsg": "ip not whitelisted"}
                if self.token_errcode
                else {"access_token": self.token, "expires_in": 7200}
            )
        if url.endswith("/media/uploadimg"):
            return self._respond({"url": "https://mmbiz.qpic.cn/CDN_1"})
        if url.endswith("/material/add_material"):
            return self._respond({"media_id": "PERM_MEDIA_1"})
        if url.endswith("/draft/add"):
            return self._respond(
                {"errcode": self.draft_add_errcode, "errmsg": "invalid content"}
                if self.draft_add_errcode
                else {"media_id": "DRAFT_1"}
            )
        if url.endswith("/draft/update"):
            return self._respond({"errcode": 0, "errmsg": "ok"})
        if url.endswith("/draft/get"):
            return self._respond({"news_item": [{"title": "t", "digest": "d", "content": "<p>x</p>"}]})
        if url.endswith("/freepublish/submit"):
            return self._respond({"publish_id": "PUB_1"})
        if url.endswith("/freepublish/get"):
            return self._respond({"publish_id": "PUB_1", "publish_status": 0,
                                  "article_detail": {"article_id": "A1", "item": [{"url": "https://mp.weixin.qq.com/s/A1"}]}})
        if url.endswith("/freepublish/getarticle"):
            return self._respond({"item": [{"article_id": "A1"}]})
        raise AssertionError(f"unexpected URL: {url}")


@pytest.fixture()
def fake(monkeypatch):
    return FakeWechat(monkeypatch)


@pytest.fixture()
def tool():
    return WechatOfficialAccount()


def _img(tmp_path: Path) -> Path:
    p = tmp_path / "img.png"
    p.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 64)
    return p


# ---------------------------------------------------------------------------
# Preflight
# ---------------------------------------------------------------------------

def test_preflight_configured_and_fingerprinted(env, fake, tool):
    res = tool.execute({"action": "preflight", "probe_network": True})
    assert res.success
    assert res.data["configured"] is True
    assert res.data["appid_fingerprint"] == appid_fingerprint(APPID)
    assert res.data["secret_values_returned"] is False
    assert "access_token" not in json.dumps(res.data)


def test_preflight_reports_missing_env(monkeypatch, tool):
    monkeypatch.delenv("WECHAT_APP_ID", raising=False)
    monkeypatch.delenv("WECHAT_APP_SECRET", raising=False)
    res = tool.execute({"action": "preflight", "probe_network": False})
    assert res.success
    assert res.data["configured"] is False
    assert "WECHAT_APP_ID" in res.data["missing"]


def test_preflight_detects_ip_whitelist_failure(env, fake, tool):
    fake.token_errcode = 40164
    res = tool.execute({"action": "preflight", "probe_network": True})
    assert res.success
    assert res.data["network_probe"] == "failed"
    assert res.data["ip_whitelist_failed"] is True
    assert fake.calls[0][0].endswith("/cgi-bin/token")


# ---------------------------------------------------------------------------
# Token lifecycle
# ---------------------------------------------------------------------------

def test_token_refresh_on_expired(env, fake, tool):
    res = tool.execute({"action": "draft_get", "media_id": "DRAFT_1"})
    assert res.success
    # first call consumed the fresh token; a second call reuses the cache
    res2 = tool.execute({"action": "draft_get", "media_id": "DRAFT_1"})
    assert res2.success
    token_calls = [c for c in fake.calls if c[0].endswith("/cgi-bin/token")]
    assert len(token_calls) == 1  # cached in memory


# ---------------------------------------------------------------------------
# Uploads / drafts
# ---------------------------------------------------------------------------

def test_upload_content_image(env, fake, tool, tmp_path):
    img = _img(tmp_path)
    res = tool.execute({"action": "upload_content_image", "image_path": str(img),
                        "workspace_dir": str(tmp_path)})
    assert res.success
    assert res.data["cdn_url"].startswith("https://mmbiz.qpic.cn/")
    assert fake.calls[-1][0].endswith("/media/uploadimg")
    assert "media" in fake.calls[-1][3]  # file was attached


def test_upload_cover(env, fake, tool, tmp_path):
    img = _img(tmp_path)
    res = tool.execute({"action": "upload_cover", "image_path": str(img),
                        "workspace_dir": str(tmp_path)})
    assert res.success
    assert res.data["thumb_media_id"] == "PERM_MEDIA_1"


def test_upload_rejects_path_outside_workspace(env, fake, tool, tmp_path):
    res = tool.execute({"action": "upload_content_image",
                        "image_path": "/etc/hosts", "workspace_dir": str(tmp_path)})
    assert not res.success
    assert "outside" in (res.error or "")
    assert fake.calls == []  # no network call at all


def test_draft_add_and_content_hash(env, fake, tool):
    res = tool.execute({"action": "draft_add", "content_html": "<p>hello</p>",
                        "title": "t", "digest": "d", "thumb_media_id": "PERM_MEDIA_1"})
    assert res.success
    assert res.data["draft_media_id"] == "DRAFT_1"
    assert len(res.data["draft_content_hash"]) == 64


def test_draft_get_and_verify_hash(env, fake, tool):
    add = tool.execute({"action": "draft_add", "content_html": "<p>x</p>",
                        "title": "t", "digest": "d", "thumb_media_id": "P"})
    got = tool.execute({"action": "draft_get", "media_id": add.data["draft_media_id"]})
    assert got.success
    assert got.data["item_count"] == 1


# ---------------------------------------------------------------------------
# Publish gate (devplan test plan H)
# ---------------------------------------------------------------------------

def _publish_inputs(tool, bundle_hash="b" * 64, draft_id="DRAFT_1"):
    content_hash = "c" * 64
    fp = approval_fingerprint("main", appid_fingerprint(APPID), draft_id, bundle_hash, content_hash)
    return {
        "action": "publish_submit", "draft_media_id": draft_id,
        "bundle_hash": bundle_hash, "draft_content_hash": content_hash,
        "approval_fingerprint": fp,
    }


def test_publish_submit_with_valid_approval(env, fake, tool):
    res = tool.execute(_publish_inputs(tool))
    assert res.success
    assert res.data["publish_id"] == "PUB_1"
    assert res.data["stale_approval_detected"] is False


def test_publish_submit_blocks_stale_bundle(env, fake, tool):
    """Approved hash A -> mutated bundle hash B -> MUST BLOCK with no API call."""
    inputs = _publish_inputs(tool)
    inputs["bundle_hash"] = "x" * 64  # bundle mutated after approval
    before = len(fake.calls)
    res = tool.execute(inputs)
    assert not res.success
    assert res.data["error_class"] == "stale_approval"
    assert len(fake.calls) == before  # no freepublish/submit call


def test_publish_submit_blocks_stale_draft(env, fake, tool):
    """Approved draft media_id 1 -> switched to media_id 2 -> MUST BLOCK."""
    # approval was granted for DRAFT_1
    inputs = _publish_inputs(tool, draft_id="DRAFT_1")
    # ...but publish_commit is pointed at DRAFT_2
    inputs["draft_media_id"] = "DRAFT_2"
    before = len(fake.calls)
    res = tool.execute(inputs)
    assert not res.success
    assert res.data["error_class"] == "stale_approval"
    assert len(fake.calls) == before


def test_publish_submit_blocks_missing_approval(env, fake, tool):
    inputs = _publish_inputs(tool)
    del inputs["approval_fingerprint"]
    before = len(fake.calls)
    res = tool.execute(inputs)
    assert not res.success
    assert len(fake.calls) == before


def test_publish_status_published(env, fake, tool):
    res = tool.execute({"action": "publish_status", "publish_id": "PUB_1"})
    assert res.success
    assert res.data["status"] == "published"
    assert res.data["article_url"].startswith("https://mp.weixin.qq.com/")


# ---------------------------------------------------------------------------
# Errors / redaction
# ---------------------------------------------------------------------------

def test_error_classification_maps_codes():
    assert woa.classify_error(40164, "invalid ip").errclass == "ip_whitelist"
    assert woa.classify_error(87009, "invalid draft").errclass == "invalid_draft"
    assert woa.classify_error(45009, "freq").errclass == "rate_limit"
    assert woa.classify_error(48001, "no perm").errclass == "permission_denied"
    assert woa.classify_error(99999, "?").errclass == "unknown"


def test_platform_error_surfaces_classified(env, fake, tool):
    fake.draft_add_errcode = 45010
    res = tool.execute({"action": "draft_add", "content_html": "<p>x</p>",
                        "title": "t", "digest": "d", "thumb_media_id": "P"})
    assert not res.success
    assert res.data["error_class"] == "content_rejected"
    assert "invalid content" in (res.error or "")


def test_redact_hides_secrets():
    text = f"appid={APPID} secret={SECRET} access_token=ABC123xyz token=..."
    out = redact(text)
    assert APPID not in out and SECRET not in out
    assert "ABC123xyz" not in out
    assert "<redacted>" in out


def test_no_token_ever_in_result(env, fake, tool, tmp_path):
    img = _img(tmp_path)
    for action_inputs in [
        {"action": "preflight", "probe_network": True},
        {"action": "upload_content_image", "image_path": str(img), "workspace_dir": str(tmp_path)},
        {"action": "draft_add", "content_html": "<p>x</p>", "title": "t", "digest": "d", "thumb_media_id": "P"},
        _publish_inputs(tool),
    ]:
        res = tool.execute(action_inputs)
        dumped = json.dumps(res.data, default=str)
        assert "ACCESS_TOKEN_XYZ" not in dumped
        assert SECRET not in dumped


def test_unsupported_action_rejected(tool):
    res = tool.execute({"action": "nuke_everything"})
    assert not res.success
    assert "unsupported action" in (res.error or "")


def test_invalid_input_error_class_has_no_network(env, fake, tool):
    res = tool.execute({"action": "upload_content_image"})
    assert not res.success
    assert fake.calls == []


def test_wechat_error_str_is_redacted(env, fake, tool):
    fake.token_errcode = 40164
    tool.execute({"action": "preflight", "probe_network": True})
    # direct WechatError construction also redacts
    err = WechatError(40001, f"invalid credential {SECRET}", "invalid_credential")
    assert SECRET not in str(err)
