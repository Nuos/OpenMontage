"""Video understanding selector that routes visual-analysis work to a backend.

Single routing entry for the video-analysis-assets pipeline's visual stage.
Discovers video-understanding provider tools from the registry at runtime —
any BaseTool declaring ``capabilities`` containing ``video_understanding``
is a candidate (minicpm_video_understand, gemini_video_understand,
qwen_video_understand), plus the existing local ``video_understand``
transformers tool as a deterministic local fallback.

Routing order (TOOL_CONTRACT_PLAN): explicit user preference > privacy /
cloud-upload permission > availability > local-first > task fit >
quality/cost > continuity with earlier stage outputs. The selector records
every rejected candidate with its reason.
"""

from __future__ import annotations

import os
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

# Backends this selector can route to, in local-first order.
# Name -> (provider, kind) where kind is "local" or "cloud".
KNOWN_BACKENDS: dict[str, tuple[str, str]] = {
    "minicpm": ("openbmb", "local"),
    "video_understand": ("transformers", "local"),
    "gemini": ("google", "cloud"),
    "qwen": ("dashscope", "cloud"),
}

# Accept provider names or common aliases for preferred_provider.
PREFERRED_ALIASES: dict[str, str] = {
    "google": "gemini",
    "openbmb": "minicpm",
    "minicpm-v": "minicpm",
    "transformers": "video_understand",
    "dashscope": "qwen",
    "qwen-vl": "qwen",
    "qwen2.5-vl": "qwen",
}


