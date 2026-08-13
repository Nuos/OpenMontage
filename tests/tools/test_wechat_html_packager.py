"""wechat_html_packager tests (devplan test plan F).

Covers sanitization (forbidden tags/attrs/links, font-size and text-indent
rules, CSS whitelist), asset handling, duplicate scan, required bundle files,
deterministic hashing, and hard-failure blocking.
"""

import json
import sys
from pathlib import Path

import pytest
from PIL import Image

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
sys.path.insert(0, PROJECT_ROOT)

from schemas.artifacts import validate_artifact
from tools.publishers.wechat_html_packager import (
    REQUIRED_BUNDLE_FILES,
    WechatHtmlPackager,
    canonical_bundle_hash,
    sanitize_html,
    scan_duplicates,
)

TOOL = WechatHtmlPackager()


# ---------------------------------------------------------------------------
# sanitize_html
# ---------------------------------------------------------------------------

def test_removes_script_style_iframe():
    clean, res = sanitize_html(
        "<p>x</p><script>alert(1)</script><style>p{}</style><iframe src='x'></iframe>"
    )
    assert "<script" not in clean and "<iframe" not in clean and "<style" not in clean
    assert "alert" not in clean
    assert "iframe" in " ".join(res.hard_failures)  # content loss -> hard failure
    assert "script" in " ".join(res.warnings)


def test_strips_class_id_data_and_on_attributes():
    clean, res = sanitize_html(
        '<p class="c" id="i" data-x="1" onclick="evil()">text</p>'
    )
    assert 'class="c"' not in clean and 'id="i"' not in clean
    assert "data-x" not in clean and "onclick" not in clean


def test_rejects_hyperlink_but_keeps_text():
    clean, res = sanitize_html('<p><a href="https://example.com">链接</a></p>')
    assert "链接" in clean
    assert "href" not in clean
    assert any("hyperlink" in f for f in res.hard_failures)


def test_font_size_enforced():
    clean, res = sanitize_html('<p style="font-size: 16px">大</p>')
    assert any("exceeds limit" in f for f in res.hard_failures)
    clean2, res2 = sanitize_html('<p>正常</p>')
    assert "font-size: 14px" in clean2
    assert not res2.hard_failures


def test_heading_font_size_15px_cap():
    clean, res = sanitize_html('<h2 style="font-size: 20px">标题</h2>')
    assert any("exceeds limit 15" in f for f in res.hard_failures)


def test_body_paragraph_indent_2em():
    clean, _ = sanitize_html("<p>首行缩进</p>")
    assert "text-indent: 2em" in clean
    clean2, res2 = sanitize_html('<p style="text-indent: 0">无缩进</p>')
    assert "text-indent: 0" in clean2
    assert not res2.hard_failures


def test_css_whitelist_enforced():
    clean, res = sanitize_html(
        '<p style="color: red; position: absolute; background: url(x)">t</p>'
    )
    assert "position" not in clean and "background:" not in clean
    assert any("position" in f for f in res.hard_failures)


def test_remote_image_rejected():
    clean, res = sanitize_html('<p><img src="https://evil.com/x.png"></p>')
    assert any("remote image" in f for f in res.hard_failures)


def test_html_comments_stripped():
    clean, _ = sanitize_html("<p>x</p><!-- claim:c1 --><p>y</p>")
    assert "claim:c1" not in clean


def test_duplicate_scan_detects_tables_and_paragraphs():
    long_para = "完全相同的段落内容内容内容内容内容内容内容内容"
    html = ("<table><tr><td>a</td></tr></table>"
            "<table><tr><td>a</td></tr></table>"
            f"<p>{long_para}</p><p>{long_para}</p>")
    issues = scan_duplicates(html)
    assert len(issues) == 2


# ---------------------------------------------------------------------------
# Tool-level packaging
# ---------------------------------------------------------------------------

def _fixture_workspace(tmp_path: Path) -> dict:
    assets = tmp_path / "assets"
    assets.mkdir(exist_ok=True)
    Image.new("RGB", (800, 600), "red").save(assets / "cover.png")
    Image.new("RGB", (400, 300), "blue").save(assets / "chart.png")
    editorial = {
        "version": "1.0", "title": "测试标题", "author": "作者", "digest": "摘要",
        "body_markdown": "## 开头\n\n正文段落。\n\n![数据图](assets/chart.png)\n\n结尾。",
        "word_count": 20, "dedup_report": {"passed": True},
    }
    visual_plan = {
        "version": "1.0",
        "cover": {"aspect_ratio": "4:3", "status": "approved", "path": "assets/cover.png"},
        "illustrations": [{"path": "assets/chart.png", "placement": "body"}],
    }
    fact_check = {
        "version": "1.0", "claim_checks": [], "hard_blockers": [],
        "unsupported_publishable_claims": [], "credential_leak_detected": False,
    }
    return {"editorial_article": editorial, "article_visual_plan": visual_plan,
            "fact_check_report": fact_check, "workspace_dir": str(tmp_path)}


