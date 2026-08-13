"""Kokoro local text-to-speech provider tool."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from tools.base_tool import (
    BaseTool,
    Determinism,
    ExecutionMode,
    ResourceProfile,
    RetryPolicy,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolStatus,
    ToolTier,
)


class KokoroTTS(BaseTool):
    name = "kokoro_tts"
    version = "0.1.0"
    tier = ToolTier.VOICE
    capability = "tts"
    provider = "kokoro"
    stability = ToolStability.PRODUCTION
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.DETERMINISTIC
    runtime = ToolRuntime.LOCAL

    dependencies = ["cmd:kokoro-tts"]
    install_instructions = (
        "Install the local Kokoro wrapper on PATH as kokoro-tts. "
        "For this workspace the canonical user-level entry point is "
        "/Users/aufhebung/.local/bin/kokoro-tts, with the fixed alias "
        "/Users/aufhebung/.local/bin/kokoro-zf-xiaoxiao."
    )
    fallback_tools = []
    agent_skills = ["text-to-speech"]

    capabilities = [
        "text_to_speech",
        "offline_generation",
        "mandarin_narration",
        "voice_selection",
    ]
    supports = {
        "voice_cloning": False,
        "multilingual": True,
        "offline": True,
        "native_audio": True,
        "default_mandarin_voice": "zf_xiaoxiao",
        "model": "hexgrad/Kokoro-82M",
    }
    best_for = [
        "preferred local Mandarin narration",
        "privacy-sensitive Chinese voiceover",
        "free offline production audio",
    ]
    not_good_for = [
        "voice cloning",
        "provider-managed word timestamps",
    ]

    input_schema = {
        "type": "object",
        "required": ["text"],
        "properties": {
            "text": {"type": "string"},
            "voice": {
                "type": "string",
                "default": "zf_xiaoxiao",
                "description": "Kokoro voice ID. Default is the user-approved Mandarin narrator zf_xiaoxiao.",
            },
            "voice_id": {
                "type": "string",
                "default": "zf_xiaoxiao",
                "description": "Alias for voice.",
            },
            "speed": {
                "type": "number",
                "default": 1.0,
                "minimum": 0.5,
                "maximum": 2.0,
            },
            "speaking_rate": {
                "type": "number",
                "default": 1.0,
                "minimum": 0.5,
                "maximum": 2.0,
                "description": "Alias for speed.",
            },
            "format": {
                "type": "string",
                "default": "wav",
                "enum": ["wav"],
            },
            "output_path": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=2, ram_mb=2048, vram_mb=0, disk_mb=500, network_required=False
    )
    retry_policy = RetryPolicy(max_retries=0, retryable_errors=[])
    idempotency_key_fields = ["text", "voice", "voice_id", "speed", "speaking_rate", "format"]
    side_effects = ["writes local WAV audio file to output_path"]
    user_visible_verification = ["Listen to generated audio for pacing, tone, and pronunciation"]
    quality_score = 0.86
    historical_success_rate = 0.95

    def get_status(self) -> ToolStatus:
        return ToolStatus.AVAILABLE if self._kokoro_bin() else ToolStatus.UNAVAILABLE

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        return 0.0

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        if self.get_status() != ToolStatus.AVAILABLE:
            return ToolResult(success=False, error="Kokoro TTS is not available. " + self.install_instructions)

        start = time.time()
        try:
            result = self._generate(inputs)
        except Exception as exc:
            return ToolResult(success=False, error=f"Kokoro TTS failed: {exc}")

        result.duration_seconds = round(time.time() - start, 2)
        return result

    def _generate(self, inputs: dict[str, Any]) -> ToolResult:
        from tools.analysis.audio_probe import probe_duration

        text = inputs["text"]
        voice = inputs.get("voice") or inputs.get("voice_id") or "zf_xiaoxiao"
        speed = inputs.get("speed", inputs.get("speaking_rate", 1.0))
        output_path = Path(inputs.get("output_path", "kokoro_tts.wav"))
        output_path.parent.mkdir(parents=True, exist_ok=True)

        kokoro_bin = self._kokoro_bin()
        if not kokoro_bin:
            return ToolResult(success=False, error="kokoro-tts executable not found on PATH")

        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as text_file:
            text_file.write(text)
            text_path = Path(text_file.name)

        try:
            proc = subprocess.run(
                self._command(kokoro_bin, text_path, output_path, str(voice), str(speed)),
                capture_output=True,
                text=True,
                timeout=600,
            )
        finally:
            text_path.unlink(missing_ok=True)

        if proc.returncode != 0:
            return ToolResult(success=False, error=f"kokoro-tts failed (exit {proc.returncode}): {proc.stderr.strip()}")
        if not output_path.exists() or output_path.stat().st_size < 1024:
            return ToolResult(success=False, error=f"Kokoro output missing or too small: {output_path}")

        audio_duration = probe_duration(output_path)
        return ToolResult(
            success=True,
            data={
                "provider": self.provider,
                "voice": str(voice),
                "model": "hexgrad/Kokoro-82M",
                "speed": float(speed),
                "format": "wav",
                "text_length": len(text),
                "audio_duration_seconds": round(audio_duration, 2) if audio_duration else None,
                "output": str(output_path),
            },
            artifacts=[str(output_path)],
            model=f"hexgrad/Kokoro-82M:{voice}",
        )

    @staticmethod
    def _kokoro_bin() -> str | None:
        candidates = [
            "/Users/aufhebung/dev-workspace/library-external/aigcpanel-server-cosyvoice-osx-arm64-v1.1.0/_aienv/bin/kokoro",
            shutil.which("kokoro-zf-xiaoxiao"),
            shutil.which("kokoro-tts"),
            "/Users/aufhebung/.local/bin/kokoro-zf-xiaoxiao",
            "/Users/aufhebung/.local/bin/kokoro-tts",
        ]
        for candidate in candidates:
            if candidate and Path(candidate).exists():
                return str(candidate)
        return None

    @staticmethod
    def _command(kokoro_bin: str, text_path: Path, output_path: Path, voice: str, speed: str) -> list[str]:
        # Prefer the native Kokoro CLI interface used by prior long-form
        # projects. It requires an explicit language code for Chinese voices.
        if Path(kokoro_bin).name == "kokoro":
            command = [
                kokoro_bin,
                "--input-file", str(text_path),
                "--voice", voice,
                "--language", "z",
                "--output-file", str(output_path),
            ]
            if speed and speed != "1.0":
                command.extend(["--speed", speed])
            return command

        return [
            kokoro_bin,
            "--file", str(text_path),
            "--output", str(output_path),
            "--voice", voice,
            "--speed", speed,
        ]
