"""Chapter 1 (C1-S01..C1-S04) keyframe-first production workflow.

Per shot: 1) generate keyframe via agnes_image -> public HTTPS source_url
         2) miniCPM review keyframe (Gate 01 pre-check)
         3) submit I2V (image_to_video) with keyframe URL via agnes_video
         4) poll + download + probe
Uses proxy :4780. Rate limit (65s between POSTs) handled by agnes_client.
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
PROMPTS = PROJ / "prompts"
IMAGES = PROJ / "assets" / "images"
VIDEO = PROJ / "assets" / "video"
ART = PROJ / "artifacts"

OLLAMA = "http://127.0.0.1:11434/api/generate"
MODEL_V = "openbmb/minicpm-v4.6"

# Chapter 1 shots: shot_id -> keyframe prompt (still-image adaptation of the video prompt)
CH1 = {
    "C1-S01": (
        "Medium close-up, one young man's face filling the frame: early twenties, long loose black hair, "
        "barefoot, gaunt, mud and dried blood smeared on skin, scratches on shins, tattered coarse linen tunic. "
        "He is waking — eyes just opened, wide, alert. Background: blurred primeval jungle greens, hazy yellow light. "
        "Cinematic realism, cool-dream tone, no text, no watermark."
    ),
    "C1-S02": (
        "Medium close-up tracking shot frozen as a still: a young man with long loose black hair, barefoot, gaunt, "
        "mud and dried blood on skin, tattered coarse linen tunic, sprinting through a primeval jungle, mid-stride, "
        "arms pumping, sweat and mud flying; blurred wet foliage rushing past behind him, hazy yellow light. "
        "Cinematic realism, no text, no watermark."
    ),
    "C1-S03": (
        "Medium close-up, the face of the oldest runner filling the frame: weathered face covered with old scars, "
        "short gray-streaked beard, hunched shoulders, ragged dark linen clothes, barefoot, skin muddy and bloodied; "
        "mouth open shouting a command ('run forward'), determined desperate eyes; blurred jungle rushing past behind, "
        "hazy yellow light. Cinematic realism, no text, no watermark."
    ),
    "C1-S04": (
        "Close-up of muddy ground at the edge of a looping forest: a row of fresh muddy footprints all pointing forward "
        "in wet brown mud, and one bare foot stopping beside them; scratched shins and mud-caked trouser hems at frame "
        "bottom; no tracks leading back. Hazy yellow jungle light, cinematic realism, no text, no watermark."
    ),
}

# I2V motion prompts (short — what moves, what stays)
CH1_MOTION = {
    "C1-S01": "Animate: his eyes open fully and blink, subtle breathing, hair shifts in a faint breeze, dust motes drift; face and costume stay fixed; the blurred jungle behind stays static. Slow, gentle, 10 seconds.",
    "C1-S02": "Animate: he keeps sprinting forward, limbs pumping in a continuous running cycle, hair and tunic flaps, sweat drops fly, mud splashes under his feet; camera holds the medium close-up tracking feel; jungle rushes past blurred. 10 seconds, one continuous take.",
    "C1-S03": "Animate: he runs while shouting, jaw and cheeks working with the shout, head bobbing with each stride, shoulders heaving; face and scars stay fixed; blurred foliage rushes past. 10 seconds, one continuous take.",
    "C1-S04": "Animate: his bare foot lifts and steps forward out of frame, a new footprint pressing into the mud; leaves sway faintly in the corner; the existing footprints stay fixed. 10 seconds, one continuous take.",
}


def ask_minicpm(image_path: Path, question: str) -> str:
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    data = json.dumps({
        "model": MODEL_V, "prompt": question, "images": [b64],
        "stream": False, "options": {"temperature": 0.1, "num_predict": 300},
    }).encode()
    req = urllib.request.Request(OLLAMA, data=data, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(req, timeout=300)
    return re.sub(r"<think>.*?</think>", "", json.loads(resp.read())["response"], flags=re.S).strip()


def main() -> int:
    registry.discover()
    img_tool = registry._tools["agnes_image"]
    vid_tool = registry._tools["agnes_video"]
    report: dict[str, dict] = {}

    for shot_id, kf_prompt in CH1.items():
        print(f"\n=== {shot_id} ===", flush=True)
        entry: dict = {"shot_id": shot_id}

        # 1) keyframe
        kf_path = IMAGES / f"kf_{shot_id}.png"
        res = img_tool.execute({"prompt": kf_prompt, "width": 1280, "height": 720, "output_path": str(kf_path)})
        if not res.success:
            print(f"[keyframe] FAILED: {res.error}", flush=True)
            entry["error"] = res.error
            report[shot_id] = entry
            continue
        source_url = res.data.get("source_url")
        entry["keyframe"] = str(kf_path)
        entry["keyframe_url"] = source_url
        print(f"[keyframe] OK {kf_path} url={source_url}", flush=True)

        # 2) miniCPM keyframe review
        q = ("看这张图回答4问：1)主体是什么（应是人/丛林相关）？2)景别特写近景还是全景？"
             "3)有无文字水印或明显变形伪影？4)画面是否清晰。编号简短回答。")
        review = ask_minicpm(kf_path, q)
        entry["keyframe_review"] = review
        print(f"[kf-review] {review[:180]}", flush=True)

        # 3) I2V submit (needs the public URL from agnes_image)
        motion = CH1_MOTION[shot_id]
        vid_res = vid_tool.execute({
            "prompt": motion,
            "operation": "image_to_video",
            "image_url": source_url,
            "width": 1280, "height": 720,
            "num_frames": 241, "frame_rate": 24,
            "poll": False,
            "output_path": str(VIDEO / f"ch1_{shot_id}.mp4"),
        })
        if not vid_res.success:
            print(f"[i2v-submit] FAILED: {vid_res.error}", flush=True)
            entry["error"] = vid_res.error
            report[shot_id] = entry
            continue
        tid = vid_res.data["task_id"]
        entry["task_id"] = tid
        print(f"[i2v-submit] OK task={tid}", flush=True)

        # 4) poll + download
        final = agnes_client.wait_for_video(tid, video_id=vid_res.data.get("video_id"), max_wait_seconds=2400)
        url = agnes_client.find_media_url(final, agnes_client.VIDEO_URL_KEYS)
        if url:
            out = VIDEO / f"ch1_{shot_id}.mp4"
            agnes_client.download_url(url, out, timeout=600)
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
