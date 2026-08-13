"""Deterministic WeChat Official Account HTML/package tool.

The `wechat_html_packager` turns an approved `editorial_article` plus its
`article_visual_plan` and `fact_check_report` into a self-contained, locally
reproducible WeChat publish bundle: a sanitized body fragment, a draft payload
template, a media upload manifest, a trace map, a quality report and a
source-scope report, all pinned by a canonical SHA-256 bundle hash.

Design rules (ADR-005 in the wechat-article devplan):
- Everything deterministic lives here; nothing here calls the WeChat network API.
- HTML is sanitized with a real parser (BeautifulSoup), never regex.
- The sanitizer auto-fixes what is safe (drops forbidden tags/attributes,
  strips hyperlinks, drops non-whitelisted CSS) and records hard failures for
  what it cannot safely repair (oversized text, missing assets, content-losing
  drops). `quality_report.hard_failures == 0` is the package gate.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from bs4 import BeautifulSoup, Comment
from PIL import Image

from tools.base_tool import (
    BaseTool,
    Determinism,
    ExecutionMode,
    ResourceProfile,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolTier,
)

# ---------------------------------------------------------------------------
# WeChat HTML compatibility contract
# ---------------------------------------------------------------------------

FORBIDDEN_TAGS = {
    "script", "iframe", "link", "style", "form", "input", "button",
    "select", "textarea", "canvas", "video", "audio", "embed", "object",
    "applet", "meta", "base",
}

# Tags whose content is destroyed when dropped -> hard failure (content loss).
CONTENT_LOSS_TAGS = {
    "iframe", "form", "input", "button", "select", "textarea",
    "canvas", "video", "audio", "embed", "object", "applet", "style",
}

FORBIDDEN_ATTR_PREFIXES = ("on", "data-")
FORBIDDEN_ATTRS = {"class", "id"}

ALLOWED_CSS = {
    "color", "background-color", "font-size", "font-weight", "font-style",
    "text-align", "text-decoration", "line-height", "letter-spacing",
    "white-space", "vertical-align", "padding", "margin", "border",
    "border-radius", "width", "height", "max-width", "text-indent",
    # 公众号章节标题常用色条样式（mp_wechat_publish 规范）
    "border-left", "border-right", "border-top", "border-bottom",
    "border-color", "border-style", "border-width",
    "padding-left", "padding-right", "padding-top", "padding-bottom",
    "margin-left", "margin-right", "margin-top", "margin-bottom",
    "min-width", "max-height",
}

# Block-level text containers that WeChat renders with an explicit size.
_TEXT_BLOCKS = {"p", "li", "td", "th", "blockquote", "div", "h1", "h2", "h3", "h4", "h5", "h6"}
_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}

IMAGE_EXTS = {".png", ".jpg", ".jpeg"}

REQUIRED_BUNDLE_FILES = [
    "wechat_body_fragment.html",
    "draft_payload.template.json",
    "media_upload_manifest.json",
    "trace_map.json",
    "quality_report.md",
    "source_scope_report.md",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_bundle_hash(
    normalized_html: str,
    title: str,
    digest: str,
    cover_hash: str,
    asset_hashes: dict[str, str],
) -> str:
    """Canonical bundle hash per the gate-hash binding (devplan doc 04)."""
    pieces = [
        normalized_html,
        title,
        digest,
        cover_hash,
        *[f"{k}:{asset_hashes[k]}" for k in sorted(asset_hashes)],
    ]
    return sha256_bytes("\n".join(pieces).encode("utf-8"))


# ---------------------------------------------------------------------------
# Font-size / indent helpers
# ---------------------------------------------------------------------------

_FONT_SIZE_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*px\s*$")


def _parse_font_size(style: str) -> Optional[float]:
    """Return px font-size from an inline style string (or a bare px value)."""
    for chunk in style.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        if ":" in chunk:
            prop, _, value = chunk.partition(":")
            if prop.strip().lower() != "font-size":
                continue
            value = value.strip()
        else:
            value = chunk
        m = _FONT_SIZE_RE.match(value)
        if m:
            return float(m.group(1))
    return None


def _style_props(style: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for chunk in style.split(";"):
        chunk = chunk.strip()
        if not chunk or ":" not in chunk:
            continue
        prop, _, value = chunk.partition(":")
        out[prop.strip().lower()] = value.strip()
    return out


def _serialize_style(props: dict[str, str]) -> str:
    return "; ".join(f"{k}: {v}" for k, v in props.items())


def _normalize_text(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


# ---------------------------------------------------------------------------
# Sanitizer
# ---------------------------------------------------------------------------

class _SanitizeResult:
    def __init__(self) -> None:
        self.hard_failures: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []
        self.image_srcs: list[str] = []


def sanitize_html(
    html: str,
    *,
    body_paragraph_indent: bool = True,
    max_body_font_size: float = 14.0,
    max_font_size: float = 15.0,
) -> tuple[str, _SanitizeResult]:
    """Sanitize + normalize HTML for WeChat compatibility.

    Returns (clean_fragment_html, result). The fragment is a <body>-level
    fragment (no <html>/<head> wrapper) suitable for embedding in a draft
    payload. The result carries hard_failures (must be empty to pass the
    package gate), warnings and notes.
    """
    res = _SanitizeResult()
    soup = BeautifulSoup(html, "html.parser")

    # Drop HTML comments (claim anchors / process notes must not leak).
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()

    # 1) Forbidden tags.
    for tag in soup.find_all(True):
        if tag.name in FORBIDDEN_TAGS:
            if tag.name in CONTENT_LOSS_TAGS:
                res.hard_failures.append(
                    f"forbidden element <{tag.name}> dropped with content loss"
                )
            else:
                res.warnings.append(f"forbidden element <{tag.name}> removed")
            tag.decompose()

    # 2) Hyperlinks: keep text, drop the anchor (WeChat body forbids links).
    for a in soup.find_all("a"):
        res.hard_failures.append(
            "hyperlink <a> present in body; stripped to text (rejected)"
        )
        a.unwrap()

    # 3) Attributes: drop forbidden prefixes / class / id; keep inline style.
    for tag in soup.find_all(True):
        for attr in list(tag.attrs):
            low = attr.lower()
            if low in FORBIDDEN_ATTRS or low.startswith(FORBIDDEN_ATTR_PREFIXES):
                del tag.attrs[attr]
                res.warnings.append(
                    f"forbidden attribute {attr!r} removed from <{tag.name}>"
                )

    # 4) Inline style whitelist.
    for tag in soup.find_all(True):
        style = str(tag.attrs.get("style") or "")
        if not style:
            continue
        props = _style_props(style)
        dropped = [k for k in props if k not in ALLOWED_CSS]
        for k in dropped:
            res.hard_failures.append(
                f"non-whitelisted CSS property {k!r} dropped from <{tag.name}>"
            )
        props = {k: v for k, v in props.items() if k in ALLOWED_CSS}
        if props:
            tag.attrs["style"] = _serialize_style(props)
        else:
            del tag.attrs["style"]

    # 5) Font-size enforcement on block text containers.
    #    A <p> styled as a heading (font-weight:bold, the WeChat convention for
    #    section titles with a left color bar) is capped by max_font_size;
    #    plain body paragraphs are capped by max_body_font_size.
    for tag in soup.find_all(_TEXT_BLOCKS):
        style = _style_props(str(tag.attrs.get("style") or ""))
        explicit = _parse_font_size(style.get("font-size", ""))
        fw = style.get("font-weight", "").strip().lower()
        is_heading = tag.name in _HEADINGS or (tag.name == "p" and fw in ("bold", "bolder", "700", "800", "900"))
        limit = max_font_size if is_heading else max_body_font_size
        if explicit is None:
            # No explicit size -> normalize so the fragment is self-consistent
            # with the WeChat size contract (text renders at most at limit).
            style["font-size"] = f"{int(limit)}px"
            res.notes.append(
                f"<{tag.name}> had no font-size; normalized to {int(limit)}px"
            )
        elif explicit > limit:
            res.hard_failures.append(
                f"<{tag.name}> font-size {explicit}px exceeds limit {limit}px"
            )
        if style:
            tag.attrs["style"] = _serialize_style(style)

    # 6) Body paragraph text-indent: 2em for normal paragraphs.
    if body_paragraph_indent:
        for p in soup.find_all("p"):
            if p.find(["p", "div", "table", "blockquote", "ul", "ol"]):
                continue  # container-ish paragraph, not a normal body paragraph
            if not p.get_text(strip=True):
                continue
            style = _style_props(str(p.attrs.get("style") or ""))
            indent = style.get("text-indent")
            if indent is None:
                style["text-indent"] = "2em"
                res.notes.append("<p> normalized with text-indent: 2em")
            elif indent.strip().lower() not in ("2em", "0", "0em", "0px"):
                res.hard_failures.append(
                    f"<p> has unsupported text-indent {indent!r}"
                )
            p.attrs["style"] = _serialize_style(style)

    # 7) Image inventory.
    for img in soup.find_all("img"):
        src = str(img.attrs.get("src") or "")
        if not src:
            res.hard_failures.append("<img> without src attribute")
            continue
        if src.startswith(("http://", "https://", "//")):
            res.hard_failures.append(
                f"remote image src {src!r} is not allowed in body (SSRF/file boundary)"
            )
            continue
        res.image_srcs.append(src)

    return str(soup), res


# ---------------------------------------------------------------------------
# Duplicate scan
# ---------------------------------------------------------------------------

def scan_duplicates(html: str) -> list[str]:
    """Detect exact-duplicate tables and near-duplicate paragraphs."""
    issues: list[str] = []
    soup = BeautifulSoup(html, "html.parser")

    seen_tables: dict[str, int] = {}
    for table in soup.find_all("table"):
        key = _normalize_text(table.get_text("|"))
        if key in seen_tables:
            issues.append(f"duplicate table (matches table #{seen_tables[key]})")
        else:
            seen_tables[key] = len(seen_tables) + 1

    seen_paras: dict[str, int] = {}
    for p in soup.find_all("p"):
        text = _normalize_text(p.get_text())
        if len(text) < 20:
            continue
        if text in seen_paras:
            issues.append(
                f"duplicate paragraph (matches paragraph #{seen_paras[text]})"
            )
        else:
            seen_paras[text] = len(seen_paras) + 1
    return issues


# ---------------------------------------------------------------------------
# Tool
# ---------------------------------------------------------------------------

class WechatHtmlPackager(BaseTool):
    name = "wechat_html_packager"
    version = "0.1.0"
    tier = ToolTier.PUBLISH
    capability = "publish"
    provider = "local"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.DETERMINISTIC
    runtime = ToolRuntime.LOCAL

    dependencies = ["python:bs4", "python:markdown", "python:PIL"]
    install_instructions = (
        "Runs locally: pip install beautifulsoup4 markdown Pillow (see requirements.txt)."
    )

    agent_skills = []

    capabilities = [
        "wechat_html_sanitize",
        "wechat_bundle_package",
        "bundle_hash",
        "duplicate_scan",
        "quality_report",
    ]
    supports = {
        "local_offline": True,
        "free": True,
        "uploads": False,
    }
    side_effects = [
        "writes a local WeChat publish bundle under export_dir",
    ]
    resource_profile = ResourceProfile(cpu_cores=1, ram_mb=256, disk_mb=200)

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        try:
            return self._run(inputs)
        except Exception as exc:  # deterministic tool: never leak partial state
            return ToolResult(
                success=False,
                error=f"wechat_html_packager failed: {exc}",
            )

    # ------------------------------------------------------------------
    # Implementation
    # ------------------------------------------------------------------

    def _run(self, inputs: dict[str, Any]) -> ToolResult:
        export_dir = Path(inputs["export_dir"]).resolve()
        editorial = inputs.get("editorial_article") or {}
        visual_plan = inputs.get("article_visual_plan") or {}
        fact_check = inputs.get("fact_check_report") or {}
        workspace_dir = Path(inputs.get("workspace_dir") or ".")

        export_dir.mkdir(parents=True, exist_ok=True)
        assets_dir = export_dir / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)

        title = inputs.get("title") or editorial.get("title", "")
        digest = inputs.get("digest") or editorial.get("digest", "")
        author = inputs.get("author") or editorial.get("author", "")

        # 1) Markdown -> HTML.
        md_text = editorial.get("body_markdown", "")
        md = _markdown_converter()
        raw_html = md.convert(md_text)

        # 2) Sanitize.
        clean_html, sres = sanitize_html(
            raw_html,
            body_paragraph_indent=bool(inputs.get("body_paragraph_indent", True)),
            max_body_font_size=float(inputs.get("max_body_font_size", 14)),
            max_font_size=float(inputs.get("max_font_size", 15)),
        )

        # 3) Copy + validate media assets; rewrite img src to assets/... paths.
        inline_map, media_manifest, hard_failures_extra = self._resolve_media(
            clean_html,
            sres,
            visual_plan,
            export_dir,
            assets_dir,
            workspace_dir,
        )
        clean_html = _rewrite_image_srcs(clean_html, inline_map)

        # 4) Duplicate scan.
        dup_issues = scan_duplicates(clean_html)
        for issue in dup_issues:
            sres.hard_failures.append(issue)

        # 5) Cover.
        cover_hashes: dict[str, str] = {}
        cover_rel, cover_err = self._resolve_cover(
            visual_plan, export_dir, assets_dir, workspace_dir
        )
        if cover_rel:
            cover_hashes[cover_rel] = sha256_file(assets_dir / Path(cover_rel).name)
        else:
            sres.hard_failures.append(cover_err or "cover asset missing")

        # 6) Deterministic hash of the normalized fragment.
        normalized_html = _normalize_fragment(clean_html)
        bundle_hash = canonical_bundle_hash(
            normalized_html, title, digest, cover_hashes.get(cover_rel or "", ""), cover_hashes
        )

        # 7) Write bundle files.
        files = self._write_bundle_files(
            export_dir=export_dir,
            body_fragment=normalized_html,
            title=title,
            author=author,
            digest=digest,
            cover_rel=cover_rel,
            media_manifest=media_manifest,
            fact_check=fact_check,
            issues=sres,
            cover_hash=cover_hashes.get(cover_rel or "", ""),
            bundle_hash=bundle_hash,
        )

        hard_failures = list(dict.fromkeys(sres.hard_failures))
        quality_report = {
            "hard_failures": len(hard_failures),
            "failures": hard_failures,
            "warnings": sres.warnings,
            "notes": sres.notes,
            "duplicate_scan": dup_issues,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        }

        artifact = {
            "version": "1.0",
            "export_dir": str(export_dir),
            "body_fragment_path": str(files["wechat_body_fragment.html"]),
            "draft_payload_path": str(files["draft_payload.template.json"]),
            "media_manifest_path": str(files["media_upload_manifest.json"]),
            "trace_map_path": str(files["trace_map.json"]),
            "quality_report": {"hard_failures": len(hard_failures)},
            "bundle_hash": bundle_hash,
            "file_hashes": {
                p.name: sha256_file(p) for p in files.values() if p.exists()
            },
            "title": title,
            "digest": digest,
        }

        if hard_failures:
            return ToolResult(
                success=False,
                data={
                    "artifact": artifact,
                    "quality_report": quality_report,
                    "hard_failures": hard_failures,
                },
                artifacts=[str(f) for f in files.values()],
                error=(
                    f"Package blocked: {len(hard_failures)} hard failure(s) — "
                    + "; ".join(hard_failures[:5])
                ),
            )
        return ToolResult(
            success=True,
            data={
                "artifact": artifact,
                "quality_report": quality_report,
                "bundle_hash": bundle_hash,
            },
            artifacts=[str(f) for f in files.values()],
        )

    # ------------------------------------------------------------------

    def _resolve_media(
        self,
        clean_html: str,
        sres: _SanitizeResult,
        visual_plan: dict,
        export_dir: Path,
        assets_dir: Path,
        workspace_dir: Path,
    ) -> tuple[dict[str, str], list[dict], list[str]]:
        """Map body image srcs + plan illustrations into export assets/.

        Returns (src_rewrite_map, media_manifest, extra_hard_failures).
        """
        soup = BeautifulSoup(clean_html, "html.parser")
        src_rewrite: dict[str, str] = {}
        manifest: list[dict] = []
        extra: list[str] = []
        used_names: set[str] = set()

        def copy_asset(src_path: Path, role: str, placement: str = "") -> Optional[str]:
            if src_path.suffix.lower() not in IMAGE_EXTS:
                extra.append(f"asset {src_path} is not PNG/JPEG/JPG")
                return None
            if not src_path.exists():
                extra.append(f"asset not found: {src_path}")
                return None
            idx = len(used_names) + 1
            ext = src_path.suffix.lower().replace("jpeg", "jpg")
            name = f"inline_{idx:02d}{ext}" if role == "inline" else f"cover_4_3{ext}"
            while name in used_names:
                idx += 1
                name = f"inline_{idx:02d}{ext}"
            used_names.add(name)
            target = assets_dir / name
            try:
                import shutil
                shutil.copyfile(src_path, target)
            except OSError as exc:
                extra.append(f"copy failed for {src_path}: {exc}")
                return None
            manifest.append({
                "local_path": str(src_path),
                "bundle_path": f"assets/{name}",
                "role": role,
                "placement": placement,
                "sha256": sha256_file(target),
                "size_bytes": target.stat().st_size,
            })
            return f"assets/{name}"

        # Body images referenced in markdown resolve against the workspace.
        for img in soup.find_all("img"):
            src = str(img.attrs.get("src") or "")
            if not src or src.startswith(("http://", "https://", "//")):
                continue
            candidate = _resolve_asset_path(src, workspace_dir, export_dir)
            if candidate is None:
                extra.append(f"body image src {src!r} outside allowed roots")
                continue
            rel = copy_asset(candidate, "inline", placement=src)
            if rel:
                src_rewrite[src] = rel

        # Plan illustrations not referenced by the body are still shipped when
        # they carry an explicit path (they may be placed by the agent later).
        for illus in visual_plan.get("illustrations", []) or []:
            raw = str(illus.get("path") or illus.get("asset_path") or "")
            if not raw:
                continue
            candidate = _resolve_asset_path(str(raw), workspace_dir, export_dir)
            if candidate is None:
                extra.append(f"illustration {raw!r} outside allowed roots")
                continue
            if candidate.name in src_rewrite.values():
                continue
            copy_asset(candidate, "inline", placement=illus.get("placement", ""))

        return src_rewrite, manifest, extra

    def _resolve_cover(
        self,
        visual_plan: dict,
        export_dir: Path,
        assets_dir: Path,
        workspace_dir: Path,
    ) -> tuple[Any, Any]:
        """Return (success_value, error). Success value is (cover_rel, hashes)."""
        cover = visual_plan.get("cover") or {}
        raw = str(cover.get("path") or "")
        if not raw:
            return None, "cover has no path in article_visual_plan"
        candidate = _resolve_asset_path(str(raw), workspace_dir, export_dir)
        if candidate is None or not candidate.exists():
            return None, f"cover not found: {raw}"
        if candidate.suffix.lower() not in IMAGE_EXTS:
            return None, f"cover {candidate} is not PNG/JPEG/JPG"
        try:
            with Image.open(candidate) as im:
                w, h = im.size
            if w <= 0 or h <= 0 or abs((w / h) - (4 / 3)) > 0.02:
                return None, f"cover {candidate} is not 4:3 ({w}x{h})"
        except OSError as exc:
            return None, f"cover unreadable: {exc}"
        ext = candidate.suffix.lower().replace("jpeg", "jpg")
        target = assets_dir / f"cover_4_3{ext}"
        import shutil
        try:
            shutil.copyfile(candidate, target)
        except OSError as exc:
            return None, f"cover copy failed: {exc}"
        return f"assets/cover_4_3{ext}", None

    # ------------------------------------------------------------------

    def _write_bundle_files(
        self,
        *,
        export_dir: Path,
        body_fragment: str,
        title: str,
        author: str,
        digest: str,
        cover_rel: Optional[str],
        media_manifest: list[dict],
        fact_check: dict,
        issues: _SanitizeResult,
        cover_hash: str,
        bundle_hash: str,
    ) -> dict[str, Path]:
        paths: dict[str, Path] = {}

        body_path = export_dir / "wechat_body_fragment.html"
        body_path.write_text(body_fragment, encoding="utf-8")
        paths["wechat_body_fragment.html"] = body_path

        payload = {
            "title": title,
            "author": author,
            "digest": digest,
            "content": "{{BODY_HTML}}",  # replaced by draft_upload after CDN mapping
            "content_source_url": "",
            "thumb_media_id": "{{THUMB_MEDIA_ID}}",
            "need_open_comment": 0,
            "only_fans_can_comment": 0,
        }
        payload_path = export_dir / "draft_payload.template.json"
        payload_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        paths["draft_payload.template.json"] = payload_path

        manifest_path = export_dir / "media_upload_manifest.json"
        manifest_path.write_text(
            json.dumps(media_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        paths["media_upload_manifest.json"] = manifest_path

        trace = {
            "bundle_hash": bundle_hash,
            "cover": cover_rel,
            "media_count": len(media_manifest),
            "provenance": {
                "editorial_article": "wechat_body_fragment.html + draft_payload.template.json",
                "article_visual_plan": "media_upload_manifest.json + assets/",
                "fact_check_report": "quality_report.md + source_scope_report.md",
            },
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        trace_path = export_dir / "trace_map.json"
        trace_path.write_text(
            json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        paths["trace_map.json"] = trace_path

        quality_lines = [
            "# WeChat Publish Bundle — Quality Report",
            "",
            f"- Bundle SHA-256: `{bundle_hash}`",
            f"- Hard failures: {len(issues.hard_failures)}",
            f"- Warnings: {len(issues.warnings)}",
            f"- Normalization notes: {len(issues.notes)}",
            "",
        ]
        if issues.hard_failures:
            quality_lines.append("## Hard failures")
            for f_ in dict.fromkeys(issues.hard_failures):
                quality_lines.append(f"- {f_}")
        if issues.warnings:
            quality_lines.append("## Warnings")
            for w in issues.warnings:
                quality_lines.append(f"- {w}")
        if issues.notes:
            quality_lines.append("## Normalization notes")
            for n in issues.notes:
                quality_lines.append(f"- {n}")
        qpath = export_dir / "quality_report.md"
        qpath.write_text("\n".join(quality_lines) + "\n", encoding="utf-8")
        paths["quality_report.md"] = qpath

        sources = _extract_sources(fact_check)
        scope_lines = [
            "# Source Scope Report",
            "",
            "Sources mapped to claims in the fact-check report (selected sources "
            "for the published article):",
            "",
        ]
        if sources:
            for src in sources:
                scope_lines.append(f"- {src}")
        else:
            scope_lines.append("- no sources recorded in fact_check_report")
        scope_lines.append("")
        scope_lines.append(
            "> Process notes, credential values and access tokens are never "
            "included in this report."
        )
        spath = export_dir / "source_scope_report.md"
        spath.write_text("\n".join(scope_lines) + "\n", encoding="utf-8")
        paths["source_scope_report.md"] = spath

        return paths


# ---------------------------------------------------------------------------
# Module helpers
# ---------------------------------------------------------------------------

def _markdown_converter():
    import markdown
    return markdown.Markdown(
        extensions=["tables", "fenced_code", "sane_lists", "nl2br"],
        output_format="html",
    )


def _normalize_fragment(fragment: str) -> str:
    """Stable textual normalization for hashing (whitespace-insensitive)."""
    return re.sub(r"\s+", " ", fragment).strip()


def _resolve_asset_path(
    raw: str, workspace_dir: Path, export_dir: Path
) -> Optional[Path]:
    """Resolve a local asset path, refusing anything outside the workspace.

    Absolute paths are accepted only when they live under the workspace root;
    relative paths resolve against the workspace (or the export dir as a
    fallback, for pre-staged bundles). Remote URLs never resolve here.
    """
    p = Path(raw)
    if p.is_absolute():
        try:
            p.resolve().relative_to(workspace_dir.resolve())
            return p.resolve()
        except ValueError:
            return None
    for base in (workspace_dir, export_dir):
        candidate = (base / p).resolve()
        try:
            candidate.relative_to(workspace_dir.resolve())
            if candidate.exists():
                return candidate
        except ValueError:
            continue
    return None


def _rewrite_image_srcs(html: str, mapping: dict[str, str]) -> str:
    if not mapping:
        return html
    soup = BeautifulSoup(html, "html.parser")
    for img in soup.find_all("img"):
        src = str(img.attrs.get("src") or "")
        if src in mapping:
            img.attrs["src"] = mapping[src]
    return str(soup)


def _extract_sources(fact_check: dict) -> list[str]:
    sources: list[str] = []
    for check in fact_check.get("claim_checks", []) or []:
        for ref in check.get("evidence_refs", []) or []:
            if isinstance(ref, str) and ref not in sources:
                sources.append(ref)
    return sources
