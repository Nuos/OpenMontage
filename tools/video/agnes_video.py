"""Agnes AI video generation provider."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from tools import agnes_client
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


class AgnesVideo(BaseTool):
    name = "agnes_video"
    version = "0.2.0"
    tier = ToolTier.GENERATE
    capability = "video_generation"
    provider = "agnes-ai"
    stability = ToolStability.EXPERIMENTAL
    execution_mode = ExecutionMode.ASYNC
    determinism = Determinism.STOCHASTIC
    runtime = ToolRuntime.API

    dependencies = []
    install_instructions = (
        "Set AGNES_API_KEY in the project .env, shell environment, or Hermes ~/.hermes/.env.\n"
        "Agnes API base defaults to https://apihub.agnes-ai.com/v1."
    )
    agent_skills = ["agnes-ai-stable-i2v", "ai-video-gen"]

    capabilities = ["text_to_video", "image_to_video", "keyframes"]
    supports = {
        "text_to_video": True,
        "image_to_video": True,
        "keyframes": True,
        "native_audio": False,
        "public_image_urls_required": True,
        "rate_limit_rpm": 1,
        "poll_rate_limit_rpm": 8,
    }
    best_for = [
        "Agnes AI text-to-video and image-to-video clips",
        "stable ti2vid shots from public HTTPS keyframes",
        "same-subject keyframe transitions with strict identity locks",
    ]
    not_good_for = [
        "private local image files without public hosting",
        "parallel batch submission",
        "generated audio or music",
    ]
    fallback_tools = ["seedance_video", "kling_video", "veo_video", "wan_video"]

    input_schema = {
        "type": "object",
        "required": ["prompt"],
        "properties": {
            "prompt": {"type": "string"},
            "operation": {
                "type": "string",
                "enum": ["text_to_video", "image_to_video", "keyframes"],
                "default": "text_to_video",
            },
            "model": {"type": "string", "default": "agnes-video-v2.0"},
            "image_url": {
                "type": "string",
                "description": "Public HTTPS source image for image_to_video.",
            },
            "image_urls": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Public HTTPS keyframe URLs. Keyframes mode supports up to 3.",
            },
            "width": {"type": "integer", "default": 1152},
            "height": {"type": "integer", "default": 768},
            "duration_seconds": {"type": "number", "default": 6},
            "num_frames": {"type": "integer"},
            "frame_rate": {"type": "integer", "default": 24},
            "negative_prompt": {"type": "string"},
            "seed": {"type": "integer"},
            "num_inference_steps": {"type": "integer", "minimum": 1},
            "output_path": {"type": "string", "default": "agnes_output.mp4"},
            "poll": {"type": "boolean", "default": True},
            "poll_interval_seconds": {"type": "integer", "default": 30},
            "max_wait_seconds": {"type": "integer", "default": 1800},
            "request_timeout_seconds": {"type": "integer", "default": 600},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1, ram_mb=512, vram_mb=0, disk_mb=1000, network_required=True
    )
    retry_policy = RetryPolicy(max_retries=0, backoff_seconds=65, retryable_errors=["rate_limit", "timeout"])
    idempotency_key_fields = ["prompt", "operation", "image_url", "image_urls", "num_frames", "model"]
    side_effects = ["writes video file to output_path", "calls Agnes AI API"]
    user_visible_verification = ["Inspect generated clip for identity stability, motion quality, and artifacts"]

    def get_status(self) -> ToolStatus:
        return ToolStatus.AVAILABLE if agnes_client.has_api_key() else ToolStatus.UNAVAILABLE

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        # Agnes public pricing was not encoded in local docs. Keep explicit zero
        # estimate so proposal stages do not invent a dollar amount.
        return 0.0

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        operation = inputs.get("operation", "text_to_video")
        return 1200.0 if operation == "keyframes" else 600.0

    def dry_run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        payload = self._build_payload(inputs)
        return {
            "tool": self.name,
            "status": self.get_status().value,
            "would_execute": True,
            "estimated_cost_usd": self.estimate_cost(inputs),
            "estimated_runtime_seconds": self.estimate_runtime(inputs),
            "payload": {**payload, "prompt": "[redacted prompt]"},
        }

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        if not agnes_client.has_api_key():
            return ToolResult(success=False, error="AGNES_API_KEY not set. " + self.install_instructions)

        start = time.time()
        payload = self._build_payload(inputs)
        output_path = Path(inputs.get("output_path", "agnes_output.mp4"))
        request_timeout = int(inputs.get("request_timeout_seconds", 600))

        try:
            submit_data = agnes_client.post_json("videos", payload, timeout=request_timeout)
            task_id = agnes_client.find_task_id(submit_data)
            video_id = agnes_client.find_video_id(submit_data)
            if not task_id and not video_id:
                return ToolResult(
                    success=False,
                    error="Agnes AI video submission returned no task id.",
                    data={"response": submit_data},
                    duration_seconds=round(time.time() - start, 2),
                    model=payload["model"],
                )

            if not inputs.get("poll", True):
                return ToolResult(
                    success=True,
                    data={
                        "provider": self.provider,
                        "model": payload["model"],
                        "task_id": task_id,
                        "video_id": video_id,
                        "status": "submitted",
                        "poll_required": True,
                    },
                    cost_usd=self.estimate_cost(inputs),
                    duration_seconds=round(time.time() - start, 2),
                    model=payload["model"],
                )

            final_data = agnes_client.wait_for_video(
                task_id or video_id,
                video_id=video_id,
                poll_interval_seconds=int(inputs.get("poll_interval_seconds", 30)),
                max_wait_seconds=int(inputs.get("max_wait_seconds", 1800)),
                timeout=min(request_timeout, 120),
            )
            video_url = agnes_client.find_media_url(final_data, agnes_client.VIDEO_URL_KEYS)
            if not video_url:
                return ToolResult(
                    success=False,
                    error="Agnes AI completed but no video URL was found in the response.",
                    data={"task_id": task_id, "response": final_data},
                    duration_seconds=round(time.time() - start, 2),
                    model=payload["model"],
                )
            agnes_client.download_url(video_url, output_path, timeout=request_timeout)
        except Exception as exc:
            return ToolResult(
                success=False,
                error=f"Agnes AI video generation failed: {exc}",
                duration_seconds=round(time.time() - start, 2),
                model=payload.get("model"),
            )

        from tools.video._shared import probe_output

        probed = probe_output(output_path)
        return ToolResult(
            success=True,
            data={
                "provider": self.provider,
                "model": payload["model"],
                "task_id": task_id,
                "video_id": video_id,
                "operation": inputs.get("operation", "text_to_video"),
                "output": str(output_path),
                "output_path": str(output_path),
                "format": output_path.suffix.lstrip(".") or "mp4",
                "prompt_sha256": hashlib.sha256(payload["prompt"].encode("utf-8")).hexdigest(),
                "payload_sha256": hashlib.sha256(
                    json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
                ).hexdigest(),
                "provider_response_size": final_data.get("size"),
                "provider_response_seconds": final_data.get("seconds"),
                "size_mapping": (final_data.get("metadata") or {}).get("size_mapping"),
                **probed,
            },
            artifacts=[str(output_path)],
            cost_usd=self.estimate_cost(inputs),
            duration_seconds=round(time.time() - start, 2),
            model=payload["model"],
        )

    def _build_payload(self, inputs: dict[str, Any]) -> dict[str, Any]:
        prompt = str(inputs.get("prompt", "")).strip()
        if not prompt:
            raise ValueError("Agnes video prompt is required.")

        operation = inputs.get("operation", "text_to_video")
        frame_rate = int(inputs.get("frame_rate", 24))
        num_frames = int(inputs.get("num_frames") or self._frames_for_duration(inputs.get("duration_seconds", 6), frame_rate))
        self._validate_timing(frame_rate, num_frames)
        payload: dict[str, Any] = {
            "model": inputs.get("model", "agnes-video-v2.0"),
            "prompt": prompt,
            "width": int(inputs.get("width", 1152)),
            "height": int(inputs.get("height", 768)),
            "num_frames": num_frames,
            "frame_rate": frame_rate,
        }
        if inputs.get("negative_prompt"):
            payload["negative_prompt"] = inputs["negative_prompt"]
        if inputs.get("seed") is not None:
            payload["seed"] = int(inputs["seed"])
        if inputs.get("num_inference_steps") is not None:
            payload["num_inference_steps"] = int(inputs["num_inference_steps"])

        if operation == "image_to_video":
            image_url = inputs.get("image_url")
            if not image_url:
                urls = inputs.get("image_urls") or []
                image_url = urls[0] if urls else None
            self._validate_public_urls([image_url])
            # Current Agnes V2.0 contract uses a top-level image string for I2V.
            # extra_body.image is reserved for multi-keyframe animation.
            payload["image"] = image_url
        elif operation == "keyframes":
            urls = list(inputs.get("image_urls") or [])
            self._validate_public_urls(urls)
            if len(urls) < 2:
                raise ValueError("Agnes keyframes mode requires at least 2 image URLs.")
            if len(urls) > 3:
                raise ValueError("Agnes keyframes mode supports at most 3 image URLs.")
            payload["extra_body"] = {"mode": "keyframes", "image": urls}
        elif operation != "text_to_video":
            raise ValueError(f"Unsupported Agnes video operation: {operation}")
        return payload

    @staticmethod
    def _frames_for_duration(duration_seconds: Any, frame_rate: int) -> int:
        duration = float(duration_seconds)
        frames = int(round(duration * frame_rate)) + 1
        remainder = (frames - 1) % 8
        if remainder:
            frames += 8 - remainder
        return min(frames, 441)

    @staticmethod
    def _validate_public_urls(urls: list[Any]) -> None:
        if not urls or any(not isinstance(url, str) or not url.startswith("https://") for url in urls):
            raise ValueError("Agnes image/keyframe inputs must be public HTTPS URLs.")

    @staticmethod
    def _validate_timing(frame_rate: int, num_frames: int) -> None:
        if not 1 <= frame_rate <= 60:
            raise ValueError("Agnes frame_rate must be between 1 and 60.")
        if num_frames < 1 or num_frames > 441 or (num_frames - 1) % 8 != 0:
            raise ValueError("Agnes num_frames must be <= 441 and follow the 8n + 1 rule.")
