"""Local-first visual understanding backend using MiniCPM-V.

Analyzes video files, frame directories, or single images with the
openbmb MiniCPM-V family. Two execution paths:

1. **OpenAI-compatible server** (preferred): when ``MINICPM_BASE_URL`` is set
   (e.g. a vLLM / llama.cpp / SGLang server serving ``MINICPM_MODEL_ID``), calls
   ``/chat/completions`` with base64 image parts.
2. **Transformers fallback**: when no base URL is set but ``torch`` +
   ``transformers`` are importable, loads ``openbmb/MiniCPM-V-4_6`` directly.

Frames are extracted with ffmpeg for video input, mirroring the existing
``video_understand`` tool. All heavy imports are lazy so registry discovery
never pays for torch/transformers.
"""

from __future__ import annotations

import base64
import os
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

VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm", ".mkv"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}

FIVE_ASPECTS_TEMPLATE = (
    "Describe this frame with the OpenMontage five-aspect spec, one section per aspect:\n"
    "1. Subject (identity, count, role, appearance, costume, distinguishing anchors)\n"
    "2. Subject Motion (actions, interactions, gesture, expression)\n"
    "3. Scene (setting, time, weather, lighting, props; overlays like subtitles/watermarks separately)\n"
    "4. Spatial Framing (shot size, frame position, foreground/midground/background, camera height)\n"
    "5. Camera (playback speed, lens character, angle, focus/DoF, steadiness, movement)\n"
    "Use N/A for inapplicable aspects. Separate observed facts from interpretations."
)


