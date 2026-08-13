"""macOS built-in text-to-speech provider tool."""

from __future__ import annotations

import platform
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


class MacOSSayTTS(BaseTool):
    name = "macos_say_tts"
    version = "0.1.0"
    tier = ToolTier.VOICE
    capability = "tts"
    provider = "macos_say"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.DETERMINISTIC
    runtime = ToolRuntime.LOCAL

    dependencies = ["cmd:say"]
    install_instructions = "Run on macOS with the built-in /usr/bin/say command available."
    agent_skills = ["text-to-speech"]

    capabilities = [
        "text_to_speech",
        "offline_generation",
        "mandarin_narration",
    ]
    supports = {
        "voice_cloning": False,
        "multilingual": True,
        "offline": True,
        "native_audio": True,
    }
    best_for = [
        "local narration drafts",
        "zero-token Chinese voiceover checks",
        "fast offline scratch audio",
    ]
    not_good_for = [
        "final expressive studio narration",
        "voice clone matching",
    ]

    input_schema = {
        "type": "object",
        "required": ["text"],
        "properties": {
            "text": {"type": "string"},
            "voice": {
                "type": "string",
                "default": "auto",
                "description": "macOS voice name. auto prefers Tingting, Meijia, then Sinji.",
            },
            "rate": {
                "type": "integer",
                "default": 185,
                "minimum": 90,
                "maximum": 320,
                "description": "Words-per-minute style speaking rate passed to say -r.",
            },
            "format": {
                "type": "string",
                "default": "wav",
                "enum": ["aiff", "wav", "mp3"],
            },
            "output_path": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1, ram_mb=128, vram_mb=0, disk_mb=20, network_required=False
    )
    retry_policy = RetryPolicy(max_retries=0, retryable_errors=[])
    idempotency_key_fields = ["text", "voice", "rate", "format"]
    side_effects = ["writes audio file to output_path"]
    user_visible_verification = ["Listen to generated audio for intelligibility and pacing"]
    _status_cache: ToolStatus | None = None

    def get_status(self) -> ToolStatus:
        if platform.system() != "Darwin" or not shutil.which("say"):
            return ToolStatus.UNAVAILABLE
        if self.__class__._status_cache is None:
            self.__class__._status_cache = (
                ToolStatus.AVAILABLE if self._can_write_audio() else ToolStatus.DEGRADED
            )
        return self.__class__._status_cache

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        return 0.0

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        if self.get_status() != ToolStatus.AVAILABLE:
            return ToolResult(success=False, error="macOS say TTS is not available. " + self.install_instructions)

        start = time.time()
        try:
            result = self._generate(inputs)
        except Exception as exc:
            return ToolResult(success=False, error=f"macOS say TTS generation failed: {exc}")

        result.duration_seconds = round(time.time() - start, 2)
        return result

    def _generate(self, inputs: dict[str, Any]) -> ToolResult:
        from tools.analysis.audio_probe import probe_duration

        text = inputs["text"]
        fmt = inputs.get("format", "wav")
        if fmt not in {"aiff", "wav", "mp3"}:
            return ToolResult(success=False, error=f"Unsupported macOS say output format: {fmt}")

        output_path = Path(inputs.get("output_path", f"macos_say_tts.{fmt}"))
        output_path.parent.mkdir(parents=True, exist_ok=True)

        voice = self._resolve_voice(inputs.get("voice", "auto"))
        rate = int(inputs.get("rate", 185))

        if output_path.suffix.lower().lstrip(".") == "aiff" or fmt == "aiff":
            say_output = output_path
            convert_to: Path | None = None
        else:
            convert_to = output_path
            temp_dir = tempfile.TemporaryDirectory()
            say_output = Path(temp_dir.name) / "say_output.aiff"

        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as text_file:
            text_file.write(text)
            text_path = Path(text_file.name)
        say_cmd = [
            "say",
            "-v", voice,
            "-r", str(rate),
            "-f", str(text_path),
            "-o", str(say_output),
        ]
        try:
            proc = subprocess.run(say_cmd, capture_output=True, text=True, timeout=300)
        finally:
            text_path.unlink(missing_ok=True)
        if proc.returncode != 0:
            return ToolResult(success=False, error=f"say failed (exit {proc.returncode}): {proc.stderr.strip()}")
        if not say_output.exists():
            return ToolResult(success=False, error=f"say output file missing: {say_output}")
        if say_output.stat().st_size < 1024:
            return ToolResult(success=False, error=f"say produced an unexpectedly small audio file: {say_output}")

        if convert_to is not None:
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                return ToolResult(success=False, error="ffmpeg is required to convert macOS say AIFF output.")
            codec_args = ["-c:a", "pcm_s16le"] if fmt == "wav" else ["-c:a", "libmp3lame", "-b:a", "160k"]
            convert_cmd = [
                ffmpeg,
                "-y",
                "-v", "error",
                "-i", str(say_output),
                *codec_args,
                str(convert_to),
            ]
            conv = subprocess.run(convert_cmd, capture_output=True, text=True, timeout=300)
            temp_dir.cleanup()
            if conv.returncode != 0:
                return ToolResult(success=False, error=f"ffmpeg conversion failed: {conv.stderr.strip()}")
        elif "temp_dir" in locals():
            temp_dir.cleanup()

        if not output_path.exists():
            return ToolResult(success=False, error=f"macOS say output file missing: {output_path}")
        if output_path.stat().st_size < 1024:
            return ToolResult(success=False, error=f"macOS say produced an unexpectedly small audio file: {output_path}")

        audio_duration = probe_duration(output_path)
        return ToolResult(
            success=True,
            data={
                "provider": self.provider,
                "voice": voice,
                "rate": rate,
                "format": fmt,
                "text_length": len(text),
                "audio_duration_seconds": round(audio_duration, 2) if audio_duration else None,
                "output": str(output_path),
            },
            artifacts=[str(output_path)],
            model=voice,
        )

    def _resolve_voice(self, requested: str) -> str:
        if requested and requested != "auto":
            return requested
        available = self._available_voices()
        for candidate in ("Tingting", "Meijia", "Sinji"):
            if candidate in available:
                return candidate
        for name, locale in available.items():
            if locale.startswith("zh_"):
                return name
        return "Tingting"

    @staticmethod
    def _available_voices() -> dict[str, str]:
        try:
            result = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=10)
        except Exception:
            return {}
        voices: dict[str, str] = {}
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                voices[parts[0]] = parts[1]
        return voices

    def _can_write_audio(self) -> bool:
        afinfo = shutil.which("afinfo")
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as text_file:
                text_file.write("test")
                text_path = Path(text_file.name)
            with tempfile.NamedTemporaryFile(suffix=".aiff", delete=False) as audio_file:
                audio_path = Path(audio_file.name)
            result = subprocess.run(
                ["say", "-v", self._resolve_voice("auto"), "-f", str(text_path), "-o", str(audio_path)],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if result.returncode != 0 or not audio_path.exists():
                return False
            if afinfo:
                info = subprocess.run([afinfo, str(audio_path)], capture_output=True, text=True, timeout=10)
                return "audio bytes: 0" not in info.stdout
            return audio_path.stat().st_size > 4096
        except Exception:
            return False
        finally:
            try:
                text_path.unlink(missing_ok=True)
                audio_path.unlink(missing_ok=True)
            except Exception:
                pass
