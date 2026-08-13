"""Deterministic browser screenshot tool for source-led news production.

Captures a real web page (or one selector within it) and writes a provenance
sidecar alongside the screenshot. It is deliberately separate from desktop
screen recording: News Studio needs repeatable URL-grounded evidence captures,
not an arbitrary screen recording session.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from tools.base_tool import (
    BaseTool,
    Determinism,
    ExecutionMode,
    ResourceProfile,
    ResumeSupport,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolTier,
)


class NewsWebCapture(BaseTool):
    name = "news_web_capture"
    version = "0.1.0"
    tier = ToolTier.SOURCE
    capability = "source_ingest"
    provider = "playwright"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.DETERMINISTIC
    runtime = ToolRuntime.LOCAL

    dependencies = ["python:playwright"]
    install_instructions = (
        "Install Playwright and Chromium:\n"
        "  python -m pip install playwright\n"
        "  python -m playwright install chromium"
    )
    agent_skills = ["playwright-recording"]

    capabilities = [
        "page_screenshot",
        "selector_screenshot",
        "html_snapshot",
        "provenance_capture",
    ]
    supports = {
        "http_https_only": True,
        "full_page": True,
        "selector_capture": True,
        "source_sidecar": True,
    }
    best_for = [
        "capturing original article/report pages for News Studio",
        "preserving headline, publisher, date, and source context",
        "creating reproducible evidence screenshots with source metadata",
    ]
    not_good_for = [
        "DRM-protected media",
        "bypassing paywalls or authentication",
        "desktop screen recording",
    ]

    input_schema = {
        "type": "object",
        "required": ["url", "output_path"],
        "properties": {
            "url": {"type": "string"},
            "output_path": {"type": "string"},
            "mode": {
                "type": "string",
                "enum": ["viewport", "full_page", "selector"],
                "default": "viewport",
            },
            "selector": {
                "type": "string",
                "description": "CSS selector required when mode=selector",
            },
            "width": {"type": "integer", "minimum": 320, "maximum": 3840, "default": 1920},
            "height": {"type": "integer", "minimum": 240, "maximum": 2160, "default": 1080},
            "device_scale_factor": {"type": "number", "minimum": 1, "maximum": 3, "default": 1},
            "wait_until": {
                "type": "string",
                "enum": ["domcontentloaded", "load", "networkidle", "commit"],
                "default": "domcontentloaded",
            },
            "wait_ms": {"type": "integer", "minimum": 0, "maximum": 15000, "default": 1500},
            "timeout_ms": {"type": "integer", "minimum": 1000, "maximum": 120000, "default": 45000},
            "save_html": {"type": "boolean", "default": False},
            "hide_selectors": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Optional selectors to hide for a cleaner capture. Leave empty by default; "
                    "do not hide source identity, datelines, disclaimers, or qualifiers."
                ),
            },
        },
    }

    output_schema = {
        "type": "object",
        "properties": {
            "output": {"type": "string"},
            "source_metadata_path": {"type": "string"},
            "html_snapshot_path": {"type": ["string", "null"]},
            "source_url": {"type": "string"},
            "final_url": {"type": "string"},
            "title": {"type": "string"},
            "captured_at": {"type": "string"},
            "sha256": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1,
        ram_mb=768,
        vram_mb=0,
        disk_mb=250,
        network_required=True,
    )
    resume_support = ResumeSupport.FROM_START
    idempotency_key_fields = ["url", "mode", "selector", "width", "height"]
    side_effects = ["loads a public web page", "writes screenshot/source sidecar to disk"]
    user_visible_verification = [
        "Verify the screenshot visibly preserves the correct publisher/source and context",
        "Verify the captured headline/date/qualifiers were not misleadingly cropped",
    ]

    @staticmethod
    def _validate_url(url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("news_web_capture accepts only absolute http(s) URLs")

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        url = (inputs.get("url") or "").strip()
        try:
            self._validate_url(url)
        except ValueError as exc:
            return ToolResult(success=False, error=str(exc))

        mode = inputs.get("mode", "viewport")
        selector = inputs.get("selector")
        if mode == "selector" and not selector:
            return ToolResult(success=False, error="selector is required when mode=selector")

        output_path = Path(inputs["output_path"])
        if output_path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            output_path = output_path.with_suffix(".png")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        started = time.time()
        browser = None
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                context = browser.new_context(
                    viewport={
                        "width": int(inputs.get("width", 1920)),
                        "height": int(inputs.get("height", 1080)),
                    },
                    device_scale_factor=float(inputs.get("device_scale_factor", 1)),
                    ignore_https_errors=True,
                )
                page = context.new_page()
                page.set_default_timeout(int(inputs.get("timeout_ms", 45000)))
                response = page.goto(
                    url,
                    wait_until=inputs.get("wait_until", "domcontentloaded"),
                    timeout=int(inputs.get("timeout_ms", 45000)),
                )
                wait_ms = int(inputs.get("wait_ms", 1500))
                if wait_ms:
                    page.wait_for_timeout(wait_ms)

                # This is opt-in only. Never remove source identity/qualifiers by default.
                for css in inputs.get("hide_selectors") or []:
                    try:
                        page.locator(css).evaluate_all(
                            "els => els.forEach(el => el.style.visibility = 'hidden')"
                        )
                    except Exception:
                        pass

                screenshot_kwargs: dict[str, Any] = {"path": str(output_path)}
                if output_path.suffix.lower() in {".jpg", ".jpeg"}:
                    screenshot_kwargs["type"] = "jpeg"
                    screenshot_kwargs["quality"] = 90
                else:
                    screenshot_kwargs["type"] = "png"

                if mode == "full_page":
                    page.screenshot(full_page=True, **screenshot_kwargs)
                elif mode == "selector":
                    locator = page.locator(selector).first
                    locator.wait_for(state="visible")
                    locator.screenshot(**screenshot_kwargs)
                else:
                    page.screenshot(full_page=False, **screenshot_kwargs)

                title = page.title()
                final_url = page.url
                http_status = response.status if response is not None else None

                html_path = None
                if inputs.get("save_html", False):
                    html_path = output_path.with_suffix(".html")
                    html_path.write_text(page.content(), encoding="utf-8")

                context.close()
                browser.close()
                browser = None
        except Exception as exc:
            try:
                if browser is not None:
                    browser.close()
            except Exception:
                pass
            return ToolResult(
                success=False,
                error=f"Web capture failed: {exc}",
                duration_seconds=round(time.time() - started, 2),
            )

        captured_at = datetime.now(timezone.utc).isoformat()
        sha256 = self._sha256(output_path)
        sidecar_path = output_path.with_suffix(output_path.suffix + ".source.json")
        sidecar = {
            "version": "1.0",
            "source_url": url,
            "final_url": final_url,
            "title": title,
            "captured_at": captured_at,
            "http_status": http_status,
            "capture_mode": mode,
            "selector": selector,
            "viewport": {
                "width": int(inputs.get("width", 1920)),
                "height": int(inputs.get("height", 1080)),
                "device_scale_factor": float(inputs.get("device_scale_factor", 1)),
            },
            "sha256": sha256,
            "screenshot_path": str(output_path),
            "html_snapshot_path": str(html_path) if html_path else None,
        }
        sidecar_path.write_text(json.dumps(sidecar, ensure_ascii=False, indent=2), encoding="utf-8")

        artifacts = [str(output_path), str(sidecar_path)]
        if html_path:
            artifacts.append(str(html_path))
        return ToolResult(
            success=True,
            data={
                "output": str(output_path),
                "source_metadata_path": str(sidecar_path),
                "html_snapshot_path": str(html_path) if html_path else None,
                "source_url": url,
                "final_url": final_url,
                "title": title,
                "captured_at": captured_at,
                "sha256": sha256,
                "http_status": http_status,
            },
            artifacts=artifacts,
            duration_seconds=round(time.time() - started, 2),
        )
