"""Deterministic music/audio analysis using librosa.

Computes BPM, beat times, key candidates (Krumhansl-Schmuckler), musical
segment boundaries, energy envelope, dynamics and spectral descriptors for
an audio track. Output segments are timestamped and ready to be merged into
the audio_music_analysis artifact. Narrative labels (mood, instrumentation,
narrative_function) are deliberately left for the agent to fill from
evidence — this tool never guesses semantics.
"""

from __future__ import annotations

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

# Krumhansl-Schmuckler key profiles (major/minor), normalized.
KS_MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KS_MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


class MusicAnalyzer(BaseTool):
    name = "music_analyzer"
    version = "0.1.0"
    tier = ToolTier.ANALYZE
    capability = "analysis"
    provider = "librosa"
    stability = ToolStability.EXPERIMENTAL
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.DETERMINISTIC
    runtime = ToolRuntime.LOCAL

    dependencies = ["cmd:ffmpeg"]
    install_instructions = (
        "pip install librosa  # pulls numpy/scipy/soundfile; no API key needed"
    )
    agent_skills = ["music"]

    capabilities = [
        "music_analysis",
        "bpm_detection",
        "key_detection",
        "music_segmentation",
        "energy_envelope",
        "spectral_analysis",
    ]
    supports = {
        "local_only": True,
        "deterministic": True,
        "no_semantic_guesses": True,
    }
    best_for = [
        "BPM, key candidates and musical segmentation",
        "timestamped energy/dynamics evidence for audio analysis",
    ]

    input_schema = {
        "type": "object",
        "required": ["input_path"],
        "properties": {
            "input_path": {
                "type": "string",
                "description": "Audio file path.",
            },
            "output_path": {
                "type": "string",
                "description": "Optional JSON file for the segment analysis.",
            },
            "max_segments": {
                "type": "integer",
                "default": 12,
                "description": "Cap on detected musical segments (longer files merge).",
            },
            "sr": {
                "type": "integer",
                "default": 22050,
                "description": "Analysis sample rate.",
            },
        },
    }

    output_schema = {
        "type": "object",
        "properties": {
            "technical": {"type": "object"},
            "segments": {"type": "array"},
            "coverage": {"type": "number"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=2, ram_mb=2048, disk_mb=500, network_required=False
    )
    retry_policy = RetryPolicy(max_retries=0)
    idempotency_key_fields = ["input_path"]
    side_effects = []
    fallback = "audio_energy"
    user_visible_verification = [
        "Tap-check BPM against perceived tempo",
        "Verify segment boundaries align with audible musical changes",
    ]

    def get_status(self) -> ToolStatus:
        """Available when ffmpeg exists and librosa is importable."""
        try:
            self.check_dependencies()
        except Exception:
            return ToolStatus.UNAVAILABLE
        try:
            import librosa  # noqa: F401

            return ToolStatus.AVAILABLE
        except ImportError:
            return ToolStatus.UNAVAILABLE

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        return 60.0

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

        start = time.time()
        try:
            import librosa
            import numpy as np
        except ImportError as exc:
            return ToolResult(
                success=False,
                error=f"Missing dependency librosa: {exc}. " + self.install_instructions,
            )

        sr = int(inputs.get("sr", 22050))
        max_segments = int(inputs.get("max_segments", 12))

        try:
            y, _ = librosa.load(str(input_path), sr=sr, mono=True)
            if y.size == 0:
                return ToolResult(success=False, error="Audio file is empty.")
            duration = float(len(y)) / sr

            # --- Global descriptors ---
            tempo = librosa.beat.tempo(y=y, sr=sr)[0]
            beat_times = librosa.beat.beat_times(y=y, sr=sr)
            key_candidates = self._detect_key(y, sr)
            rms = librosa.feature.rms(y=y)[0]
            spectral_centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
            dynamic_range = float(
                np.percentile(rms, 95) - np.percentile(rms, 5)
            ) if rms.size else 0.0

            # --- Musical segmentation (agglomerative on MFCC deltas) ---
            segments = self._segment_music(y, sr, duration, max_segments)

            # --- Coverage & overlap checks ---
            coverage = self._coverage(segments, duration)
            overlaps = self._overlaps(segments)

            technical = {
                "duration_seconds": round(duration, 3),
                "bpm": round(float(tempo), 2),
                "beat_count": int(len(beat_times)),
                "key_candidates": key_candidates,
                "spectral_centroid_hz": round(spectral_centroid, 2),
                "dynamic_range_db": round(dynamic_range, 2),
                "segments_detected": len(segments),
                "overlap_detected": len(overlaps) > 0,
                "producer_tool": self.name,
                "producer_version": self.version,
            }
        except Exception as exc:
            return ToolResult(success=False, error=f"Analysis failed: {exc}")

        elapsed = time.time() - start
        data = {
            "technical": technical,
            "segments": segments,
            "coverage": coverage,
            "overlaps": overlaps,
        }
        if inputs.get("output_path"):
            try:
                import json

                out = Path(inputs["output_path"])
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                data["output_path"] = str(out)
            except Exception as exc:  # pragma: no cover - IO edge
                return ToolResult(success=False, error=f"Failed to write output: {exc}")
        return ToolResult(
            success=True,
            data=data,
            duration_seconds=round(elapsed, 2),
        )

    # ------------------------------------------------------------------

    def _detect_key(self, y: Any, sr: int) -> list[str]:
        """Return top key candidates via Krumhansl-Schmuckler on chroma."""
        import numpy as np

        chroma = np.abs(_safe_chroma(y, sr))
        if chroma.size == 0:
            return ["unknown"]
        chroma_mean = np.mean(chroma, axis=1)
        chroma_mean = chroma_mean / (np.linalg.norm(chroma_mean) + 1e-9)
        profiles = np.stack(
            [np.roll(KS_MAJOR, i) for i in range(12)]
            + [np.roll(KS_MINOR, i) for i in range(12)]
        )
        scores = profiles @ chroma_mean
        top_idx = np.argsort(scores)[::-1][:3]
        candidates = []
        for idx in top_idx:
            if idx < 12:
                candidates.append(f"{NOTE_NAMES[idx]} major")
            else:
                candidates.append(f"{NOTE_NAMES[idx - 12]} minor")
        return candidates

    def _segment_music(
        self, y: Any, sr: int, duration: float, max_segments: int
    ) -> list[dict[str, Any]]:
        """Boundaries via agglomerative clustering on MFCCs, with energy fill."""
        import numpy as np

        hop = 512
        mfcc = _safe_mfcc(y, sr, hop=hop)
        boundaries = [0.0]
        if mfcc is not None and mfcc.shape[1] > 4:
            from sklearn.cluster import AgglomerativeClustering

            try:
                n_clusters = min(max_segments, mfcc.shape[1])
                model = AgglomerativeClustering(
                    n_clusters=n_clusters, metric="cosine", linkage="average"
                )
                labels = model.fit_predict(mfcc.T)
                # A boundary at every label change (start of a new cluster run).
                for i in range(1, len(labels)):
                    if labels[i] != labels[i - 1]:
                        boundaries.append(round(i * hop / sr, 3))
            except Exception:
                # sklearn missing or degenerate input — uniform split fallback.
                step = duration / min(max_segments, 4)
                boundaries = [round(i * step, 3) for i in range(1, int(duration / step) + 1)]
        if not boundaries or boundaries[-1] < duration - 1e-6:
            boundaries.append(round(duration, 3))

        rms = _safe_rms(y, hop=hop)
        segments = []
        for i in range(len(boundaries) - 1):
            b_start, b_end = boundaries[i], boundaries[i + 1]
            if b_end - b_start < 0.05:
                continue
            energy = float(rms[int(b_start * sr / hop): int(b_end * sr / hop)].mean()) if rms.size else 0.0
            segments.append(
                {
                    "start": b_start,
                    "end": b_end,
                    "layers": ["music"],
                    "bpm": None,
                    "key_candidates": [],
                    "instrumentation": [],
                    "mood": [],
                    "narrative_function": None,
                    "evidence": {
                        "mean_rms": round(energy, 6),
                        "source": "librosa",
                        "producer_tool": self.name,
                        "producer_version": self.version,
                    },
                    "confidence": 0.9,
                }
            )
        return segments

    @staticmethod
    def _coverage(segments: list[dict[str, Any]], duration: float) -> float:
        if not segments or duration <= 0:
            return 0.0
        covered = sum(max(0.0, s["end"] - s["start"]) for s in segments)
        return round(min(1.0, covered / duration), 4)

    @staticmethod
    def _overlaps(segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
        overlaps = []
        prev_end = -1.0
        for s in segments:
            if s["start"] < prev_end - 1e-6:
                overlaps.append(
                    {"start": s["start"], "end": prev_end, "kind": "illegal_overlap"}
                )
            prev_end = max(prev_end, s["end"])
        return overlaps


# ----------------------------------------------------------------------
# Safe librosa wrappers (guard against empty/degenerate input)
# ----------------------------------------------------------------------


def _safe_chroma(y: Any, sr: int) -> Any:
    import numpy as np

    try:
        import librosa

        return librosa.feature.chroma_cqt(y=y, sr=sr)
    except Exception:
        return np.zeros((12, 1))


def _safe_mfcc(y: Any, sr: int, hop: int) -> Any:
    import numpy as np

    try:
        import librosa

        return librosa.feature.mfcc(y=y, sr=sr, hop_length=hop, n_mfcc=13)
    except Exception:
        return np.zeros((13, 1))


def _safe_rms(y: Any, hop: int) -> Any:
    import numpy as np

    try:
        import librosa

        return librosa.feature.rms(y=y, hop_length=hop)[0]
    except Exception:
        return np.zeros(1)
