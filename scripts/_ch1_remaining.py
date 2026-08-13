"""Chapter 1 full production: C1-S01..C1-S04 (keyframe -> review -> I2V -> download).
C1-S01 already done; this run does C1-S02, C1-S03, C1-S04 with SSL retry loop.
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

os.environ["https_proxy"] = "http://127.0.0.1:4780"
os.environ["http_proxy"] = "http://127.0.0.1:4780"

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import agnes_client  # noqa: E402
from tools.tool_registry import registry  # noqa: E402

PROJ = ROOT / "projects" / "dont-look-back"
IMAGES = PROJ / "assets" / "images"
VIDEO = PROJ / "assets" / "video"
ART = PROJ / "artifacts"
OLLAMA = "http://127.0.0.1:11434/api/generate"

CH1 = {
    "C1-S02": (
        "Medium close-up tracking still: young man, long loose black hair, barefoot, gaunt, mud and dried blood on skin, "
        "tattered coarse linen tunic, sprinting through primeval jungle mid-stride, arms pumping, sweat and mud flying; "
        "blurred wet foliage rushing past behind, hazy yellow light. Cinematic realism, no text, no watermark."
    ),
    "C1-S03": (
        "Medium close-up: face of the oldest runner filling the frame — weathered scarred face, short gray-streaked beard, "
        "hunched shoulders, ragged dark linen, barefoot, muddy bloodied skin; mouth open shouting, determined desperate eyes; "
        "blurred jungle rushing past, hazy yellow light. Cinematic realism, no text, no watermark."
    ),
    "C1-S04": (
        "Close-up of muddy ground at the edge of a looping forest: a row of fresh muddy footprints all pointing forward in wet "
        "brown mud, one bare foot stopping beside them; scratched shins and mud-caked trouser hems at frame bottom; no tracks "
        "leading back. Hazy yellow jungle light, cinematic realism, no text, no watermark."
    ),
}
CH1_MOTION = {
    "C1-S02": "He keeps sprinting forward, limbs pumping in a continuous running cycle, hair and tunic flapping, sweat drops flying, mud splashing underfoot; camera holds the medium close-up tracking feel; jungle rushes past blurred. 10 seconds, one continuous take.",
    "C1-S03": "He runs while shouting, jaw and cheeks working, head bobbing with each stride, shoulders heaving; face and scars stay fixed; blurred foliage rushes past. 10 seconds, one continuous take.",
    "C1-S04": "His bare foot lifts and steps forward out of frame, a new footprint pressing into the mud; leaves sway faintly in the corner; existing footprints stay fixed. 10 seconds, one continuous take.",
}


def ask_minicpm(image_path: Path, question: str) -> str:
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    data = json.dumps({"model": "openbmb/minicpm-v4.6", "prompt": question, "images": [b64],
                       "stream": False, "options": {"temperature": 0.1, "num_predict": 250}}).encode()
    req = urllib.request.Request(OLLAMA, data=data, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(req, timeout=300)
    return re.sub(r"<think>.*?</think>", "", json.loads(resp.read())["response"], flags=re.S).strip()


def submit_with_retry(fn, max_attempts: int = 8, pause: int = 30):
    for attempt in range(1, max_attempts + 1):
        try:
            res = fn()
            if res.success:
                return res
            print(f"  attempt {attempt} failed: {res.error}", flush=True)
        except Exception as exc:
            print(f"  attempt {attempt} exception: {exc}", flush=True)
        time.sleep(pause)
    return None


def main() -> int:
    registry.discover()
    img_tool = registry._tools["agnes_image"]
    vid_tool = registry._tools["agnes_video"]
    report: dict = {}

    for shot_id, kf_prompt in CH1.items():
        print(f"\n=== {shot_id} ===", flush=True)
        entry: dict = {"shot_id": shot_id}

        # 1) keyframe (with retry)
        kf_path = IMAGES / f"kf_{shot_id}.png"
        res = submit_with_retry(lambda: img_tool.execute({
            "prompt": kf_prompt, "width": 1280, "height": 720, "output_path": str(kf_path)}))
        if not res:
            entry["error"] = "keyframe failed after retries"
            report[shot_id] = entry
            continue
        url = res.data.get("source_url")
        entry["keyframe"] = str(kf_path)
        entry["keyframe_url"] = url
        print(f"[keyframe] OK url={url}", flush=True)

        # 2) miniCPM keyframe review
        entry["keyframe_review"] = ask_minicpm(kf_path, "看这张图答4问：1)主体？2)景别特写近景还是全景？3)有无水印/明显变形伪影？4)是否清晰。编号简短回答。")
        print(f"[kf-review] {entry['keyframe_review'][:150]}", flush=True)

        # 3) I2V submit with retry
        def do_i2v():
            return vid_tool.execute({
                "prompt": CH1_MOTION[shot_id], "operation": "image_to_video", "image_url": url,
                "width": 1280, "height": 720, "num_frames": 241, "frame_rate": 24,
                "poll": False, "output_path": str(VIDEO / f"ch1_{shot_id}.mp4")})
        vres = submit_with_retry(do_i2v)
        if not vres:
            entry["error"] = "i2v submit failed after retries"
            report[shot_id] = entry
            continue
        tid = vres.data["task_id"]
        entry["task_id"] = tid
        print(f"[i2v] OK task={tid}", flush=True)

        # 4) poll + download
        final = agnes_client.wait_for_video(tid, video_id=vres.data.get("video_id"), max_wait_seconds=2400)
        vurl = agnes_client.find_media_url(final, agnes_client.VIDEO_URL_KEYS)
        if vurl:
            out = VIDEO / f"ch1_{shot_id}.mp4"
            agnes_client.download_url(vurl, out, timeout=600)
            entry["video"] = str(out)
            entry["size"] = out.stat().st_size
            print(f"[video] OK {out} ({out.stat().st_size} bytes)", flush=True)
        else:
            entry["error"] = "no media URL"
            print("[video] no media URL", flush=True)

        report[shot_id] = entry

    (ART / "ch1_production.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== CHAPTER 1 SUMMARY ===", flush=True)
    for sid, e in report.items():
        print(sid, "->", e.get("video", e.get("error", "?")), flush=True)
    print("saved:", ART / "ch1_production.json", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