class MiniCPMVideoUnderstand(BaseTool):
    name = "minicpm_video_understand"
    version = "0.1.0"
    tier = ToolTier.ANALYZE
    capability = "analysis"
    provider = "openbmb"
    stability = ToolStability.EXPERIMENTAL
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.SEEDED
    runtime = ToolRuntime.LOCAL_GPU

    dependencies = ["cmd:ffmpeg"]
    install_instructions = (
        "Preferred: serve MiniCPM-V behind an OpenAI-compatible endpoint and set "
        "MINICPM_BASE_URL (e.g. http://127.0.0.1:8000/v1) and MINICPM_MODEL_ID "
        "(e.g. openbmb/MiniCPM-V-4.6).\n"
        "Fallback: pip install transformers torch --extra-index-url "
        "https://download.pytorch.org/whl/cu124  # loads openbmb/MiniCPM-V-4_6 directly"
    )
    agent_skills = ["video-understand"]

    capabilities = [
        "video_understanding",
        "visual_analysis",
        "scene_description",
        "visual_qa",
    ]
    supports = {
        "local_only": True,
        "cloud_upload_never": True,
        "openai_compatible_server": True,
        "transformers_fallback": True,
    }
    best_for = [
        "local-first scene and frame analysis",
        "privacy-sensitive visual understanding",
        "five-aspect visual descriptions",
    ]

    input_schema = {
        "type": "object",
        "required": ["input_path"],
        "properties": {
            "input_path": {
                "type": "string",
                "description": "Video file, image file, or directory of frame images.",
            },
            "task": {
                "type": "string",
                "enum": ["describe", "qa", "classify"],
                "default": "describe",
            },
            "query": {"type": "string", "description": "Question for task='qa'."},
            "scene_id": {"type": "string", "description": "Evidence label for output."},
            "frame_indices": {"type": "array", "items": {"type": "integer"}},
            "max_frames": {"type": "integer", "default": 5},
            "five_aspects": {"type": "boolean", "default": False},
            "model_id": {"type": "string", "description": "Overrides MINICPM_MODEL_ID."},
            "output_path": {"type": "string"},
        },
    }

    output_schema = {
        "type": "object",
        "properties": {
            "results": {"type": "array"},
            "summary": {"type": "string"},
            "backend": {"type": "string"},
            "model": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=2, ram_mb=4096, vram_mb=8192, disk_mb=1000, network_required=False
    )
    retry_policy = RetryPolicy(max_retries=1, backoff_seconds=2.0)
    idempotency_key_fields = ["input_path", "task", "query", "scene_id", "model_id"]
    side_effects = []
    fallback = "video_understand"
    user_visible_verification = [
        "Compare descriptions against actual frames",
        "Confirm no data left the machine (local-only)",
    ]

    def get_status(self) -> ToolStatus:
        """Available when ffmpeg exists AND (server configured OR transformers present)."""
        try:
            self.check_dependencies()
        except Exception:
            return ToolStatus.UNAVAILABLE
        if os.environ.get("MINICPM_BASE_URL"):
            return ToolStatus.AVAILABLE
        try:
            import torch  # noqa: F401
            import transformers  # noqa: F401

            return ToolStatus.AVAILABLE
        except ImportError:
            return ToolStatus.UNAVAILABLE

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        max_frames = inputs.get("max_frames", 5)
        if os.environ.get("MINICPM_BASE_URL"):
            return max_frames * 2.0
        return max_frames * 12.0  # local transformers inference is slow

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        input_path = Path(inputs["input_path"])
        if not input_path.exists():
            return ToolResult(success=False, error=f"Input file not found: {input_path}")

        task = inputs.get("task", "describe")
        query = inputs.get("query")
        if task == "qa" and not query:
            return ToolResult(success=False, error="Query is required for 'qa' mode.")

        start = time.time()
        try:
            frames = self._load_frames(input_path, inputs)
        except Exception as exc:
            return ToolResult(success=False, error=f"Failed to load frames: {exc}")
        if not frames:
            return ToolResult(success=False, error="No frames could be extracted.")

        prompt = self._build_prompt(task, query, inputs)
        server_url = os.environ.get("MINICPM_BASE_URL")
        # 8-dim comprehensive prompts need longer output; configurable, default 2048
        self._max_tokens = int(inputs.get("max_tokens", 2048))
        model_id = inputs.get("model_id") or os.environ.get("MINICPM_MODEL_ID") or "openbmb/MiniCPM-V-4.6"

        try:
            if server_url:
                results, backend = self._analyze_via_server(frames, prompt, model_id, server_url)
            else:
                results, backend = self._analyze_via_transformers(frames, prompt, model_id)
        except ImportError as exc:
            return ToolResult(
                success=False,
                error=f"Missing dependency: {exc}",
            )
        except Exception as exc:
            return ToolResult(success=False, error=f"Analysis failed: {exc}")

        elapsed = time.time() - start
        summary = self._build_summary(results, task)
        data = {
            "results": results,
            "summary": summary,
            "backend": backend,
            "model": model_id,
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
            duration_seconds=round(elapsed, 2),
            model=model_id,
        )

    # ------------------------------------------------------------------
    # Frame loading
    # ------------------------------------------------------------------

    def _load_frames(self, input_path: Path, inputs: dict[str, Any]) -> list[Path]:
        """Return a list of image file paths (not PIL objects) for the input."""
        suffix = input_path.suffix.lower()
        if input_path.is_dir():
            frames = sorted(
                p for p in input_path.iterdir()
                if p.suffix.lower() in IMAGE_EXTENSIONS
            )
        elif suffix in IMAGE_EXTENSIONS:
            frames = [input_path]
        elif suffix in VIDEO_EXTENSIONS:
            frames = self._extract_video_frames(input_path, inputs)
        else:
            raise ValueError(
                f"Unsupported file type: {suffix}. "
                f"Supported: {sorted(VIDEO_EXTENSIONS | IMAGE_EXTENSIONS)} or a frame directory"
            )
        return frames[: int(inputs.get("max_frames", 5))]

    def _extract_video_frames(self, video_path: Path, inputs: dict[str, Any]) -> list[Path]:
        """Extract evenly sampled frames from a video with ffmpeg.

        Frames are copied into a persistent per-file cache under the system
        temp dir so later stages can re-read them after this call returns.
        """
        import hashlib

        max_frames = int(inputs.get("max_frames", 5))
        digest = hashlib.sha256(str(video_path).encode()).hexdigest()[:12]
        cache_dir = Path(tempfile.gettempdir()) / "openmontage-frames" / digest
        cache_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            cmd = [
                "ffmpeg", "-i", str(video_path),
                "-frames:v", str(max_frames),
                "-vf", f"thumbnail={max_frames},scale=512:-2",
                str(tmp / "frame_%04d.jpg"),
                "-y", "-loglevel", "error",
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            extracted = sorted(tmp.glob("frame_*.jpg"))
            if not extracted:
                return []
            result: list[Path] = []
            for i, f in enumerate(extracted[:max_frames]):
                target = cache_dir / f"frame_{i:04d}.jpg"
                target.write_bytes(f.read_bytes())
                result.append(target)
        return result

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    def _build_prompt(self, task: str, query: str | None, inputs: dict[str, Any]) -> str:
        if task == "qa":
            return f"Answer the question about this image. Question: {query}"
        if task == "classify":
            return (
                "Classify the scene type of this image into one of: indoor, outdoor, "
                "landscape, cityscape, portrait, action, close-up, aerial, night, "
                "studio, nature, urban, abstract, text-overlay. Reply with the label "
                "and a one-line reason."
            )
        if inputs.get("five_aspects"):
            return FIVE_ASPECTS_TEMPLATE
        return "Describe this image in detail: subjects, scene, and camera."

    # ------------------------------------------------------------------
    # OpenAI-compatible server path
    # ------------------------------------------------------------------

    def _analyze_via_server(
        self, frames: list[Path], prompt: str, model_id: str, server_url: str
    ) -> tuple[list[dict[str, Any]], str]:
        import requests

        base_url = server_url.rstrip("/")
        url = f"{base_url}/chat/completions"
        results: list[dict[str, Any]] = []
        for i, frame_path in enumerate(frames):
            b64 = base64.b64encode(frame_path.read_bytes()).decode()
            mime = "image/jpeg" if frame_path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
            payload = {
                "model": model_id,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:{mime};base64,{b64}"},
                            },
                        ],
                    }
                ],
                "temperature": 0.1,
                "max_tokens": int(getattr(self, "_max_tokens", 2048)),
            }
            resp = requests.post(url, json=payload, timeout=300)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"].strip()
            results.append(
                {
                    "frame_index": i,
                    "frame_path": str(frame_path),
                    "description": text,
                    "confidence": None,
                }
            )
        return results, "openai_compatible_server"

    # ------------------------------------------------------------------
    # Transformers fallback path
    # ------------------------------------------------------------------

    def _analyze_via_transformers(
        self, frames: list[Path], prompt: str, model_id: str
    ) -> tuple[list[dict[str, Any]], str]:
        import torch
        from PIL import Image
        from transformers import AutoModel, AutoTokenizer

        device = "cuda" if torch.cuda.is_available() else "cpu"
        model = AutoModel.from_pretrained(
            model_id, trust_remote_code=True, attn_implementation="sdpa"
        ).to(device).eval()
        tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)

        results: list[dict[str, Any]] = []
        for i, frame_path in enumerate(frames):
            image = Image.open(frame_path).convert("RGB")
            messages = [
                {
                    "role": "user",
                    "content": [image, prompt],
                }
            ]
            text = tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            inputs = tokenizer(text, return_tensors="pt", padding=True).to(device)
            with torch.no_grad():
                generated = model.generate(**inputs, max_new_tokens=1024, do_sample=False)
            answer = tokenizer.decode(generated[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
            results.append(
                {
                    "frame_index": i,
                    "frame_path": str(frame_path),
                    "description": answer,
                    "confidence": None,
                }
            )
        return results, "transformers"

    # ------------------------------------------------------------------

    def _build_summary(self, results: list[dict[str, Any]], task: str) -> str:
        if not results:
            return "No results."
        if task == "qa":
            answers = [r.get("description", "") for r in results]
            return "; ".join(answers[:3])
        descriptions = [r.get("description", "") for r in results]
        return " | ".join(d[:300] for d in descriptions[:3])
