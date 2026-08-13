from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from tools.video.agnes_video import AgnesVideo


def test_agnes_i2v_uses_current_top_level_image_contract():
    payload = AgnesVideo()._build_payload({
        "prompt": "subtle breathing; keep identity stable",
        "operation": "image_to_video",
        "image_url": "https://example.com/start.png",
        "num_frames": 121,
        "frame_rate": 24,
    })

    assert payload["image"] == "https://example.com/start.png"
    assert "extra_body" not in payload


def test_agnes_keyframes_keep_extra_body_contract():
    payload = AgnesVideo()._build_payload({
        "prompt": "smooth continuous transition",
        "operation": "keyframes",
        "image_urls": ["https://example.com/k1.png", "https://example.com/k2.png"],
        "num_frames": 121,
        "frame_rate": 24,
    })

    assert payload["extra_body"] == {
        "mode": "keyframes",
        "image": ["https://example.com/k1.png", "https://example.com/k2.png"],
    }


@pytest.mark.parametrize("frame_rate,num_frames", [(0, 121), (61, 121), (24, 120), (24, 449)])
def test_agnes_rejects_invalid_timing(frame_rate: int, num_frames: int):
    with pytest.raises(ValueError):
        AgnesVideo()._build_payload({
            "prompt": "a shot",
            "frame_rate": frame_rate,
            "num_frames": num_frames,
        })


def test_agnes_execute_polls_with_video_id_and_returns_hashes(tmp_path: Path):
    output = tmp_path / "clip.mp4"

    def fake_download(_url: str, path: Path, **_kwargs):
        path.write_bytes(b"video")

    with (
        patch("tools.video.agnes_video.agnes_client.has_api_key", return_value=True),
        patch("tools.video.agnes_video.agnes_client.post_json", return_value={
            "task_id": "task-1", "video_id": "video-1", "status": "queued"
        }),
        patch("tools.video.agnes_video.agnes_client.wait_for_video", return_value={
            "status": "completed", "seconds": "5.0", "size": "1152x768",
            "metadata": {"url": "https://example.com/clip.mp4", "size_mapping": {"adjusted": False}},
        }) as wait,
        patch("tools.video.agnes_video.agnes_client.download_url", side_effect=fake_download),
        patch("tools.video._shared.probe_output", return_value={"duration": 5.0}),
    ):
        result = AgnesVideo().execute({"prompt": "a stable shot", "output_path": str(output), "num_frames": 121})

    assert result.success
    wait.assert_called_once()
    assert wait.call_args.kwargs["video_id"] == "video-1"
    assert result.data["task_id"] == "task-1"
    assert result.data["video_id"] == "video-1"
    assert len(result.data["prompt_sha256"]) == 64
    assert len(result.data["payload_sha256"]) == 64
