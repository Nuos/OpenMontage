"""Optional cloud visual understanding backend using Google Gemini.

Feature-gated by explicit configuration: only runs when ``GEMINI_API_KEY``
(or ``GOOGLE_API_KEY``) is set AND the caller passes ``allow_cloud=True`` /
an intake privacy contract permits cloud upload. Uses the ``google-genai``
client (already a core dependency of OpenMontage).

Video files are uploaded through the Files API and passed as a File part;
frame directories are batched as inline image parts (no persistent upload).
"""

from __future__ import annotations

import os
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

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm", ".mkv"}

DEFAULT_MODEL = "gemini-2.5-flash"


class GeminiVideoUnderstand(BaseTool):
    name = "gemini_video_understand"
    version = "0.1.0"
    tier = ToolTier.ANALYZE
    capability = "analysis"
    provider = "google"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.STOCHASTIC
    runtime = ToolRuntime.API

    dependencies = ["env:GEMINI_API_KEY"]
    install_instructions = (
        "Set GEMINI_API_KEY (or GOOGLE_API_KEY) in .env, optionally set "
        "GEMINI_VIDEO_MODEL (default gemini-2.5-flash). This backend uploads "
        "media to Google — only enable when the user's privacy contract "
        "allows cloud upload."
    )
    agent_skills = ["gemini-omni", "video-understanding"]

    capabilities = [
        "video_understanding",
        "visual_analysis",
        "scene_description",
        "visual_qa",
    ]
    supports = {
        "cloud_upload": True,
        "feature_gated": True,
        "direct_video": True,
        "frame_batch": True,
    }
    best_for = [
        "direct video cross-check when cloud is permitted",
        "high-quality scene and frame understanding",
    ]

    input_schema = {
        "type": "object",
        "required": ["input_path", "allow_cloud"],
        "properties": {
            "input_path": {
                "type": "string",
                "description": "Video file, image file, or directory of frame images.",
            },
            "allow_cloud": {
                "type": "boolean",
                "description": "Must be true; mirrors the intake privacy contract.",
            },
            "task": {
                "type": "string",
                "enum": ["describe", "qa", "classify"],
                "default": "describe",
            },
            "query": {"type": "string"},
            "scene_id": {"type": "string"},
            "max_frames": {"type": "integer", "default": 5},
            "five_aspects": {"type": "boolean", "default": False},
            "model": {"type": "string", "description": "Overrides GEMINI_VIDEO_MODEL."},
            "output_path": {"type": "string"},
        },
    }

    output_schema = {
        "type": "object",
        "properties": {
            "results": {"type": "array"},
            "summary": {"type": "string"},
            "model": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1, ram_mb=512, disk_mb=200, network_required=True
    )
    retry_policy = RetryPolicy(max_retries=2, backoff_seconds=3.0)
    idempotency_key_fields = ["input_path", "task", "query", "scene_id"]
    side_effects = ["uploads media to Google for analysis"]
    fallback = "qwen_video_understand"
    user_visible_verification = [
        "Confirm cloud upload was explicitly permitted before running",
        "Spot-check descriptions against actual frames",
    ]

    @staticmethod
    def _get_api_key() -> str | None:
        return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")

    def get_status(self) -> ToolStatus:
        """Available only when a Google API key is present."""
        return ToolStatus.AVAILABLE if self._get_api_key() else ToolStatus.UNAVAILABLE

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        """Rough per-frame token estimate; Gemini pricing varies by tier."""
        return round(max(0.002 * inputs.get("max_frames", 5), 0.005), 4)

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        return inputs.get("max_frames", 5) * 2.5

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        if not inputs.get("allow_cloud"):
            return ToolResult(
                success=False,
                error=(
                    "Cloud backend blocked: allow_cloud must be true and the intake "
                    "privacy contract must permit cloud upload before media is sent "
                    "to Google."
                ),
            )
        api_key = self._get_api_key()
        if not api_key:
            return ToolResult(
                success=False,
                error="GEMINI_API_KEY / GOOGLE_API_KEY not set. " + self.install_instructions,
            )

        input_path = Path(inputs["input_path"])
        if not input_path.exists():
            return ToolResult(success=False, error=f"Input file not found: {input_path}")

        model_name = (
            inputs.get("model")
            or os.environ.get("GEMINI_VIDEO_MODEL")
            or DEFAULT_MODEL
        )
        task = inputs.get("task", "describe")
        query = inputs.get("query")
        if task == "qa" and not query:
            return ToolResult(success=False, error="Query is required for 'qa' mode.")

        start = time.time()
        try:
            from google import genai
            from google.genai import types as genai_types
        except ImportError as exc:
            return ToolResult(
                success=False,
                error=f"Missing dependency google-genai: {exc}",
            )

        client = genai.Client(api_key=api_key)
        prompt = self._build_prompt(task, query, inputs)

        try:
            if input_path.is_dir():
                results = self._analyze_frames(client, model_name, input_path, prompt, task)
            elif input_path.suffix.lower() in IMAGE_EXTENSIONS:
                results = self._analyze_single_image(client, model_name, input_path, prompt, task)
            elif input_path.suffix.lower() in VIDEO_EXTENSIONS:
                results = self._analyze_video(client, model_name, input_path, prompt, task)
            else:
                return ToolResult(
                    success=False,
                    error=(
                        f"Unsupported file type: {input_path.suffix}. Supported: "
                        f"{sorted(VIDEO_EXTENSIONS | IMAGE_EXTENSIONS)} or a frame directory"
                    ),
                )
        except Exception as exc:
            return ToolResult(success=False, error=f"Gemini analysis failed: {exc}")

        elapsed = time.time() - start
        summary = " | ".join(
            r.get("description", "")[:300] for r in results[:3]
        ) if results else "No results."
        data = {
            "results": results,
            "summary": summary,
            "model": model_name,
            "frame_count": len(results),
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
            cost_usd=self.estimate_cost(inputs),
            duration_seconds=round(elapsed, 2),
            model=model_name,
        )

    # ------------------------------------------------------------------

    def _build_prompt(self, task: str, query: str | None, inputs: dict[str, Any]) -> str:
        if task == "qa":
            return f"Answer the question about the media. Question: {query}"
        if task == "classify":
            return (
                "Classify the scene type into one of: indoor, outdoor, landscape, "
                "cityscape, portrait, action, close-up, aerial, night, studio, "
                "nature, urban, abstract, text-overlay. Reply with the label and "
                "a one-line reason."
            )
        if inputs.get("five_aspects"):
            return (
                "Analyze the media with the OpenMontage five-aspect spec: 1. Subject "
                "(identity, count, role, appearance, costume, anchors); 2. Subject "
                "Motion (actions, interactions, gesture, expression); 3. Scene "
                "(setting, time, weather, lighting, props; overlays listed "
                "separately); 4. Spatial Framing (shot size, position, "
                "foreground/mid/background, camera height); 5. Camera (speed, lens, "
                "angle, focus/DoF, steadiness, movement). Use N/A for inapplicable "
                "aspects. Separate observed facts from interpretations."
            )
        return "Describe the media in detail: subjects, scene, and camera."

    def _request_text(self, response: Any) -> str:
        return (response.text or "").strip()

    def _analyze_video(
        self, client: Any, model_name: str, video_path: Path, prompt: str, task: str
    ) -> list[dict[str, Any]]:
        uploaded = client.files.upload(path=str(video_path))
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[uploaded, prompt],
            )
            text = self._request_text(response)
            return [
                {
                    "frame_index": 0,
                    "description": text,
                    "input": str(video_path),
                    "confidence": None,
                }
            ]
        finally:
            try:
                client.files.delete(name=uploaded.name)
            except Exception:
                pass

    def _analyze_single_image(
        self, client: Any, model_name: str, image_path: Path, prompt: str, task: str
    ) -> list[dict[str, Any]]:
        from PIL import Image

        image = Image.open(image_path)
        response = client.models.generate_content(
            model=model_name,
            contents=[image, prompt],
        )
        text = self._request_text(response)
        return [{"frame_index": 0, "description": text, "input": str(image_path), "confidence": None}]

    def _analyze_frames(
        self, client: Any, model_name: str, frame_dir: Path, prompt: str, task: str
    ) -> list[dict[str, Any]]:
        from PIL import Image

        frames = sorted(
            p for p in frame_dir.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS
        )
        max_frames = 5
        frames = frames[:max_frames]
        if not frames:
            return []
        images = [Image.open(p) for p in frames]
        response = client.models.generate_content(
            model=model_name,
            contents=[*images, prompt],
        )
        text = self._request_text(response)
        return [
            {
                "frame_index": i,
                "frame_path": str(p),
                "description": text,
                "confidence": None,
            }
            for i, p in enumerate(frames)
        ]