class VideoUnderstandSelector(BaseTool):
    name = "video_understand_selector"
    version = "0.1.0"
    tier = ToolTier.ANALYZE
    capability = "analysis"
    provider = "selector"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.DETERMINISTIC
    runtime = ToolRuntime.HYBRID

    dependencies: list[str] = []
    install_instructions = (
        "No install needed. Backends are discovered at runtime; "
        "install a local backend (see minicpm_video_understand / "
        "video_understand) or configure an optional cloud backend key."
    )
    agent_skills = ["video-understand", "gemini-omni", "video-understanding"]

    capabilities = [
        "video_understanding",
        "provider_selection",
        "visual_analysis",
        "scene_description",
    ]
    supports = {
        "user_preference_routing": True,
        "local_first": True,
        "cloud_opt_in": True,
        "offline_fallback": True,
        "rejected_candidates_logged": True,
    }
    best_for = [
        "routing visual analysis to local vs cloud backends",
        "preflight visual capability reporting",
        "evidence-grounded scene/frame description",
    ]

    input_schema = {
        "type": "object",
        "required": ["input_path"],
        "properties": {
            "input_path": {
                "type": "string",
                "description": (
                    "Path to a video file, a single image, or a directory of "
                    "frame images (jpg/png) extracted by frame_sampler."
                ),
            },
            "task": {
                "type": "string",
                "enum": ["describe", "qa", "classify"],
                "default": "describe",
                "description": "What to ask the backend about the visual content.",
            },
            "query": {
                "type": "string",
                "description": "Question for task='qa'.",
            },
            "scene_id": {
                "type": "string",
                "description": "Owning scene id, attached to evidence_refs.",
            },
            "frame_indices": {
                "type": "array",
                "items": {"type": "integer"},
                "description": "Which frames to analyze when input_path is a video.",
            },
            "max_frames": {
                "type": "integer",
                "default": 5,
                "description": "Maximum number of frames analyzed.",
            },
            "five_aspects": {
                "type": "boolean",
                "default": False,
                "description": (
                    "Ask for the OpenMontage five-aspect spec (Subject, Subject "
                    "Motion, Scene, Spatial Framing, Camera) in the response."
                ),
            },
            "preferred_provider": {
                "type": "string",
                "description": (
                    "Explicit backend: 'minicpm', 'video_understand', 'gemini', "
                    "'qwen', or 'auto'. Honored when available and permitted."
                ),
                "default": "auto",
            },
            "allow_cloud": {
                "type": "boolean",
                "default": False,
                "description": (
                    "Whether cloud-upload backends (gemini/qwen) are permitted. "
                    "Must match the intake privacy contract; never auto-enabled."
                ),
            },
            "output_path": {
                "type": "string",
                "description": "Optional JSON file to write the routed result to.",
            },
        },
    }

    output_schema = {
        "type": "object",
        "properties": {
            "backend": {"type": "string"},
            "provider": {"type": "string"},
            "results": {"type": "array"},
            "summary": {"type": "string"},
            "rejected_candidates": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "backend": {"type": "string"},
                        "reason": {"type": "string"},
                    },
                },
            },
            "task": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1, ram_mb=256, disk_mb=50, network_required=False
    )
    retry_policy = RetryPolicy(max_retries=0)
    idempotency_key_fields = ["input_path", "task", "query", "scene_id"]
    side_effects = []
    fallback = "video_understand"
    user_visible_verification = [
        "Confirm the routed backend matches the privacy contract",
        "Spot-check descriptions against actual frames",
    ]

    def get_status(self) -> ToolStatus:
        """Selector is available when at least one backend is usable."""
        return ToolStatus.AVAILABLE if self._candidate_backends() else ToolStatus.UNAVAILABLE

    def _candidate_backends(self, registry: Any = None) -> list[str]:
        """Return backend names that are currently usable (in local-first order)."""
        if registry is None:
            from tools.tool_registry import registry as _registry

            registry = _registry
            registry.ensure_discovered()

        usable: list[str] = []
        # Local-first order: minicpm -> video_understand -> gemini -> qwen.
        for name in KNOWN_BACKENDS:
            tool = registry.get(name)
            if tool is not None and tool.get_status() == ToolStatus.AVAILABLE:
                usable.append(name)
        return usable

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        """Estimate seconds based on frame count and routed backend."""
        max_frames = inputs.get("max_frames", 5)
        backend = self._pick_backend(inputs)
        per_frame = 3.0 if backend in ("minicpm", "gemini", "qwen") else 5.0
        return max_frames * per_frame

    def _pick_backend(self, inputs: dict[str, Any]) -> str | None:
        """Apply the routing rules and return the winning backend name."""
        from tools.tool_registry import registry

        registry.ensure_discovered()
        candidates = self._candidate_backends(registry)
        allow_cloud = bool(inputs.get("allow_cloud", False))

        rejected: list[dict[str, str]] = []
        for name in KNOWN_BACKENDS:
            _, kind = KNOWN_BACKENDS[name]
            if name not in candidates:
                rejected.append({"backend": name, "reason": "unavailable or unconfigured"})
            elif kind == "cloud" and not allow_cloud:
                rejected.append(
                    {
                        "backend": name,
                        "reason": (
                            "cloud backend blocked: cloud_upload_allowed is false "
                            "in the intake privacy contract"
                        ),
                    }
                )

        preferred = (inputs.get("preferred_provider") or "auto").strip().lower()
        preferred = PREFERRED_ALIASES.get(preferred, preferred)
        if preferred != "auto":
            if preferred in candidates:
                _, kind = KNOWN_BACKENDS[preferred]
                if kind == "cloud" and not allow_cloud:
                    rejected.append(
                        {
                            "backend": preferred,
                            "reason": "explicitly preferred but cloud upload not permitted",
                        }
                    )
                else:
                    return preferred
            else:
                rejected.append(
                    {"backend": preferred, "reason": "preferred backend unavailable"}
                )

        # Local-first: first usable non-cloud backend wins.
        for name in KNOWN_BACKENDS:
            _, kind = KNOWN_BACKENDS[name]
            if name in candidates and kind == "local":
                return name
        # Cloud backends only when explicitly permitted.
        if allow_cloud:
            for name in KNOWN_BACKENDS:
                _, kind = KNOWN_BACKENDS[name]
                if name in candidates and kind == "cloud":
                    return name
        return None

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        input_path = Path(inputs["input_path"])
        if not input_path.exists():
            return ToolResult(
                success=False, error=f"Input path not found: {input_path}"
            )

        backend = self._pick_backend(inputs)
        if backend is None:
            return ToolResult(
                success=False,
                error=(
                    "No video-understanding backend available. Install a local "
                    "backend (minicpm_video_understand / video_understand) or "
                    "permit + configure a cloud backend (gemini/qwen)."
                ),
            )

        from tools.tool_registry import registry

        tool = registry.get(backend)
        if tool is None:
            return ToolResult(
                success=False, error=f"Routed backend not registered: {backend}"
            )

        call_inputs: dict[str, Any] = {
            "input_path": str(input_path),
            "task": inputs.get("task", "describe"),
            "scene_id": inputs.get("scene_id"),
        }
        if inputs.get("query"):
            call_inputs["query"] = inputs["query"]
        if inputs.get("frame_indices"):
            call_inputs["frame_indices"] = inputs["frame_indices"]
        if inputs.get("max_frames"):
            call_inputs["max_frames"] = inputs["max_frames"]
        if inputs.get("five_aspects"):
            call_inputs["five_aspects"] = True
        if inputs.get("output_path"):
            call_inputs["output_path"] = inputs["output_path"]

        result = tool.execute(call_inputs)
        if not result.success:
            return result

        rejected = self._rejected_list(inputs)
        data = {
            "backend": backend,
            "provider": KNOWN_BACKENDS[backend][0],
            "results": result.data.get("results", []),
            "summary": result.data.get("summary", ""),
            "rejected_candidates": rejected,
            "task": inputs.get("task", "describe"),
        }
        if inputs.get("output_path"):
            try:
                import json

                out = Path(inputs["output_path"])
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                data["output_path"] = str(out)
            except Exception as exc:  # pragma: no cover - IO edge
                return ToolResult(
                    success=False, error=f"Failed to write routed result: {exc}"
                )
        return ToolResult(
            success=True,
            data=data,
            duration_seconds=result.duration_seconds,
            model=result.model,
        )

    def _rejected_list(self, inputs: dict[str, Any]) -> list[dict[str, str]]:
        """Recompute the rejection log for the output envelope."""
        from tools.tool_registry import registry

        registry.ensure_discovered()
        candidates = self._candidate_backends(registry)
        allow_cloud = bool(inputs.get("allow_cloud", False))
        rejected: list[dict[str, str]] = []
        for name in KNOWN_BACKENDS:
            _, kind = KNOWN_BACKENDS[name]
            if name not in candidates:
                rejected.append({"backend": name, "reason": "unavailable or unconfigured"})
            elif kind == "cloud" and not allow_cloud:
                rejected.append(
                    {
                        "backend": name,
                        "reason": "cloud backend blocked by privacy contract",
                    }
                )
        preferred = (inputs.get("preferred_provider") or "auto").strip().lower()
        preferred = PREFERRED_ALIASES.get(preferred, preferred)
        if preferred != "auto" and preferred not in rejected and preferred not in candidates:
            rejected.append({"backend": preferred, "reason": "preferred backend unavailable"})
        return rejected
