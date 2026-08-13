"""Regenerate the 3 sample shots with v3 prompts (>=10s, near framing)."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ["https_proxy"] = "http://127.0.0.1:4780"
os.environ["http_proxy"] = "http://127.0.0.1:4780"

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import agnes_client  # noqa: E402
from tools.tool_registry import registry  # noqa: E402

PROJ = ROOT / "projects" / "dont-look-back"
PROMPTS = PROJ / "prompts"
VIDEO = PROJ / "assets" / "video"
ART = PROJ / "artifacts"

SAMPLES = ["P-S02", "C3-S04", "C7-S03"]

registry.discover()
tool = registry._tools["agnes_video"]


def load_prompt(shot_id: str) -> str:
    text = (PROMPTS / f"prompt_{shot_id}.txt").read_text(encoding="utf-8")
    return text.split("\n", 1)[1].strip()


def main() -> int:
    results: dict[str, dict] = {}

    # submit all three (poll=False, rate limit handled by client)
    for shot_id in SAMPLES:
        prompt = load_prompt(shot_id)
        res = tool.execute({
            "prompt": prompt,
            "operation": "text_to_video",
            "width": 1280, "height": 720,
            "num_frames": 241, "frame_rate": 24,
            "poll": False,
            "output_path": str(VIDEO / f"sample_v3_{shot_id}.mp4"),
        })
        print(f"[submit] {shot_id}: success={res.success}", flush=True)
        if res.success:
            results[shot_id] = {
                "task_id": res.data["task_id"],
                "video_id": res.data.get("video_id"),
                "prompt_sha256": res.data.get("prompt_sha256"),
            }
        else:
            print(f"[submit] {shot_id} FAILED: {res.error}", flush=True)
            results[shot_id] = {"error": res.error}
        time.sleep(2)

    # poll each
    for shot_id, spec in results.items():
        if "error" in spec:
            continue
        print(f"[poll] {shot_id} task={spec['task_id']} waiting...", flush=True)
        try:
            final = agnes_client.wait_for_video(
                spec["task_id"], video_id=spec.get("video_id"),
                poll_interval_seconds=30, max_wait_seconds=2400,
            )
            spec["final"] = final
            url = agnes_client.find_media_url(final, agnes_client.VIDEO_URL_KEYS)
            if url:
                out = VIDEO / f"sample_v3_{shot_id}.mp4"
                agnes_client.download_url(url, out, timeout=600)
                spec["local_path"] = str(out)
                print(f"[download] {shot_id} -> {out} ({out.stat().st_size} bytes)", flush=True)
            else:
                print(f"[download] {shot_id}: no media URL", flush=True)
        except Exception as exc:
            print(f"[poll] {shot_id} FAILED: {exc}", flush=True)
            spec["error"] = str(exc)

    (ART / "sample_v3_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== V3 SAMPLE SUMMARY ===", flush=True)
    for shot_id, r in results.items():
        status = r.get("local_path", r.get("error", "?"))
        print(shot_id, "->", status, flush=True)
    print("saved:", ART / "sample_v3_results.json", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