def test_package_success_and_required_files(tmp_path):
    export_dir = tmp_path / "bundle"
    inputs = _fixture_workspace(tmp_path)
    inputs["export_dir"] = str(export_dir)
    res = TOOL.execute(inputs)
    assert res.success, res.error
    for name in REQUIRED_BUNDLE_FILES:
        assert (export_dir / name).exists(), f"missing {name}"
    assert (export_dir / "assets" / "cover_4_3.png").exists()
    assert (export_dir / "assets" / "inline_01.png").exists()


def test_package_artifact_schema_valid(tmp_path):
    inputs = _fixture_workspace(tmp_path)
    inputs["export_dir"] = str(tmp_path / "bundle")
    res = TOOL.execute(inputs)
    validate_artifact("wechat_publish_bundle", res.data["artifact"])


def test_bundle_hash_deterministic(tmp_path):
    inputs = _fixture_workspace(tmp_path)
    inputs["export_dir"] = str(tmp_path / "b1")
    h1 = TOOL.execute(inputs).data["bundle_hash"]
    inputs2 = _fixture_workspace(tmp_path)
    inputs2["export_dir"] = str(tmp_path / "b2")
    h2 = TOOL.execute(inputs2).data["bundle_hash"]
    assert h1 == h2


def test_canonical_hash_changes_with_content(tmp_path):
    inputs = _fixture_workspace(tmp_path)
    inputs["export_dir"] = str(tmp_path / "b1")
    h1 = TOOL.execute(inputs).data["bundle_hash"]
    inputs["editorial_article"]["title"] = "另一个标题"
    inputs["export_dir"] = str(tmp_path / "b2")
    h2 = TOOL.execute(inputs).data["bundle_hash"]
    assert h1 != h2


def test_hard_failure_blocks_package(tmp_path):
    inputs = _fixture_workspace(tmp_path)
    inputs["export_dir"] = str(tmp_path / "bundle")
    inputs["editorial_article"]["body_markdown"] = (
        '<p style="font-size: 40px">超大文字</p>'
    )
    res = TOOL.execute(inputs)
    assert not res.success
    assert "hard failure" in (res.error or "").lower()
    assert res.data["quality_report"]["hard_failures"] >= 1


def test_missing_cover_blocks_package(tmp_path):
    inputs = _fixture_workspace(tmp_path)
    inputs["article_visual_plan"]["cover"] = {
        "aspect_ratio": "4:3", "status": "approved", "path": "assets/missing.png",
    }
    inputs["export_dir"] = str(tmp_path / "bundle")
    res = TOOL.execute(inputs)
    assert not res.success


def test_non_43_cover_blocks_package(tmp_path):
    inputs = _fixture_workspace(tmp_path)
    assets = tmp_path / "assets"
    assets.mkdir(exist_ok=True)
    Image.new("RGB", (800, 400), "red").save(assets / "cover.png")  # 2:1, not 4:3
    inputs["export_dir"] = str(tmp_path / "bundle")
    res = TOOL.execute(inputs)
    assert not res.success
    assert "4:3" in (res.error or "")


def test_asset_outside_workspace_rejected(tmp_path):
    outside = Path(sys.prefix)  # something definitely outside tmp workspace
    inputs = _fixture_workspace(tmp_path)
    inputs["article_visual_plan"]["cover"] = {
        "aspect_ratio": "4:3", "status": "approved", "path": str(outside / "x.png"),
    }
    inputs["export_dir"] = str(tmp_path / "bundle")
    res = TOOL.execute(inputs)
    assert not res.success


def test_payload_template_shape(tmp_path):
    inputs = _fixture_workspace(tmp_path)
    inputs["export_dir"] = str(tmp_path / "bundle")
    TOOL.execute(inputs)
    payload = json.loads(
        (tmp_path / "bundle" / "draft_payload.template.json").read_text()
    )
    assert payload["content"] == "{{BODY_HTML}}"
    assert "thumb_media_id" in payload


def test_quality_report_marks_zero_failures_on_clean_body(tmp_path):
    inputs = _fixture_workspace(tmp_path)
    inputs["export_dir"] = str(tmp_path / "bundle")
    res = TOOL.execute(inputs)
    report = res.data["quality_report"]
    assert report["hard_failures"] == 0


def test_canonical_bundle_hash_helper():
    h1 = canonical_bundle_hash("<p>x</p>", "t", "d", "c", {"a.png": "h1"})
    h2 = canonical_bundle_hash("<p>x</p>", "t", "d", "c", {"a.png": "h1"})
    h3 = canonical_bundle_hash("<p>x</p>", "t", "d", "c", {"a.png": "h2"})
    assert h1 == h2 != h3
    assert len(h1) == 64
