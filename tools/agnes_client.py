"""Shared Agnes AI helpers for OpenMontage provider tools."""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


API_BASE_URL = "https://apihub.agnes-ai.com/v1"
ALT_API_ROOT = "https://apihub.agnes-ai.com"
TASK_ID_KEYS = ("task_id", "taskId", "id")
VIDEO_ID_KEYS = ("video_id", "videoId")
VIDEO_URL_KEYS = {
    "video_url",
    "videoUrl",
    "output_url",
    "outputUrl",
    "download_url",
    "downloadUrl",
    "url",
}
IMAGE_URL_KEYS = {"url", "image_url", "imageUrl", "output_url", "outputUrl"}
SUCCESS_STATES = {"success", "succeeded", "completed", "complete", "finished", "done"}
FAILURE_STATES = {"failed", "failure", "error", "canceled", "cancelled", "timeout"}


class AgnesAPIError(RuntimeError):
    """Raised when Agnes AI returns a failing response."""


def api_base_url() -> str:
    return os.environ.get("AGNES_API_BASE_URL", API_BASE_URL).rstrip("/")


def api_root_url() -> str:
    base = api_base_url()
    if base.endswith("/v1"):
        return base[:-3]
    return os.environ.get("AGNES_API_ROOT_URL", ALT_API_ROOT).rstrip("/")


def get_api_key() -> str | None:
    """Find AGNES_API_KEY without copying secrets into the project."""
    env_value = os.environ.get("AGNES_API_KEY")
    if env_value:
        return env_value

    for path in (
        Path.home() / ".hermes" / ".env",
        Path.home() / ".codewhale" / ".env",
    ):
        value = _read_dotenv_value(path, "AGNES_API_KEY")
        if value:
            return value

    for path in (
        Path.home() / ".codewhale" / "secrets" / "secrets.json",
        Path.home() / ".hermes" / "secrets" / "secrets.json",
    ):
        value = _read_json_secret(path, "AGNES_API_KEY")
        if value:
            return value

    return None


def has_api_key() -> bool:
    return bool(get_api_key())


def post_json(path: str, payload: dict[str, Any], *, timeout: int = 600) -> dict[str, Any]:
    _wait_for_post_rate_limit()
    try:
        return request_json("POST", path, payload=payload, timeout=timeout)
    finally:
        _record_post_time()


def get_json(path: str, *, timeout: int = 120, absolute: bool = False) -> dict[str, Any]:
    return request_json("GET", path, timeout=timeout, absolute=absolute)


def request_json(
    method: str,
    path: str,
    *,
    payload: dict[str, Any] | None = None,
    timeout: int = 120,
    absolute: bool = False,
) -> dict[str, Any]:
    api_key = get_api_key()
    if not api_key:
        raise AgnesAPIError("AGNES_API_KEY is not set.")

    url = path if absolute else f"{api_base_url()}/{path.lstrip('/')}"
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method.upper(),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            parsed = _parse_json_body(body)
            if isinstance(parsed, dict):
                parsed.setdefault("_http_status", resp.status)
                return parsed
            return {"data": parsed, "_http_status": resp.status}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        parsed = _parse_json_body(body)
        detail = parsed if isinstance(parsed, dict) else {"raw_body": body}
        raise AgnesAPIError(f"HTTP {exc.code}: {_safe_detail(detail)}") from exc
    except Exception as exc:
        raise AgnesAPIError(str(exc)) from exc


def download_url(url: str, output_path: Path, *, timeout: int = 600) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        output_path.write_bytes(resp.read())


