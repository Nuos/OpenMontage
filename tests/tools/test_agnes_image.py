from pathlib import Path
from unittest.mock import patch

from tools.graphics.agnes_image import AgnesImage


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def test_registry_contract_points_to_present_layer3_skill() -> None:
    tool = AgnesImage()
    assert tool.agent_skills == ["image-gen-usage"]

    skill_path = (
        PROJECT_ROOT / ".agents" / "skills" / "image-gen-usage" / "SKILL.md"
    )
    content = skill_path.read_text(encoding="utf-8")
    assert "agnes-image-2.1-flash" in content
    assert "Do not send `response_format`" in content
    assert "source_url" in content
    assert "1 RPM" in content
    assert "Gate 01" in content


def test_registry_schema_does_not_advertise_unsupported_response_format() -> None:
    tool = AgnesImage()
    properties = tool.get_info()["input_schema"]["properties"]
    assert "response_format" not in properties
    assert tool.supports["rate_limit_rpm"] == 1


def test_execute_preserves_public_source_url_for_downstream_keyframes(tmp_path: Path) -> None:
    output = tmp_path / "keyframe.png"
    source_url = "https://cdn.example.test/keyframe.png"

    def fake_download(_url: str, path: Path, timeout: int) -> None:
        path.write_bytes(b"png")

    with (
        patch("tools.graphics.agnes_image.agnes_client.has_api_key", return_value=True),
        patch(
            "tools.graphics.agnes_image.agnes_client.post_json",
            return_value={"data": [{"url": source_url}]},
        ),
        patch(
            "tools.graphics.agnes_image.agnes_client.find_media_url",
            return_value=source_url,
        ),
        patch("tools.graphics.agnes_image.agnes_client.find_b64_image", return_value=None),
        patch(
            "tools.graphics.agnes_image.agnes_client.download_url",
            side_effect=fake_download,
        ),
    ):
        result = AgnesImage().execute(
            {"prompt": "stable keyframe", "output_path": str(output)}
        )

    assert result.success is True
    assert result.data["source_url"] == source_url
    assert result.data["output_path"] == str(output)
    assert output.exists()


def test_execute_omits_unsupported_response_format(tmp_path: Path) -> None:
    output = tmp_path / "keyframe.png"
    captured = {}

    def fake_post(_path: str, payload: dict, timeout: int) -> dict:
        captured.update(payload)
        return {"data": [{"url": "https://cdn.example.test/keyframe.png"}]}

    def fake_download(_url: str, path: Path, timeout: int) -> None:
        path.write_bytes(b"png")

    with (
        patch("tools.graphics.agnes_image.agnes_client.has_api_key", return_value=True),
        patch("tools.graphics.agnes_image.agnes_client.post_json", side_effect=fake_post),
        patch(
            "tools.graphics.agnes_image.agnes_client.find_media_url",
            return_value="https://cdn.example.test/keyframe.png",
        ),
        patch("tools.graphics.agnes_image.agnes_client.find_b64_image", return_value=None),
        patch(
            "tools.graphics.agnes_image.agnes_client.download_url",
            side_effect=fake_download,
        ),
    ):
        result = AgnesImage().execute(
            {
                "prompt": "stable keyframe",
                "response_format": "url",
                "output_path": str(output),
            }
        )

    assert result.success is True
    assert "response_format" not in captured
