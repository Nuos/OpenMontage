"""Microsoft Edge neural text-to-speech provider via edge-tts CLI."""

from __future__ import annotations

import os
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


class EdgeTTS(BaseTool):
    name = "edge_tts"
    version = "0.1.0"
    tier = ToolTier.VOICE
    capability = "tts"
    provider = "edge_tts"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.STOCHASTIC
    runtime = ToolRuntime.API

    dependencies = ["cmd:edge-tts"]
    install_instructions = (
        "Install Edge TTS CLI:\n"
        "  pip install edge-tts\n"
        "or set EDGE_TTS_BIN to an existing edge-tts executable."
    )
    fallback = "macos_say_tts"
    fallback_tools = ["macos_say_tts", "piper_tts"]
    agent_skills = ["text-to-speech"]

    capabilities = [
        "text_to_speech",
        "voice_selection",
        "mandarin_narration",
    ]
    supports = {
        "voice_cloning": False,
        "multilingual": True,
        "offline": False,
        "native_audio": True,
    }
    best_for = [
        "free Chinese narration drafts",
        "no-api-key neural voiceover",
        "fast multilingual production scratch audio",
    ]
    not_good_for = [
        "fully offline production",
        "voice clone matching",
    ]

    input_schema = {
        "type": "object",
        "required": ["text"],
        "properties": {
            "text": {"type": "string"},
            "voice": {
                "type": "string",
                "default": "zh-CN-XiaoxiaoNeural",
                "description": "Edge TTS voice name.",
            },
            "rate": {
                "type": "string",
                "default": "+0%",
                "description": "Edge TTS rate string such as -10%, +0%, +8%.",
            },
            "volume": {
                "type": "string",
                "default": "+0%",
                "description": "Edge TTS volume string.",
            },
            "pitch": {
                "type": "string",
                "default": "+0Hz",
                "description": "Edge TTS pitch string.",
            },
            "format": {
                "type": "string",
                "default": "mp3",
                "enum": ["mp3", "wav"],
            },
            "output_path": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1, ram_mb=256, vram_mb=0, disk_mb=20, network_required=True
    )
    retry_policy = RetryPolicy(max_retries=1, retryable_errors=["network", "timeout"])
    idempotency_key_fields = ["text", "voice", "rate", "volume", "pitch", "format"]
    side_effects = ["writes audio file to output_path", "calls Microsoft Edge online TTS service"]
    user_visible_verification = ["Listen to generated audio for pacing and pronunciation"]

    def get_status(self) -> ToolStatus:
        return ToolStatus.AVAILABLE if self._edge_bin() else ToolStatus.UNAVAILABLE

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        return 0.0

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        if self.get_status() != ToolStatus.AVAILABLE:
            return ToolResult(success=False, error="Edge TTS CLI is not available. " + self.install_instructions)

        start = time.time()
        try:
            result = self._generate(inputs)
        except Exception as exc:
            return ToolResult(success=False, error=f"Edge TTS failed: {exc}")

        result.duration_seconds = round(time.time() - start, 2)
        return result

    def _generate(self, inputs: dict[str, Any]) -> ToolResult:
        from tools.analysis.audio_probe import probe_duration

        text = inputs["text"]
        fmt = inputs.get("format", "mp3")
        output_path = Path(inputs.get("output_path", f"edge_tts.{fmt}"))
        output_path.parent.mkdir(parents=True, exist_ok=True)

        edge_bin = self._edge_bin()
        if not edge_bin:
            return ToolResult(success=False, error="edge-tts executable not found")

        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as text_file:
            text_file.write(text)
            text_path = Path(text_file.name)

        media_path = output_path
        temp_mp3: Path | None = None
        if fmt == "wav":
            temp_mp3 = output_path.with_suffix(".edge_tmp.mp3")
            media_path = temp_mp3

        cmd = [
            edge_bin,
            "--file", str(text_path),
            "--voice", inputs.get("voice", "zh-CN-XiaoxiaoNeural"),
            f"--rate={inputs.get('rate', '+0%')}",
            f"--volume={inputs.get('volume', '+0%')}",
            f"--pitch={inputs.get('pitch', '+0Hz')}",
            "--write-media", str(media_path),
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        finally:
            text_path.unlink(missing_ok=True)

        if proc.returncode != 0:
            return ToolResult(success=False, error=f"edge-tts failed (exit {proc.returncode}): {proc.stderr.strip()}")
        if not media_path.exists() or media_path.stat().st_size < 1024:
            return ToolResult(success=False, error=f"edge-tts output missing or too small: {media_path}")

        if fmt == "wav":
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                return ToolResult(success=False, error="ffmpeg is required to convert edge-tts MP3 to WAV.")
            conv = subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-v", "error",
                    "-i", str(media_path),
                    "-ar", "44100",
                    "-ac", "1",
                    "-c:a", "pcm_s16le",
                    str(output_path),
                ],
                capture_output=True,
                text=True,
                timeout=300,
            )
            media_path.unlink(missing_ok=True)
            if conv.returncode != 0:
                return ToolResult(success=False, error=f"ffmpeg conversion failed: {conv.stderr.strip()}")

        audio_duration = probe_duration(output_path)
        return ToolResult(
            success=True,
            data={
                "provider": self.provider,
                "voice": inputs.get("voice", "zh-CN-XiaoxiaoNeural"),
                "rate": inputs.get("rate", "+0%"),
                "volume": inputs.get("volume", "+0%"),
                "pitch": inputs.get("pitch", "+0Hz"),
                "format": fmt,
                "text_length": len(text),
                "audio_duration_seconds": round(audio_duration, 2) if audio_duration else None,
                "output": str(output_path),
            },
            artifacts=[str(output_path)],
            model=inputs.get("voice", "zh-CN-XiaoxiaoNeural"),
        )

    @staticmethod
    def _edge_bin() -> str | None:
        candidates = [
            os.environ.get("EDGE_TTS_BIN"),
            shutil.which("edge-tts"),
            "/Users/aufhebung/.hermes/hermes-agent/venv/bin/edge-tts",
            "/Users/aufhebung/Library/Python/3.9/bin/edge-tts",
        ]
        for candidate in candidates:
            if candidate and Path(candidate).exists():
                return str(candidate)
        return None
