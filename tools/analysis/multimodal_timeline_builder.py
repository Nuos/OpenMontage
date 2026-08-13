"""Deterministic multimodal timeline builder.

Joins visual_analysis, audio_music_analysis and dialogue_analysis artifacts
onto one canonical timebase (seconds) and produces a schema-valid
``multimodal_timeline`` artifact. This tool is intentionally free of LLM
inference: scene intervals form the beat skeleton, dialogue and music
segments are attached by temporal overlap, relations (character<->speaker,
scene<->location) are assembled from explicit IDs, and any conflict or gap
lands in ``uncertainty_register`` for the agent to resolve. Narrative
functions not already declared upstream are marked ``unclassified`` so the
fusion stage is forced to label them from evidence.
"""

from __future__ import annotations

import json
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

ARTIFACT_VERSION = "1.0"
EPS = 1e-6


class MultimodalTimelineBuilder(BaseTool):
    name = "multimodal_timeline_builder"
    version = "0.1.0"
    tier = ToolTier.ANALYZE
    capability = "analysis"
    provider = "deterministic"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.DETERMINISTIC
    runtime = ToolRuntime.LOCAL

    dependencies: list[str] = []
    install_instructions = "No dependencies. Pure Python timebase joins."
    agent_skills = []

    capabilities = [
        "timeline_fusion",
        "timebase_alignment",
        "coverage_check",
        "evidence_joins",
        "conflict_detection",
    ]
    supports = {
        "local_only": True,
        "deterministic": True,
        "schema_valid_output": True,
        "no_llm_inference": True,
    }
    best_for = [
        "fusing visual/audio/dialogue artifacts onto one timeline",
        "coverage and overlap checks before the report stage",
    ]

    input_schema = {
        "type": "object",
        "required": ["visual_analysis", "audio_music_analysis", "dialogue_analysis"],
        "properties": {
            "visual_analysis": {
                "type": "string",
                "description": "Path to visual_analysis.json (or inline JSON string).",
            },
            "audio_music_analysis": {
                "type": "string",
                "description": "Path to audio_music_analysis.json (or inline JSON string).",
            },
            "dialogue_analysis": {
                "type": "string",
                "description": "Path to dialogue_analysis.json (or inline JSON string).",
            },
            "duration_seconds": {
                "type": "number",
                "description": "Source video duration. Defaults to the max end across artifacts.",
            },
            "project_id": {"type": "string", "description": "Owning project id."},
            "output_path": {
                "type": "string",
                "description": "Where to write the multimodal_timeline artifact JSON.",
            },
        },
    }

    output_schema = {
        "type": "object",
        "properties": {
            "timeline": {"type": "object"},
            "coverage": {"type": "number"},
            "overlaps": {"type": "array"},
            "uncertainty_count": {"type": "integer"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1, ram_mb=512, disk_mb=100, network_required=False
    )
    retry_policy = RetryPolicy(max_retries=0)
    idempotency_key_fields = ["visual_analysis", "audio_music_analysis", "dialogue_analysis"]
    side_effects = []
    fallback = None
    user_visible_verification = [
        "Verify timeline coverage >= 0.99 and no illegal overlaps",
        "Spot-check a beat's evidence_refs against upstream artifacts",
    ]

    def get_status(self) -> ToolStatus:
        """Always available — pure local Python."""
        return ToolStatus.AVAILABLE

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        return 1.0

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        try:
            visual = self._load(inputs["visual_analysis"])
            audio = self._load(inputs["audio_music_analysis"])
            dialogue = self._load(inputs["dialogue_analysis"])
        except KeyError as exc:
            return ToolResult(
                success=False,
                error=f"Missing required input: {exc}",
            )
        except Exception as exc:
            return ToolResult(success=False, error=f"Failed to load inputs: {exc}")

        start = time.time()
        try:
            timeline, coverage, overlap_count = self._build_timeline(
                visual, audio, dialogue, inputs
            )
            jsonschema_ok = self._validate_against_schema(timeline)
        except Exception as exc:
            return ToolResult(success=False, error=f"Timeline build failed: {exc}")

        elapsed = time.time() - start
        data = {
            "timeline": timeline,
            "coverage": coverage,
            "overlaps": overlap_count,
            "uncertainty_count": len(timeline["uncertainty_register"]),
            "schema_valid": jsonschema_ok,
        }
        if inputs.get("output_path"):
            try:
                out = Path(inputs["output_path"])
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(
                    json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                data["output_path"] = str(out)
            except Exception as exc:  # pragma: no cover - IO edge
                return ToolResult(success=False, error=f"Failed to write output: {exc}")
        return ToolResult(
            success=True,
            data=data,
            duration_seconds=round(elapsed, 2),
        )

    # ------------------------------------------------------------------
    # Input loading
    # ------------------------------------------------------------------

    @staticmethod
    def _load(value: str) -> dict[str, Any]:
        """Accept either a file path or an inline JSON string."""
        if not isinstance(value, str):
            return value
        stripped = value.strip()
        if stripped.startswith("{"):
            return json.loads(stripped)
        return json.loads(Path(value).read_text(encoding="utf-8"))

    @staticmethod
    def _validate_against_schema(timeline: dict[str, Any]) -> bool:
        """Best-effort schema check; never blocks the deterministic output."""
        try:
            from schemas.artifacts import validate_artifact

            validate_artifact("multimodal_timeline", timeline)
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Timeline construction
    # ------------------------------------------------------------------

    def _build_timeline(
        self,
        visual: dict[str, Any],
        audio: dict[str, Any],
        dialogue: dict[str, Any],
        inputs: dict[str, Any],
    ) -> tuple[dict[str, Any], float, int]:
        scenes = visual.get("scenes", [])
        audio_segments = audio.get("segments", [])
        dialogue_segments = dialogue.get("segments", [])
        characters = visual.get("characters", [])
        locations = visual.get("locations", [])

        duration = inputs.get("duration_seconds")
        if not duration:
            ends = [s.get("end", 0) for s in scenes]
            ends += [s.get("end", 0) for s in audio_segments]
            ends += [s.get("end", 0) for s in dialogue_segments]
            duration = max(ends, default=0.0)

        beats: list[dict[str, Any]] = []
        uncertainty: list[dict[str, Any]] = []
        relations: list[dict[str, Any]] = []

        # --- Beat skeleton from scenes ---
        skeleton = scenes or [{"scene_id": "scene_000", "start": 0.0, "end": duration}]
        for idx, scene in enumerate(skeleton):
            s_start = float(scene.get("start", 0.0))
            s_end = float(scene.get("end", s_start))
            beat = {
                "beat_id": f"beat_{idx:04d}",
                "start": round(s_start, 3),
                "end": round(s_end, 3),
                "scene_ids": [scene.get("scene_id", f"scene_{idx:03d}")],
                "characters": list(scene.get("characters", [])) if "characters" in scene else [],
                "dialogue_ids": [],
                "music_segment_ids": [],
                "narrative_function": scene.get("narrative_function", "unclassified"),
                "summary": scene.get("summary", ""),
                "evidence_refs": [
                    {
                        "kind": "visual",
                        "scene_id": scene.get("scene_id", f"scene_{idx:03d}"),
                        "start": s_start,
                        "end": s_end,
                    }
                ],
                "confidence": float(scene.get("confidence", 0.8)),
            }
            # Attach upstream evidence_refs verbatim when present.
            for ref in scene.get("evidence_refs", []) or []:
                if ref not in beat["evidence_refs"]:
                    beat["evidence_refs"].append(ref)
            beats.append(beat)

        # --- Attach dialogue segments by temporal overlap ---
        for seg_idx, seg in enumerate(dialogue_segments):
            seg_id = seg.get("segment_id") or f"dialogue_{seg_idx:04d}"
            hits = self._overlapping_beats(beats, seg)
            if not hits:
                uncertainty.append(
                    {
                        "kind": "orphan_dialogue",
                        "dialogue_id": seg_id,
                        "start": seg.get("start"),
                        "end": seg.get("end"),
                        "note": "dialogue segment overlaps no scene beat",
                    }
                )
                continue
            for beat in hits:
                beat["dialogue_ids"].append(seg_id)
                beat["evidence_refs"].append(
                    {"kind": "dialogue", "dialogue_id": seg_id}
                )

        # --- Attach music segments by temporal overlap ---
        for mus_idx, seg in enumerate(audio_segments):
            seg_id = seg.get("segment_id") or f"music_{mus_idx:04d}"
            hits = self._overlapping_beats(beats, seg)
            if not hits:
                continue
            for beat in hits:
                beat["music_segment_ids"].append(seg_id)
                beat["evidence_refs"].append(
                    {"kind": "audio", "music_segment_id": seg_id}
                )

        # --- Relations ---
        # character <-> speaker alignment (only when dialogue is explicit about it)
        speaker_clusters: dict[str, str] = {}
        for seg in dialogue_segments:
            sid = seg.get("speaker_id")
            if not sid:
                continue
            for char in characters:
                cluster = char.get("character_cluster_id") or char.get("character_id")
                if not cluster:
                    continue
                if str(sid) == str(cluster):
                    speaker_clusters[sid] = cluster
        for sid, cluster in speaker_clusters.items():
            relations.append(
                {
                    "kind": "speaker_to_character",
                    "speaker_id": sid,
                    "character_cluster_id": cluster,
                    "confidence": 0.9,
                    "evidence": "explicit id match in dialogue_analysis/visual_analysis",
                }
            )

        # scene <-> location
        for scene in skeleton:
            loc = scene.get("location_id") or scene.get("location")
            if loc:
                relations.append(
                    {
                        "kind": "scene_to_location",
                        "scene_id": scene.get("scene_id"),
                        "location_id": loc,
                        "confidence": float(scene.get("confidence", 0.8)),
                    }
                )

        # --- Speaker/character mapping conflicts ---
        visual_cluster_ids = {
            c.get("character_cluster_id") or c.get("character_id")
            for c in characters if c.get("character_cluster_id") or c.get("character_id")
        }
        for seg in dialogue_segments:
            sid = seg.get("speaker_id")
            if not sid or sid == "unknown":
                continue
            if str(sid) not in speaker_clusters and visual_cluster_ids:
                uncertainty.append(
                    {
                        "kind": "unmapped_speaker",
                        "speaker_id": sid,
                        "note": (
                            "speaker_id has no matching visual character cluster; "
                            "left unresolved rather than guessed"
                        ),
                    }
                )

        # --- Coverage & overlap checks ---
        coverage = self._coverage(beats, float(duration))
        overlap_count = 0
        beats.sort(key=lambda b: b["start"])
        prev_end = -1.0
        for beat in beats:
            if beat["start"] < prev_end - EPS:
                overlap_count += 1
                uncertainty.append(
                    {
                        "kind": "illegal_beat_overlap",
                        "beat_id": beat["beat_id"],
                        "start": beat["start"],
                        "end": beat["end"],
                    }
                )
            prev_end = max(prev_end, beat["end"])
        if coverage < 0.99:
            uncertainty.append(
                {
                    "kind": "coverage_gap",
                    "coverage": coverage,
                    "note": (
                        "beat union covers less than 99% of the source duration; "
                        "decompose stage should re-check scene extraction"
                    ),
                }
            )

        # --- Strip private builder fields from the canonical artifact ---
        for beat in beats:
            beat.pop("_coverage", None)
            beat.pop("_illegal_overlap", None)

        return (
            {
                "version": ARTIFACT_VERSION,
                "duration_seconds": round(float(duration), 3),
                "beats": beats,
                "relations": relations,
                "uncertainty_register": uncertainty,
            },
            coverage,
            overlap_count,
        )

    @staticmethod
    def _overlapping_beats(beats: list[dict[str, Any]], seg: dict[str, Any]) -> list[dict[str, Any]]:
        s = float(seg.get("start", 0.0))
        e = float(seg.get("end", s))
        return [
            b for b in beats
            if s < b["end"] - EPS and e > b["start"] + EPS
        ]

    @staticmethod
    def _coverage(beats: list[dict[str, Any]], duration: float) -> float:
        if duration <= 0:
            return 0.0
        merged: list[tuple[float, float]] = []
        for b in sorted(beats, key=lambda x: x["start"]):
            s, e = b["start"], b["end"]
            if merged and s <= merged[-1][1] + EPS:
                merged[-1] = (merged[-1][0], max(merged[-1][1], e))
            else:
                merged.append((s, e))
        covered = sum(max(0.0, e - s) for s, e in merged)
        return round(min(1.0, covered / duration), 4)
