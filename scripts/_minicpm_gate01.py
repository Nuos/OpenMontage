"""miniCPM visual gate review v2 — short prompts, image-first, strict JSON out."""
from __future__ import annotations

import base64
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJ = ROOT / "projects" / "dont-look-back"
QA = PROJ / "qa"

OLLAMA = "http://127.0.0.1:11434/api/generate"
MODEL = "openbmb/minicpm-v4.6"

SHOTS = {
    "P-S02": {
        "frames": ["P-S02_0.5s.jpg", "P-S02_2.5s.jpg", "P-S02_4.5s.jpg"],
        "question": "看这张图，回答：1)画面里有什么主体？2)是全景大场景还是近景特写？3)有无文字水印？4)有无明显变形或伪影？5)整体画面质量如何？简洁回答。",
    },
    "C3-S04": {
        "frames": ["C3-S04_0.5s.jpg", "C3-S04_2.5s.jpg", "C3-S04_4.5s.jpg"],
        "question": "看这张图，回答：1)画面里有什么主体（人物/怪物/场景）？2)主体形态是否完整清晰？3)是全景还是近景？4)有无文字水印？5)有无明显变形或伪影？简洁回答。",
    },
    "C7-S03": {
        "frames": ["C7-S03_0.5s.jpg", "C7-S03_2.5s.jpg", "C7-S03_4.5s.jpg"],
        "question": "看这张图，回答：1)画面里有什么主体（陀螺仪/书桌/人物）？2)主体是否清晰？3)是全景还是近景/特写？4)有无文字水印？5)有无明显变形或伪影？简洁回答。",
    },
}


def ask_minicpm(image_path: Path, question: str) -> str:
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    data = json.dumps({
        "model": MODEL,
        "prompt": question,
        "images": [b64],
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 400},
    }).encode()
    req = urllib.request.Request(OLLAMA, data=data, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(req, timeout=300)
    return json.loads(resp.read())["response"]


def strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def main() -> int:
    out: dict = {}
    for shot_id, spec in SHOTS.items():
        out[shot_id] = {}
        for frame in spec["frames"]:
            path = QA / frame
            resp = ask_minicpm(path, spec["question"])
            out[shot_id][frame] = strip_think(resp)
            print(f"[{shot_id} {frame}] {out[shot_id][frame][:300]}")
            print("---")
    (PROJ / "artifacts" / "minicpm_review_v2.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved:", PROJ / "artifacts" / "minicpm_review_v2.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
