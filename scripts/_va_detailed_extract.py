"""Detailed MiniCPM-V extraction for kungfu-hustle-review.

Per-frame specialized QA passes (one question per aspect) instead of a
single five-aspect call, plus verbatim per-block OCR. Outputs a richer
per-frame analysis used to upgrade visual_analysis / dialogue_analysis.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.tool_registry import registry  # noqa: E402

ROOT = Path("projects/kungfu-hustle-review")
FRAMES_DIR = ROOT / "raw" / "frames"

QUESTIONS = {
    "subject": (
        "Describe EVERY person visible in this frame in detail, one by one: "
        "clothing (color, style, fabric), hairstyle, accessories, distinctive "
        "physical features, expression, apparent role in the scene. If a "
        "person is unclear or distant, say so. Use N/A for absent aspects."
    ),
    "motion": (
        "Describe the ACTION in this frame in temporal detail: what each "
        "person is doing, interactions between people, gestures, body "
        "posture, direction of movement, objects being handled. List in order."
    ),
    "scene": (
        "Describe the SETTING in detail: location type, spatial layout "
        "(left/center/right, foreground/mid/background), time of day, "
        "lighting (direction, color temperature, intensity, shadows), "
        "props/furniture inventory, color palette, overall atmosphere. "
        "List on-screen overlays (subtitles, cards, watermarks) SEPARATELY."
    ),
    "framing": (
        "Describe the FRAMING precisely: shot size (close-up/medium/wide), "
        "subject position in frame, what is in foreground/midground/"
        "background, camera height relative to subjects, any Dutch/tilt "
        "angle, aspect composition. State specifics, not generalities."
    ),
    "camera": (
        "Describe the CAMERA characteristics: movement (static/pan/tilt/"
        "tracking/handheld), lens feel (wide/telephoto), depth of field "
        "(shallow/deep), focus behavior, steadiness, any zoom or rack focus. "
        "If the frame is a freeze from a film, note implied motion."
    ),
    "ocr": (
        "Transcribe ALL burned-in on-screen text (subtitles, cards, labels, "
        "watermarks) VERBATIM, block by block. For each block give: the exact "
        "text, the language (Chinese/English), and its location on screen "
        "(top/bottom/center/left/right). Output as a numbered list. If no "
        "text, answer NONE."
    ),
}


def main() -> None:
    registry.discover()
    tool = registry.get("minicpm_video_understand")
    if tool is None:
        raise RuntimeError("minicpm_video_understand not registered")
    frames = sorted(FRAMES_DIR.glob("*.jpg"))
    timestamps = [5.4, 12.96, 28.58, 38.35, 55.83, 64.68]
    scene_map = {
        0: "scene_000", 1: "scene_000", 2: "scene_001",
        3: "scene_001", 4: "scene_002", 5: "scene_002",
    }

    results = []
    for i, f in enumerate(frames):
        entry = {
            "frame_id": f"frame_{i:04d}",
            "timestamp": timestamps[i],
            "scene_id": scene_map[i],
            "aspects": {},
        }
        for aspect, question in QUESTIONS.items():
            text = ""
            for attempt in range(3):
                r = tool.execute({
                    "input_path": str(f),
                    "task": "qa",
                    "query": question,
                    "scene_id": scene_map[i],
                    "max_frames": 1,
                })
                text = ""
                if r.success and r.data["results"]:
                    text = (r.data["results"][0].get("description") or "").strip()
                if len(text) >= 40:
                    break
                time.sleep(2)
            entry["aspects"][aspect] = text if len(text) >= 40 else f"(retry-failed: {text[:60]})"
            print(f"{entry['frame_id']} {aspect}: {len(entry['aspects'][aspect])} chars", flush=True)
        results.append(entry)

    out = ROOT / "analysis" / "detailed_visual_analysis.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"ALL DONE -> {out}")


if __name__ == "__main__":
    main()
