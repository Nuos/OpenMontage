"""Online Kokoro HTTP text-to-speech provider.

This provider is intentionally endpoint-agnostic. It supports two common HTTP
shapes so a hosted Kokoro service can be used without coupling OpenMontage to a
single vendor:

* ``kokoro_simple``: POST ``/tts`` with ``text``, ``zh_voice``, ``en_voice``,
  and ``speed``. This matches common Kokoro web-service wrappers.
* ``openai_compatible``: POST ``/v1/audio/speech`` with OpenAI-style fields.

News Studio defaults to the Mandarin female voice ``zf_xiaoxiao``.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from tools.base_tool import (
    BaseTool,
    Determinism,
    ExecutionMode,
    ResourceProfile,
    RetryPolicy,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolTier,
)


class KokoroHttpTTS(BaseTool):
    name = "kokoro_http_tts"
    version = "0.1.0"
    tier = ToolTier.VOICE
    capability = "tts"
    provider = "kokoro_http"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.STOCHASTIC
    runtime = ToolRuntime.API

    dependencies = ["env:KOKORO_TTS_BASE_URL", "python:requests"]
    install_instructions = (
        "Configure an online Kokoro HTTP service:\n"
        "  KOKORO_TTS_BASE_URL=https://your-kokoro-host.example\n"
        "Optional:\n"
        "  KOKORO_TTS_API_KEY=...\n"
        "  KOKORO_TTS_API_STYLE=kokoro_simple|openai_compatible\n"
        "  KOKORO_TTS_ENDPOINT=/tts\n"
        "News Studio defaults to voice zf_xiaoxiao."
    )

    agent_skills = ["text-to-speech"]
    capabilities = ["text_to_speech", "mandarin", "remote_kokoro"]
    supports = {
        "multilingual": True,
        "offline": False,
        "native_audio": True,
        "xiaoxiao_voice": True,
    }
    best_for = [
        "Mandarin news narration with Kokoro Xiaoxiao",
        "low-latency remote Kokoro inference",
        "source-led News Studio productions",
    ]
    not_good_for = [
        "offline-only production",
        "voice cloning",
    ]

    DEFAULT_VOICE_ID = "zf_xiaoxiao"
    DEFAULT_MODEL_ID = "Kokoro-82M"

    input_schema = {
        "type": "object",
        "required": ["text"],
        "properties": {
            "text": {"type": "string", "minLength": 1},
            "voice_id": {
                "type": "string",
                "default": DEFAULT_VOICE_ID,
                "description": "Kokoro voice ID. News Studio default: zf_xiaoxiao.",
            },
            "model_id": {
                "type": "string",
                "default": DEFAULT_MODEL_ID,
                "description": "Model name sent to OpenAI-compatible servers.",
            },
            "speed": {
                "type": "number",
                "minimum": 0.5,
                "maximum": 2.0,
                "default": 1.0,
            },
            "output_path": {"type": "string"},
            "output_format": {
                "type": "string",
                "enum": ["wav", "mp3"],
                "default": "wav",
            },
            "api_style": {
                "type": "string",
                "enum": ["kokoro_simple", "openai_compatible"],
                "description": "Overrides KOKORO_TTS_API_STYLE for this call.",
            },
            "en_voice": {
                "type": "string",
                "default": "af_heart",
                "description": "Fallback English voice for simple Kokoro wrappers.",
            },
        },
    }

    output_schema = {
        "type": "object",
        "properties": {
            "provider": {"type": "string"},
            "model": {"type": "string"},
            "voice_id": {"type": "string"},
            "speed": {"type": "number"},
            "output": {"type": "string"},
            "content_type": {"type": "string"},
            "api_style": {"type": "string"},
            "endpoint": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1,
        ram_mb=128,
        vram_mb=0,
        disk_mb=100,
        network_required=True,
    )
    retry_policy = RetryPolicy(
        max_retries=2,
        backoff_seconds=1.5,
        retryable_errors=["rate_limit", "timeout", "connection"],
    )
    idempotency_key_fields = ["text", "voice_id", "model_id", "speed", "api_style"]
    side_effects = ["writes audio file to output_path", "calls configured Kokoro HTTP service"]
    user_visible_verification = [
        "Listen to the sample and verify zf_xiaoxiao identity, pronunciation, pacing, and numbers",
    ]

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        """Cost is deployment-specific; optionally configure a per-1k-char rate."""
        try:
            per_1k = float(os.environ.get("KOKORO_TTS_COST_PER_1K_CHARS", "0") or 0)
        except ValueError:
            per_1k = 0.0
        return round((len(inputs.get("text", "")) / 1000.0) * per_1k, 6)

    @staticmethod
    def _validated_base_url() -> str:
        base = (os.environ.get("KOKORO_TTS_BASE_URL") or "").strip()
        parsed = urlparse(base)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("KOKORO_TTS_BASE_URL must be an http(s) URL")
        return base.rstrip("/") + "/"

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        import requests

        text = (inputs.get("text") or "").strip()
        if not text:
            return ToolResult(success=False, error="text must not be empty")

        try:
            base_url = self._validated_base_url()
        except ValueError as exc:
            return ToolResult(success=False, error=str(exc))

        style = (
            inputs.get("api_style")
            or os.environ.get("KOKORO_TTS_API_STYLE")
            or "kokoro_simple"
        ).strip()
        if style not in {"kokoro_simple", "openai_compatible"}:
            return ToolResult(success=False, error=f"Unsupported Kokoro API style: {style}")

        voice_id = inputs.get("voice_id") or self.DEFAULT_VOICE_ID
        model_id = inputs.get("model_id") or self.DEFAULT_MODEL_ID
        speed = float(inputs.get("speed", 1.0))
        output_format = inputs.get("output_format", "wav")

        default_endpoint = "/tts" if style == "kokoro_simple" else "/v1/audio/speech"
        endpoint_path = (os.environ.get("KOKORO_TTS_ENDPOINT") or default_endpoint).strip()
        endpoint = urljoin(base_url, endpoint_path.lstrip("/"))

        headers: dict[str, str] = {"Accept": "audio/*"}
        api_key = (os.environ.get("KOKORO_TTS_API_KEY") or "").strip()
        if api_key:
            header_name = os.environ.get("KOKORO_TTS_API_KEY_HEADER", "Authorization")
            if header_name.lower() == "authorization":
                headers[header_name] = f"Bearer {api_key}"
            else:
                headers[header_name] = api_key

        if style == "kokoro_simple":
            payload = {
                "text": text,
                "zh_voice": voice_id,
                "en_voice": inputs.get("en_voice", "af_heart"),
                "speed": speed,
            }
        else:
            payload = {
                "model": model_id,
                "input": text,
                "voice": voice_id,
                "response_format": output_format,
                "speed": speed,
            }

        try:
            timeout = float(os.environ.get("KOKORO_TTS_TIMEOUT_SECONDS", "120"))
        except ValueError:
            timeout = 120.0

        started = time.time()
        try:
            response = requests.post(endpoint, headers=headers, json=payload, timeout=timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            return ToolResult(
                success=False,
                error=f"Kokoro HTTP TTS request failed: {exc}",
                duration_seconds=round(time.time() - started, 2),
            )

        content_type = (response.headers.get("Content-Type") or "").split(";", 1)[0].lower()
        if "json" in content_type:
            preview = response.text[:500]
            return ToolResult(
                success=False,
                error=f"Kokoro endpoint returned JSON instead of audio: {preview}",
                duration_seconds=round(time.time() - started, 2),
            )
        if not response.content:
            return ToolResult(
                success=False,
                error="Kokoro endpoint returned an empty audio body",
                duration_seconds=round(time.time() - started, 2),
            )

        # Prefer the declared format. For the simple API, WAV is the safest default.
        extension = "mp3" if output_format == "mp3" else "wav"
        output_path = Path(inputs.get("output_path") or f"kokoro_xiaoxiao.{extension}")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(response.content)

        elapsed = round(time.time() - started, 2)
        return ToolResult(
            success=True,
            data={
                "provider": self.provider,
                "model": model_id,
                "voice_id": voice_id,
                "speed": speed,
                "output": str(output_path),
                "content_type": content_type,
                "api_style": style,
                "endpoint": endpoint,
                "text_length": len(text),
            },
            artifacts=[str(output_path)],
            model=model_id,
            cost_usd=self.estimate_cost(inputs),
            duration_seconds=elapsed,
        )
