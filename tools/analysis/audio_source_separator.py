"""Speech/music/effects source separation using Demucs.

Runs Demucs (``python -m demucs``) on an audio track and returns the stem
file paths (vocals, drums, bass, other) or a two-stem split (vocals /
no_vocals) when ``two_stems`` is requested. Used by the audio-analysis
stage to separate speech from music/effects so each layer can be analyzed
independently. The raw mix is never modified.
"""

from __future__ import annotations

import shutil
import subprocess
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

AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus"}


class AudioSourceSeparator(BaseTool):
    name = "audio_source_separator"
    version = "0.1.0"
    tier = ToolTier.ANALYZE
    capability = "analysis"
    provider = "demucs"
    stability = ToolStability.EXPERIMENTAL
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.SEEDED
    runtime = ToolRuntime.LOCAL_GPU

    dependencies = ["cmd:ffmpeg"]
    install_instructions = (
        "pip install demucs  # requires torch; GPU optional (slower on CPU)\n"
        "First run downloads the htdemucs model weights (~80MB) from the internet."
    )
    agent_skills = ["acestep"]

    capabilities = [
        "audio_source_separation",
        "speech_music_split",
        "stem_extraction",
    ]
    supports = {
        "local_only": True,
        "raw_mix_preserved": True,
        "two_stem_mode": True,
    }
    best_for = [
        "separating speech from music/effects for layered audio analysis",
        "obtaining vocals-only stems for dialogue analysis",
    ]

    input_schema = {
        "type": "object",
        "required": ["input_path"],
        "properties": {
            "input_path": {
                "type": "string",
                "description": "Audio file path (wav/mp3/m4a/aac/flac/ogg/opus).",
            },
            "output_dir": {
                "type": "string",
                "description": "Where Demucs writes its stem tree. Default: <input parent>/separated.",
            },
            "model": {
                "type": "string",
                "default": "htdemucs",
                "description": "Demucs model name (htdemucs, htdemucs_ft, htdemucs_6s, ...).",
            },
            "two_stems": {
                "type": "string",
                "description": "If set ('vocals' or 'no_vocals'), produce a two-stem split instead of four stems.",
            },
            "device": {
                "type": "string",
                "enum": ["auto", "cpu", "cuda", "mps"],
                "default": "auto",
            },
        },
    }

    output_schema = {
        "type": "object",
        "properties": {
            "stems": {
                "type": "object",
                "description": "Mapping of stem name to absolute wav path.",
            },
            "output_dir": {"type": "string"},
            "model": {"type": "string"},
            "separation_quality": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=4, ram_mb=4096, vram_mb=4096, disk_mb=2000, network_required=False
    )
    retry_policy = RetryPolicy(max_retries=0)
    idempotency_key_fields = ["input_path", "model", "two_stems"]
    side_effects = ["writes stem wav files under output_dir"]
    fallback = None
    user_visible_verification = [
        "Listen-check stems: vocals stem should contain speech, not music",
        "Confirm raw input file is unmodified",
    ]

    def get_status(self) -> ToolStatus:
        """Available when ffmpeg exists and demucs is importable."""
        try:
            self.check_dependencies()
        except Exception:
            return ToolStatus.UNAVAILABLE
        if shutil.which("demucs") is not None:
            return ToolStatus.AVAILABLE
        try:
            import demucs  # noqa: F401

            return ToolStatus.AVAILABLE
        except ImportError:
            return ToolStatus.UNAVAILABLE

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        """Demucs separation is roughly 1-3x realtime on GPU, 5-20x on CPU."""
        return 600.0

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        input_path = Path(inputs["input_path"])
        if not input_path.exists():
            return ToolResult(success=False, error=f"Input file not found: {input_path}")
        if input_path.suffix.lower() not in AUDIO_EXTENSIONS:
            return ToolResult(
                success=False,
                error=f"Unsupported audio type: {input_path.suffix}. "
                f"Supported: {sorted(AUDIO_EXTENSIONS)}",
            )

        model = inputs.get("model", "htdemucs")
        two_stems = inputs.get("two_stems")
        output_dir = Path(inputs.get("output_dir") or input_path.parent / "separated")
        output_dir.mkdir(parents=True, exist_ok=True)

        device = inputs.get("device", "auto")
        cmd = [
            "python", "-m", "demucs",
            "-o", str(output_dir),
            "-n", model,
        ]
        if device != "auto":
            cmd += ["-d", device]
        if two_stems:
            cmd += ["--two-stems", two_stems]
        cmd.append(str(input_path))

        start = time.time()
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=3600, check=False
            )
        except FileNotFoundError:
            return ToolResult(
                success=False,
                error="Demucs is not installed. " + self.install_instructions,
            )
        if proc.returncode != 0:
            return ToolResult(
                success=False,
                error=f"Demucs failed (rc={proc.returncode}): "
                f"{(proc.stderr or proc.stdout or '')[:800]}",
            )

        stems = self._collect_stems(output_dir, model, input_path.stem, two_stems)
        elapsed = time.time() - start
        if not stems:
            return ToolResult(
                success=False,
                error=f"Demucs finished but no stems found under {output_dir}",
            )

        return ToolResult(
            success=True,
            data={
                "stems": stems,
                "output_dir": str(output_dir),
                "model": model,
                "separation_quality": "verified_files" if all(
                    Path(p).is_file() and Path(p).stat().st_size > 0 for p in stems.values()
                ) else "degraded",
            },
            duration_seconds=round(elapsed, 2),
            model=model,
        )

    def _collect_stems(
        self, output_dir: Path, model: str, track_stem: str, two_stems: str | None
    ) -> dict[str, str]:
        """Locate the generated stem wavs in Demucs' output tree."""
        # Demucs layout: <output_dir>/<model>/<track>/<stem>.wav
        candidates = sorted(output_dir.glob(f"{model}/{track_stem}/*.wav"))
        if not candidates:
            candidates = sorted(output_dir.glob("**/*.wav"))
        stems: dict[str, str] = {}
        for p in candidates:
            name = p.stem
            if name in ("vocals", "drums", "bass", "other", "no_vocals", "no_drums",
                        "no_bass", "no_other", "guitar", "piano"):
                stems[name] = str(p)
        return stems
