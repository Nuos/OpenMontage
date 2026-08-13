"""Agnes AI image generation provider."""

from __future__ import annotations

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


class AgnesImage(BaseTool):
    name = "agnes_image"
    version = "0.1.1"
    tier = ToolTier.GENERATE
    capability = "image_generation"
    provider = "agnes-ai"
    stability = ToolStability.EXPERIMENTAL
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.STOCHASTIC
    runtime = ToolRuntime.API

    dependencies = []
    install_instructions = (
        "Set AGNES_API_KEY in the project .env, shell environment, or Hermes ~/.hermes/.env.\n"
        "Agnes image generation uses https://apihub.agnes-ai.com/v1/images/generations."
    )
    agent_skills = ["image-gen-usage"]

    capabilities = ["text_to_image", "image_generation", "keyframe_generation"]
    supports = {
        "text_to_image": True,
        "image_edit": False,
        "custom_size": True,
        "rate_limit_rpm": 1,
    }
    best_for = [
        "Agnes AI keyframe images for downstream Agnes video generation",
        "cinematic stills intended for ti2vid/keyframes workflows",
    ]
    not_good_for = ["offline generation", "client-side use of API keys"]

    input_schema = {
        "type": "object",
        "required": ["prompt"],
        "properties": {
            "prompt": {"type": "string"},
            "model": {"type": "string", "default": "agnes-image-2.1-flash"},
            "width": {"type": "integer", "default": 1152},
            "height": {"type": "integer", "default": 768},
            "size": {"type": "string", "description": "Optional provider size string such as 1152x768."},
            "n": {"type": "integer", "default": 1},
            "output_path": {"type": "string", "default": "agnes_image.png"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1, ram_mb=512, vram_mb=0, disk_mb=100, network_required=True
    )
    retry_policy = RetryPolicy(max_retries=0, backoff_seconds=65, retryable_errors=["rate_limit", "timeout"])
    idempotency_key_fields = ["prompt", "model", "width", "height"]
    side_effects = ["writes image file to output_path", "calls Agnes AI API"]
    user_visible_verification = ["Inspect generated image for prompt fit and keyframe usability"]

    def get_status(self) -> ToolStatus:
        return ToolStatus.AVAILABLE if agnes_client.has_api_key() else ToolStatus.UNAVAILABLE

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        return 0.0

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        return 60.0

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        if not agnes_client.has_api_key():
            return ToolResult(success=False, error="AGNES_API_KEY not set. " + self.install_instructions)

        start = time.time()
        output_path = Path(inputs.get("output_path", "agnes_image.png"))
        model = inputs.get("model", "agnes-image-2.1-flash")
        prompt = str(inputs.get("prompt", "")).strip()
        if not prompt:
            return ToolResult(success=False, error="Agnes image prompt is required.")

        width = int(inputs.get("width", 1152))
        height = int(inputs.get("height", 768))
        payload = {
            "model": model,
            "prompt": prompt,
            "n": int(inputs.get("n", 1)),
            "size": inputs.get("size") or f"{width}x{height}",
        }

        try:
            data = agnes_client.post_json("images/generations", payload, timeout=int(inputs.get("timeout", 300)))
            image_url = agnes_client.find_media_url(data, agnes_client.IMAGE_URL_KEYS)
            b64_image = agnes_client.find_b64_image(data)
            if image_url:
                agnes_client.download_url(image_url, output_path, timeout=300)
            elif b64_image:
                agnes_client.write_base64(b64_image, output_path)
            else:
                return ToolResult(
                    success=False,
                    error="Agnes AI image response did not include an image URL or base64 payload.",
                    data={"response": data},
                    duration_seconds=round(time.time() - start, 2),
                    model=model,
                )
        except Exception as exc:
            return ToolResult(
                success=False,
                error=f"Agnes AI image generation failed: {exc}",
                duration_seconds=round(time.time() - start, 2),
                model=model,
            )

        return ToolResult(
            success=True,
            data={
                "provider": self.provider,
                "model": model,
                "prompt": prompt,
                "output": str(output_path),
                "output_path": str(output_path),
                "source_url": image_url,
                "format": output_path.suffix.lstrip(".") or "png",
            },
            artifacts=[str(output_path)],
            cost_usd=self.estimate_cost(inputs),
            duration_seconds=round(time.time() - start, 2),
            model=model,
        )
