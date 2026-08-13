"""Optional cloud visual understanding backend using DashScope Qwen-VL.

Feature-gated by explicit configuration: only runs when ``DASHSCOPE_API_KEY``
is set AND the caller passes ``allow_cloud=True``. Uses the DashScope
multimodal-generation endpoint with base64 inline media — no OSS upload
required for images or frame batches.

Video files are supported only when the input is an http(s) URL (DashScope
ingests remote video URLs directly); local video files must be decomposed to
frames first (see the decompose stage), which is also the privacy-friendlier
path.
"""

from __future__ import annotations

import base64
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
DEFAULT_MODEL = "qwen-vl-max"

ENDPOINT = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"


class QwenVideoUnderstand(BaseTool):
    name = "qwen_video_understand"
    version = "0.1.0"
    tier = ToolTier.ANALYZE
    capability = "analysis"
    provider = "dashscope"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.STOCHASTIC
    runtime = ToolRuntime.API

    dependencies = ["env:DASHSCOPE_API_KEY"]
    install_instructions = (
        "Set DASHSCOPE_API_KEY in .env, optionally set QWEN_VIDEO_MODEL "
        "(default qwen-vl-max). This backend sends media to Alibaba Cloud — "
        "only enable when the user's privacy contract allows cloud upload."
    )
    agent_skills = ["dashscope"]

    capabilities = [
        "video_understanding",
        "visual_analysis",
        "scene_description",
        "visual_qa",
    ]
    supports = {
        "cloud_upload": True,
        "feature_gated": True,
        "frame_batch": True,
        "base64_inline": True,
    }
    best_for = [
        "visual cross-check when DashScope key is available and cloud permitted",
        "scene and frame understanding with Qwen-VL",
    ]

    input_schema = {
        "type": "object",
        "required": ["input_path", "allow_cloud"],
        "properties": {
            "input_path": {
                "type": "string",
                "description": (
                    "Image file, directory of frame images, or an http(s) video URL."
                ),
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
            "model": {"type": "string", "description": "Overrides QWEN_VIDEO_MODEL."},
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
    side_effects = ["sends media to Alibaba Cloud for analysis"]
    fallback = "gemini_video_understand"
    user_visible_verification = [
        "Confirm cloud upload was explicitly permitted before running",
        "Spot-check descriptions against actual frames",
    ]

    def get_status(self) -> ToolStatus:
        """Available only when DASHSCOPE_API_KEY is present."""
        return ToolStatus.AVAILABLE if os.environ.get("DASHSCOPE_API_KEY") else ToolStatus.UNAVAILABLE

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        """Rough per-frame token estimate; Qwen-VL pricing varies by tier."""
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
                    "to DashScope."
                ),
            )
        if not os.environ.get("DASHSCOPE_API_KEY"):
            return ToolResult(
                success=False,
                error="DASHSCOPE_API_KEY not set. " + self.install_instructions,
            )

        input_path = Path(inputs["input_path"])
        model_name = (
            inputs.get("model") or os.environ.get("QWEN_VIDEO_MODEL") or DEFAULT_MODEL
        )
        task = inputs.get("task", "describe")
        query = inputs.get("query")
        if task == "qa" and not query:
            return ToolResult(success=False, error="Query is required for 'qa' mode.")

        start = time.time()
        prompt = self._build_prompt(task, query, inputs)

        try:
            if str(input_path).startswith(("http://", "https://")):
                content = [{"video": str(input_path)}, {"text": prompt}]
            elif input_path.is_dir():
                content = self._frames_to_content(input_path, inputs.get("max_frames", 5), prompt)
            elif input_path.suffix.lower() in IMAGE_EXTENSIONS:
                content = self._image_to_content(input_path, prompt)
            else:
                return ToolResult(
                    success=False,
                    error=(
                        f"Unsupported input: {input_path}. Support: image file, frame "
                        "directory, or http(s) video URL. Local video files must be "
                        "decomposed to frames first."
                    ),
                )
            text = self._call_dashscope(model_name, content)
        except Exception as exc:
            return ToolResult(success=False, error=f"DashScope analysis failed: {exc}")

        elapsed = time.time() - start
        results = [{"frame_index": 0, "description": text, "input": str(input_path), "confidence": None}]
        data = {
            "results": results,
            "summary": text[:300],
            "model": model_name,
            "frame_count": 1,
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

    def _frames_to_content(self, frame_dir: Path, max_frames: int, prompt: str) -> list[dict[str, str]]:
        frames = sorted(
            p for p in frame_dir.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS
        )[:max_frames]
        if not frames:
            raise ValueError("No image frames found in the input directory.")
        content: list[dict[str, str]] = []
        for p in frames:
            content.append({"image": self._image_data_url(p)})
        content.append({"text": prompt})
        return content

    def _image_to_content(self, image_path: Path, prompt: str) -> list[dict[str, str]]:
        return [{"image": self._image_data_url(image_path)}, {"text": prompt}]

    @staticmethod
    def _image_data_url(image_path: Path) -> str:
        mime = (
            "image/jpeg"
            if image_path.suffix.lower() in (".jpg", ".jpeg")
            else "image/png"
        )
        b64 = base64.b64encode(image_path.read_bytes()).decode()
        return f"data:{mime};base64,{b64}"

    def _call_dashscope(self, model_name: str, content: list[dict[str, str]]) -> str:
        import requests

        payload = {
            "model": model_name,
            "input": {"messages": [{"role": "user", "content": content}]},
        }
        headers = {
            "Authorization": f"Bearer {os.environ['DASHSCOPE_API_KEY']}",
            "Content-Type": "application/json",
        }
        resp = requests.post(ENDPOINT, json=payload, headers=headers, timeout=300)
        resp.raise_for_status()
        data = resp.json()
        choices = data.get("output", {}).get("choices", [])
        if not choices:
            raise RuntimeError(f"DashScope returned no choices: {data}")
        return choices[0]["message"]["content"][0]["text"].strip()
