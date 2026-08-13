"""OpenMontage WeChat Official Account publisher.

The `wechat_official_account` tool is the deterministic execution layer for the
final four stages of the `wechat-article` pipeline (draft_upload,
publish_preview, publish_commit, publish_verify). The wechat-publish-director
skill is the instruction layer; this tool never decides — it executes one
action per call so checkpoints can locate failures and retries stay bounded.

Security contract (devplan docs 05/06):
- Credentials come only from environment variables (WECHAT_APP_ID,
  WECHAT_APP_SECRET). They never enter artifacts, checkpoints or this tool's
  return data.
- Access tokens are cached under ~/.cache/openmontage/wechat/<alias>/ with
  0600 permissions and refreshed before expiry; the raw token never appears in
  ToolResult data (only cache-use booleans + expiry buckets).
- `publish_submit` is guarded: it recomputes the approval fingerprint and
  blocks (without any API call) when the approval, bundle hash or draft media
  id no longer match the approved publish_preview.
- Local image paths must resolve inside an allowed workspace root (SSRF/file
  boundary). Remote URLs are never fetched by this tool.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

import requests

from tools.base_tool import (
    BaseTool,
    Determinism,
    ExecutionMode,
    ResourceProfile,
    RetryPolicy,
    ResumeSupport,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolTier,
)

ACTION_SET = {
    "preflight",
    "upload_content_image",
    "upload_cover",
    "draft_add",
    "draft_update",
    "draft_get",
    "publish_submit",
    "publish_status",
    "published_get",
}

DEFAULT_ENV_APPID = "WECHAT_APP_ID"
DEFAULT_ENV_APPSECRET = "WECHAT_APP_SECRET"

# Retry-unsafe actions: a client timeout may have succeeded server-side
# (duplicate side effects). Only a definitive auth failure triggers a single
# token-refresh retry for these.
_RETRY_UNSAFE_ACTIONS = {"draft_add", "draft_update", "publish_submit"}

# WeChat errcode catalog (mapped to stable classes; not exhaustive by design).
ERRCODE_CLASSES = {
    40001: "invalid_credential",      # invalid/expired access token
    40002: "invalid_credential",      # wrong grant_type
    40013: "invalid_credential",      # invalid appid
    40125: "invalid_credential",      # invalid appsecret
    40164: "ip_whitelist",            # caller IP not whitelisted
    41001: "invalid_credential",      # missing access_token
    42001: "invalid_credential",      # access_token expired
    45009: "rate_limit",              # api freq out of limit
    48001: "permission_denied",       # api not authorized for this account
    87009: "invalid_draft",           # invalid draft media_id
    45010: "content_rejected",        # content too long / invalid
    87014: "content_rejected",        # content contains illegal content
    53010: "permission_denied",       # appid/secret mismatch for this api
}

_REDACT_PATTERNS = [
    re.compile(r"(?i)(access_token[=:\s])([A-Za-z0-9_\-\.]{8,})"),
    re.compile(r"(?i)(secret[=:\s])([A-Za-z0-9_\-\.]{8,})"),
    re.compile(r"(?i)(appsecret[=:\s])([A-Za-z0-9_\-\.]{8,})"),
    re.compile(r"(?i)(appid[=:\s])([A-Za-z0-9_\-]{8,})"),
]


def appid_fingerprint(appid: str) -> str:
    """Short, non-reversible account identity for audit trails."""
    return hashlib.sha256(appid.encode("utf-8")).hexdigest()[:12]


def approval_fingerprint(
    account_alias: str,
    appid_fp: str,
    draft_media_id: str,
    bundle_hash: str,
    draft_content_hash: str,
) -> str:
    """Approval fingerprint binding (devplan doc 04 — gate hash binding)."""
    payload = "".join(
        [account_alias, appid_fp, draft_media_id, bundle_hash, draft_content_hash]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def redact(text: str) -> str:
    """Redact WeChat secrets from a log/error/response string."""
    out = text
    for key in ("WECHAT_APP_ID", "WECHAT_APP_SECRET"):
        value = os.getenv(key)
        if value:
            out = out.replace(value, f"<redacted:{key}>")
    for pattern in _REDACT_PATTERNS:
        out = pattern.sub(r"\1<redacted>", out)
    return out


class WechatError(Exception):
    """Classified WeChat API error. `detail` is already redacted."""

    def __init__(self, errcode: int, errmsg: str, errclass: str) -> None:
        super().__init__(f"[{errclass}] errcode={errcode}: {redact(errmsg)}")
        self.errcode = errcode
        self.errmsg = redact(errmsg)
        self.errclass = errclass


def classify_error(errcode: int, errmsg: str) -> WechatError:
    return WechatError(errcode, errmsg, ERRCODE_CLASSES.get(errcode, "unknown"))


def _api_request(
    method: str,
    url: str,
    *,
    params: Optional[dict] = None,
    json_body: Optional[dict] = None,
    files: Optional[dict] = None,
    timeout: float = 20.0,
) -> dict[str, Any]:
    """Raw WeChat API call. Returns parsed JSON; raises WechatError on errcode."""
    resp = requests.request(
        method, url, params=params, json=json_body, files=files, timeout=timeout
    )
    try:
        payload = resp.json()
    except ValueError:
        raise WechatError(-1, f"non-JSON response ({resp.status_code}): {resp.text[:200]}", "unknown")
    if isinstance(payload, dict) and payload.get("errcode") not in (None, 0):
        raise classify_error(int(payload["errcode"]), str(payload.get("errmsg", "")))
    return payload


class WechatOfficialAccount(BaseTool):
    name = "wechat_official_account"
    version = "0.1.0"
    tier = ToolTier.PUBLISH
    capability = "publish"
    provider = "wechat"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.DETERMINISTIC
    runtime = ToolRuntime.API

    dependencies = ["env:WECHAT_APP_ID", "env:WECHAT_APP_SECRET", "python:requests"]
    install_instructions = (
        "Set WECHAT_APP_ID and WECHAT_APP_SECRET in .env (never commit real "
        "values) and whitelist this machine's public IP in the official "
        "account console. Optionally set WECHAT_ACCOUNT_ALIAS for multi-account "
        "runs (see config/wechat_accounts.example.yaml)."
    )

    agent_skills = []

    capabilities = [
        "wechat_preflight",
        "upload_content_image",
        "upload_cover",
        "draft_add",
        "draft_update",
        "draft_get",
        "publish_submit",
        "publish_status",
        "published_get",
    ]
    supports = {
        "local_offline": False,
        "free": False,
        "uploads": True,
        "side_effect_gated": True,
    }
    side_effects = [
        "uploads media to WeChat (permanent material for covers)",
        "creates or updates a private WeChat draft (draft_add/draft_update)",
        "may publicly publish an approved draft (publish_submit — approval-gated)",
    ]
    idempotency_key_fields = [
        "action",
        "account_alias",
        "bundle_hash",
        "draft_media_id",
        "approval_fingerprint",
    ]
    resume_support = ResumeSupport.FROM_CHECKPOINT
    retry_policy = RetryPolicy(
        max_retries=2,
        backoff_seconds=1.0,
        retryable_errors=["rate_limit", "invalid_credential", "unknown"],
    )
    resource_profile = ResourceProfile(cpu_cores=1, ram_mb=128, network_required=True)

    # In-process token cache for memory mode. Keyed by account alias; persists
    # across execute() calls on the same instance (the registry holds one
    # instance per process). Initialized per instance in __init__ so tests and
    # parallel workers never share tokens.
    _memory_tokens: dict[str, str] = {}

    def __init__(self) -> None:
        super().__init__()
        self._memory_tokens = {}

    # ------------------------------------------------------------------
    # Identity helpers
    # ------------------------------------------------------------------

    def _env(self, name: str, default: str = "") -> str:
        return os.getenv(name, default)

    def _api_base(self) -> str:
        return self._env("WECHAT_API_BASE", "https://api.weixin.qq.com").rstrip("/")

    def _token_cache_dir(self, alias: str) -> Path:
        base = Path(self._env("WECHAT_TOKEN_CACHE_DIR", str(Path.home() / ".cache")))
        return base / "openmontage" / "wechat" / alias

    def _account_credentials(self, alias: str) -> tuple[str, str]:
        """Resolve (appid, appsecret) for an account alias.

        Optional non-secret profile: config/wechat_accounts.yaml maps an alias
        to env-var names. When absent, the default WECHAT_APP_ID /
        WECHAT_APP_SECRET pair is used.
        """
        appid_env, secret_env = DEFAULT_ENV_APPID, DEFAULT_ENV_APPSECRET
        profile = self._load_account_profile(alias)
        if profile:
            appid_env = profile.get("appid_env", appid_env)
            secret_env = profile.get("appsecret_env", secret_env)
        return self._env(appid_env), self._env(secret_env)

    @staticmethod
    def _load_account_profile(alias: str) -> Optional[dict[str, Any]]:
        from tools.base_tool import _load_dotenv  # noqa: F401  (ensure .env loaded)
        cfg = Path(__file__).resolve().parent.parent.parent / "config" / "wechat_accounts.yaml"
        if not cfg.exists():
            return None
        try:
            import yaml
            data = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
        except Exception:
            return None
        return (data.get("accounts") or {}).get(alias)

    # ------------------------------------------------------------------
    # Token handling
    # ------------------------------------------------------------------

    def _token_cache_path(self, alias: str) -> Path:
        return self._token_cache_dir(alias) / "access_token.json"

    def _read_cached_token(self, alias: str) -> Optional[str]:
        cache_mode = self._env("WECHAT_TOKEN_CACHE", "file")
        if cache_mode == "memory":
            return self._memory_tokens.get(alias)
        path = self._token_cache_path(alias)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
        if not isinstance(data, dict):
            return None
        expires_at = float(data.get("expires_at", 0) or 0)
        margin = float(self._env("WECHAT_TOKEN_REFRESH_MARGIN_SECONDS", "300"))
        if time.time() + margin >= expires_at:
            return None
        return data.get("access_token")

    def _write_cached_token(self, alias: str, token: str, expires_in: int) -> None:
        cache_mode = self._env("WECHAT_TOKEN_CACHE", "file")
        expires_at = time.time() + int(expires_in or 7200)
        if cache_mode == "memory":
            self._memory_tokens[alias] = token
            return
        path = self._token_cache_path(alias)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps({"access_token": token, "expires_at": expires_at}),
                encoding="utf-8",
            )
            os.chmod(path, 0o600)
        except OSError:
            pass  # cache is best-effort; token stays in memory for this call

    def _fetch_access_token(self, alias: str) -> tuple[str, str]:
        """Fetch a fresh access token. Returns (token, appid_fingerprint)."""
        appid, secret = self._account_credentials(alias)
        if not appid or not secret:
            raise WechatError(
                -1,
                "WECHAT_APP_ID / WECHAT_APP_SECRET not set",
                "invalid_credential",
            )
        payload = _api_request(
            "GET",
            f"{self._api_base()}/cgi-bin/token",
            params={
                "grant_type": "client_credential",
                "appid": appid,
                "secret": secret,
            },
            timeout=self._timeout(),
        )
        token = payload.get("access_token")
        if not token:
            raise WechatError(-1, "token response missing access_token", "unknown")
        self._write_cached_token(alias, token, int(payload.get("expires_in", 7200)))
        return token, appid_fingerprint(appid)

    def _get_access_token(self, alias: str) -> tuple[str, str]:
        cached = self._read_cached_token(alias)
        if cached:
            appid, _ = self._account_credentials(alias)
            return cached, appid_fingerprint(appid)
        return self._fetch_access_token(alias)

    def _timeout(self) -> float:
        return float(self._env("WECHAT_HTTP_TIMEOUT_SECONDS", "20"))

    # ------------------------------------------------------------------
    # Request wrapper with bounded retry
    # ------------------------------------------------------------------

    def _call(
        self,
        action: str,
        method: str,
        path: str,
        *,
        params: Optional[dict] = None,
        json_body: Optional[dict] = None,
        files: Optional[dict] = None,
    ) -> dict[str, Any]:
        """API call with token refresh + safe retries. Errors stay redacted."""
        alias = self._active_alias
        token, _ = self._get_access_token(alias)
        base_params = {"access_token": token}
        base_params.update(params or {})

        def attempt() -> dict[str, Any]:
            return _api_request(
                method,
                f"{self._api_base()}{path}",
                params=base_params,
                json_body=json_body,
                files=files,
                timeout=self._timeout(),
            )

        try:
            return attempt()
        except WechatError as exc:
            # Definitive auth failure: refresh token once, retry once. Safe for
            # every action because the first request definitively failed auth.
            if exc.errclass == "invalid_credential" and exc.errcode in (40001, 42001):
                self._fetch_access_token(alias)
                base_params["access_token"], _ = self._get_access_token(alias)
                try:
                    return attempt()
                except WechatError as retry_exc:
                    if retry_exc.errclass != "invalid_credential":
                        return self._handle_retryable(action, attempt)
                    raise retry_exc
            if action not in _RETRY_UNSAFE_ACTIONS:
                return self._handle_retryable(action, attempt)
            raise

    def _handle_retryable(self, action: str, attempt: Callable[[], dict]) -> dict:
        for i in range(self.retry_policy.max_retries):
            try:
                return attempt()
            except WechatError as exc:
                if exc.errclass not in self.retry_policy.retryable_errors:
                    raise
                time.sleep(self.retry_policy.backoff_seconds * (i + 1))
        return attempt()

    # ------------------------------------------------------------------
    # execute
    # ------------------------------------------------------------------

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        started = time.monotonic()
        try:
            action = str(inputs.get("action", ""))
            if action not in ACTION_SET:
                return ToolResult(
                    success=False,
                    error=f"unsupported action {action!r}; valid: {sorted(ACTION_SET)}",
                )
            self._active_alias = str(
                inputs.get("account_alias")
                or self._env("WECHAT_ACCOUNT_ALIAS")
                or "main"
            )
            handler = getattr(self, f"_action_{action}")
            data = handler(inputs)
            return ToolResult(
                success=True,
                data=data,
                duration_seconds=round(time.monotonic() - started, 2),
            )
        except WechatError as exc:
            return ToolResult(
                success=False,
                data={"error_class": exc.errclass, "errcode": exc.errcode},
                error=f"{exc}",
                duration_seconds=round(time.monotonic() - started, 2),
            )
        except Exception as exc:
            return ToolResult(
                success=False,
                error=redact(f"wechat_official_account failed: {exc}"),
                duration_seconds=round(time.monotonic() - started, 2),
            )

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _action_preflight(self, inputs: dict[str, Any]) -> dict[str, Any]:
        appid, secret = self._account_credentials(self._active_alias)
        missing = [k for k in ("WECHAT_APP_ID", "WECHAT_APP_SECRET") if not os.getenv(k)]
        result: dict[str, Any] = {
            "configured": not missing,
            "missing": missing,
            "appid_fingerprint": appid_fingerprint(appid) if appid else None,
            "secret_values_returned": False,
        }
        if not inputs.get("probe_network", True) or not appid or not secret:
            result["network_probe"] = "skipped"
            return result
        try:
            _, fp = self._get_access_token(self._active_alias)
            result["network_probe"] = "passed"
            result["appid_fingerprint"] = fp
        except WechatError as exc:
            result["network_probe"] = "failed"
            result["probe_error_class"] = exc.errclass
            if exc.errclass == "ip_whitelist":
                result["ip_whitelist_failed"] = True
        # Read-only capability probes (no side effects): classify permission
        # vs invalid-id errors to report draft/freepublish capability.
        result["capability_probe"] = self._probe_capabilities()
        token_used = self._read_cached_token(self._active_alias) is not None
        result["token_cache_used"] = token_used
        return result

    def _probe_capabilities(self) -> dict[str, str]:
        # (action, endpoint, probe body) — read-only probes with obviously
        # invalid ids: a permission error proves the API is gated for this
        # account; an invalid-id error proves the API is reachable.
        probes = {
            "draft": ("draft_get", "/cgi-bin/draft/get", {"media_id": "invalid_probe"}),
            "freepublish": (
                "publish_status",
                "/cgi-bin/freepublish/get",
                {"publish_id": "invalid_probe"},
            ),
        }
        out: dict[str, str] = {}
        for name, (action, endpoint, body) in probes.items():
            try:
                self._call(action, "POST", endpoint, json_body=body)
                out[name] = "passed"
            except WechatError as exc:
                if exc.errclass == "permission_denied":
                    out[name] = "permission_denied"
                elif exc.errclass in ("invalid_draft", "unknown"):
                    out[name] = "available"
                else:
                    out[name] = f"error:{exc.errclass}"
        return out

    def _require_local_image(self, inputs: dict[str, Any]) -> Path:
        raw = str(inputs.get("image_path") or "")
        if not raw:
            raise WechatError(-1, "image_path required", "invalid_input")
        root = Path(str(inputs.get("workspace_dir") or Path.cwd())).resolve()
        p = Path(raw)
        candidate = p if p.is_absolute() else (root / p)
        candidate = candidate.resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            raise WechatError(
                -1, f"image_path {raw!r} outside allowed workspace root", "invalid_input"
            )
        if not candidate.exists():
            raise WechatError(-1, f"image not found: {candidate}", "invalid_input")
        return candidate

    def _action_upload_content_image(self, inputs: dict[str, Any]) -> dict[str, Any]:
        image = self._require_local_image(inputs)
        with open(image, "rb") as f:
            payload = self._call(
                "upload_content_image",
                "POST",
                "/cgi-bin/media/uploadimg",
                files={"media": (image.name, f, self._mime(image))},
            )
        url = payload.get("url")
        if not url:
            raise WechatError(-1, "uploadimg response missing url", "unknown")
        return {
            "cdn_url": url,
            "local_path": str(image),
            "sha256": self._sha256(image),
        }

    def _action_upload_cover(self, inputs: dict[str, Any]) -> dict[str, Any]:
        image = self._require_local_image(inputs)
        with open(image, "rb") as f:
            payload = self._call(
                "upload_cover",
                "POST",
                "/cgi-bin/material/add_material",
                params={"type": "image"},
                files={"media": (image.name, f, self._mime(image))},
            )
        media_id = payload.get("media_id")
        if not media_id:
            raise WechatError(-1, "add_material response missing media_id", "unknown")
        return {
            "thumb_media_id": media_id,
            "local_path": str(image),
            "sha256": self._sha256(image),
        }

    def _action_draft_add(self, inputs: dict[str, Any]) -> dict[str, Any]:
        content = str(inputs.get("content_html") or "")
        if not content:
            raise WechatError(-1, "content_html required", "invalid_input")
        article = self._article_payload(inputs, content)
        payload = self._call(
            "draft_add", "POST", "/cgi-bin/draft/add", json_body={"articles": [article]}
        )
        media_id = payload.get("media_id")
        if not media_id:
            raise WechatError(-1, "draft/add response missing media_id", "unknown")
        return {
            "draft_media_id": media_id,
            "draft_content_hash": hashlib.sha256(content.encode("utf-8")).hexdigest(),
            "token_cache_used": self._read_cached_token(self._active_alias) is not None,
        }

    def _action_draft_update(self, inputs: dict[str, Any]) -> dict[str, Any]:
        media_id = str(inputs.get("media_id") or "")
        content = str(inputs.get("content_html") or "")
        if not media_id or not content:
            raise WechatError(-1, "media_id and content_html required", "invalid_input")
        article = self._article_payload(inputs, content)
        payload = self._call(
            "draft_update",
            "POST",
            "/cgi-bin/draft/update",
            json_body={
                "media_id": media_id,
                "index": int(inputs.get("index", 0)),
                "articles": [article],
            },
        )
        return {
            "updated": True,
            "draft_media_id": media_id,
            "draft_content_hash": hashlib.sha256(content.encode("utf-8")).hexdigest(),
        }

    def _action_draft_get(self, inputs: dict[str, Any]) -> dict[str, Any]:
        media_id = str(inputs.get("media_id") or "")
        if not media_id:
            raise WechatError(-1, "media_id required", "invalid_input")
        payload = self._call(
            "draft_get", "POST", "/cgi-bin/draft/get", json_body={"media_id": media_id}
        )
        items = payload.get("news_item") or []
        first = items[0] if items else {}
        content = str(first.get("content") or "")
        return {
            "draft_media_id": media_id,
            "title": first.get("title"),
            "digest": first.get("digest"),
            "content_hash": hashlib.sha256(content.encode("utf-8")).hexdigest(),
            "item_count": len(items),
        }

    def _action_publish_submit(self, inputs: dict[str, Any]) -> dict[str, Any]:
        """Public publish. Hard-guarded: stale approval blocks BEFORE any API call."""
        draft_media_id = str(inputs.get("draft_media_id") or inputs.get("media_id") or "")
        bundle_hash = str(inputs.get("bundle_hash") or "")
        draft_content_hash = str(inputs.get("draft_content_hash") or "")
        expected_fp = str(inputs.get("approval_fingerprint") or "")
        appid, _ = self._account_credentials(self._active_alias)
        fp = approval_fingerprint(
            self._active_alias, appid_fingerprint(appid), draft_media_id, bundle_hash, draft_content_hash
        )
        if not expected_fp or expected_fp != fp:
            raise WechatError(
                -1,
                "stale approval: approval fingerprint mismatch "
                "(missing or mutated approval/bundle/draft)",
                "stale_approval",
            )
        if not draft_media_id:
            raise WechatError(-1, "draft_media_id required for publish", "invalid_input")
        payload = self._call(
            "publish_submit",
            "POST",
            "/cgi-bin/freepublish/submit",
            json_body={"media_id": draft_media_id},
        )
        publish_id = payload.get("publish_id")
        if not publish_id:
            raise WechatError(-1, "freepublish/submit response missing publish_id", "unknown")
        return {
            "stale_approval_detected": False,
            "publish_id": publish_id,
            "submitted_media_id": draft_media_id,
            "idempotency_key": self.idempotency_key(inputs),
            "submitted_at": datetime.now(timezone.utc).isoformat(),
        }

    def _action_publish_status(self, inputs: dict[str, Any]) -> dict[str, Any]:
        publish_id = str(inputs.get("publish_id") or "")
        if not publish_id:
            raise WechatError(-1, "publish_id required", "invalid_input")
        payload = self._call(
            "publish_status",
            "POST",
            "/cgi-bin/freepublish/get",
            json_body={"publish_id": publish_id},
        )
        raw_status = int(payload.get("publish_status", -1))
        # 0 success, 1 publishing, 2 original deleted, 3 review failed,
        # 4 audit failed, 5 published then deleted.
        if raw_status == 0:
            status = "published"
        elif raw_status == 1:
            status = "pending"
        else:
            status = "terminal_failed"
        detail = payload.get("article_detail") or {}
        url = ""
        items = detail.get("item") or []
        if items:
            url = str(items[0].get("url") or "")
        return {
            "publish_id": publish_id,
            "publish_status_raw": raw_status,
            "status": status,
            "article_url": url,
            "article_id": str(detail.get("article_id") or "") if detail else "",
        }

    def _action_published_get(self, inputs: dict[str, Any]) -> dict[str, Any]:
        article_id = str(inputs.get("article_id") or "")
        if not article_id:
            raise WechatError(-1, "article_id required", "invalid_input")
        payload = self._call(
            "published_get",
            "POST",
            "/cgi-bin/freepublish/getarticle",
            json_body={"article_id": article_id},
        )
        return {
            "article_id": article_id,
            "item_count": len(payload.get("item", [])),
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _article_payload(self, inputs: dict[str, Any], content: str) -> dict[str, Any]:
        return {
            "title": str(inputs.get("title") or ""),
            "author": str(inputs.get("author") or ""),
            "digest": str(inputs.get("digest") or ""),
            "content": content,
            "content_source_url": str(inputs.get("content_source_url") or ""),
            "thumb_media_id": str(inputs.get("thumb_media_id") or ""),
            "need_open_comment": int(inputs.get("need_open_comment", 0)),
            "only_fans_can_comment": int(inputs.get("only_fans_can_comment", 0)),
        }

    @staticmethod
    def _mime(path: Path) -> str:
        return "image/png" if path.suffix.lower() == ".png" else "image/jpeg"

    @staticmethod
    def _sha256(path: Path) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