def write_base64(data: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(base64.b64decode(data))


def find_task_id(obj: Any) -> str | None:
    if isinstance(obj, dict):
        for key in TASK_ID_KEYS:
            value = obj.get(key)
            if isinstance(value, (str, int)) and str(value).strip():
                return str(value)
        for value in obj.values():
            found = find_task_id(value)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = find_task_id(value)
            if found:
                return found
    return None


def find_video_id(obj: Any) -> str | None:
    """Return the provider video id, preferring the documented field exactly."""
    if isinstance(obj, dict):
        for key in VIDEO_ID_KEYS:
            value = obj.get(key)
            if isinstance(value, (str, int)) and str(value).strip():
                return str(value)
        for value in obj.values():
            found = find_video_id(value)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = find_video_id(value)
            if found:
                return found
    return None


def find_status(obj: Any) -> str | None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in {"status", "state", "task_status", "taskStatus"} and isinstance(value, str):
                return value.lower()
        for value in obj.values():
            found = find_status(value)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = find_status(value)
            if found:
                return found
    return None


def find_media_url(obj: Any, keys: set[str]) -> str | None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in keys and isinstance(value, str) and _looks_like_media_url(value):
                return value
        for value in obj.values():
            found = find_media_url(value, keys)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = find_media_url(value, keys)
            if found:
                return found
    return None


def find_b64_image(obj: Any) -> str | None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in {"b64_json", "base64", "image_base64"} and isinstance(value, str) and value.strip():
                return value
        for value in obj.values():
            found = find_b64_image(value)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = find_b64_image(value)
            if found:
                return found
    return None


def poll_video_status(
    task_id: str,
    *,
    video_id: str | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    """Poll Agnes status via video_id first, then the legacy task endpoint."""
    recommended_id = video_id or task_id
    try:
        query = urllib.parse.urlencode({"video_id": recommended_id})
        return get_json(f"{api_root_url()}/agnesapi?{query}", timeout=timeout, absolute=True)
    except AgnesAPIError as first_error:
        message = str(first_error)
        if "HTTP 404" not in message and "HTTP 400" not in message:
            raise
    return get_json(f"videos/{urllib.parse.quote(task_id)}", timeout=timeout)


def wait_for_video(
    task_id: str,
    *,
    video_id: str | None = None,
    poll_interval_seconds: int = 30,
    max_wait_seconds: int = 1800,
    timeout: int = 120,
) -> dict[str, Any]:
    poll_interval_seconds = max(8, poll_interval_seconds)
    deadline = time.monotonic() + max_wait_seconds
    latest: dict[str, Any] = {}
    consecutive_transport_errors = 0
    while time.monotonic() < deadline:
        try:
            if video_id is None:
                latest = poll_video_status(task_id, timeout=timeout)
            else:
                latest = poll_video_status(task_id, video_id=video_id, timeout=timeout)
            consecutive_transport_errors = 0
        except AgnesAPIError as exc:
            if not _is_transient_poll_error(exc):
                raise
            consecutive_transport_errors += 1
            if consecutive_transport_errors >= 5:
                raise AgnesAPIError(
                    f"Polling Agnes video task {task_id} failed after "
                    f"{consecutive_transport_errors} transient transport errors: {exc}"
                ) from exc
            time.sleep(min(8, poll_interval_seconds))
            continue
        status = find_status(latest) or "unknown"
        if status in SUCCESS_STATES:
            return latest
        if status in FAILURE_STATES:
            raise AgnesAPIError(f"Video task {task_id} ended with status {status}.")
        time.sleep(poll_interval_seconds)
    raise AgnesAPIError(f"Timed out waiting for Agnes video task {task_id}. Latest status: {find_status(latest) or 'unknown'}")


def _is_transient_poll_error(exc: AgnesAPIError) -> bool:
    """Return whether a GET polling failure is safe to retry.

    Submission requests are deliberately excluded: retrying a POST after a
    dropped response can create duplicate video jobs. Polling is idempotent.
    """
    message = str(exc).lower()
    return any(
        marker in message
        for marker in (
            "unexpected_eof_while_reading",
            "urlopen error",
            "remote end closed connection without response",
            "connection reset",
            "temporarily unavailable",
            "timed out",
            "http 502",
            "http 503",
            "http 504",
        )
    )


def _read_dotenv_value(path: Path, key: str) -> str | None:
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, _, value = stripped.partition("=")
        if name.strip() != key:
            continue
        value = value.strip()
        if value[:1] in {"'", '"'}:
            quote = value[0]
            end = value.find(quote, 1)
            value = value[1:end] if end != -1 else value[1:]
        else:
            value = value.split(" #", 1)[0].strip()
        return value or None
    return None


def _read_json_secret(path: Path, key: str) -> str | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return _find_secret_value(data, key)


def _find_secret_value(obj: Any, key: str) -> str | None:
    if isinstance(obj, dict):
        direct = obj.get(key)
        if isinstance(direct, str) and direct.strip():
            return direct
        labels = {
            str(obj.get(label_key, "")).lower()
            for label_key in ("name", "key", "env", "env_var", "label", "id")
        }
        if key.lower() in labels:
            for value_key in ("value", "secret", "api_key", "token"):
                value = obj.get(value_key)
                if isinstance(value, str) and value.strip():
                    return value
        for value in obj.values():
            found = _find_secret_value(value, key)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = _find_secret_value(value, key)
            if found:
                return found
    return None


def _parse_json_body(body: str) -> Any:
    if not body:
        return {}
    try:
        return json.loads(body)
    except Exception:
        return {"raw_body": body[:1000]}


def _looks_like_media_url(value: str) -> bool:
    lower = value.lower()
    return lower.startswith(("http://", "https://")) and (
        any(ext in lower for ext in (".mp4", ".mov", ".webm", ".png", ".jpg", ".jpeg", ".webp"))
        or "video" in lower
        or "image" in lower
    )


def _safe_detail(detail: dict[str, Any]) -> str:
    raw = json.dumps(detail, ensure_ascii=False)[:600]
    api_key = get_api_key()
    if api_key:
        raw = raw.replace(api_key, "[redacted]")
    return raw


def _rate_limit_path() -> Path:
    return Path(os.environ.get("AGNES_RATE_LIMIT_STATE", "/tmp/openmontage_agnes_last_post.txt"))


def _rate_limit_seconds() -> float:
    raw = os.environ.get("AGNES_POST_INTERVAL_SECONDS", "65")
    try:
        return max(0.0, float(raw))
    except ValueError:
        return 65.0


def _wait_for_post_rate_limit() -> None:
    path = _rate_limit_path()
    if not path.is_file():
        return
    try:
        last = float(path.read_text(encoding="utf-8").strip())
    except Exception:
        return
    wait = _rate_limit_seconds() - (time.time() - last)
    if wait > 0:
        time.sleep(wait)


def _record_post_time() -> None:
    path = _rate_limit_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(time.time()), encoding="utf-8")
    except Exception:
        pass
