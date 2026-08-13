"""miniCPM Gate 01 re-review for v3 samples — checklist per shot, PASS/FAIL output."""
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
        "frames": ["P-S02_v3_0.5s.jpg", "P-S02_v3_3s.jpg", "P-S02_v3_6s.jpg", "P-S02_v3_9s.jpg"],
        "question": (
            "看这张图回答5个问题：1)画面主体是什么？（应是一栋建筑立面被白光擦除）"
            "2)景别是近景/特写还是全景大场景？3)是否只有单一主体（没有多栋建筑/车辆/人群）？"
            "4)有无文字水印或明显变形伪影？5)画面是否清晰。用编号简短回答。"
        ),
    },
    "C3-S04": {
        "frames": ["C3-S04_v3_0.5s.jpg", "C3-S04_v3_3s.jpg", "C3-S04_v3_6s.jpg", "C3-S04_v3_9s.jpg"],
        "question": (
            "看这张图回答5个问题：1)画面主体是什么？（应是一个狼头怪物/妖兽，或Y）"
            "2)景别是近景/特写还是全景？3)主体是否清晰完整？4)有无文字水印或明显变形伪影？"
            "5)是否有血腥画面（应无）。用编号简短回答。"
        ),
    },
    "C7-S03": {
        "frames": ["C7-S03_v3_0.5s.jpg", "C7-S03_v3_3s.jpg", "C7-S03_v3_6s.jpg", "C7-S03_v3_9s.jpg"],
        "question": (
            "看这张图回答5个问题：1)画面主体是什么？（应是一个三层金属陀螺仪）"
            "2)景别是特写/近景还是全景？3)主体是否清晰完整？4)有无文字水印或明显变形伪影？"
            "5)陀螺仪状态（旋转/摇晃/倒下/静止）。用编号简短回答。"
        ),
    },
}


def ask_minicpm(image_path: Path, question: str) -> str:
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    data = json.dumps({
        "model": MODEL, "prompt": question, "images": [b64],
        "stream": False, "options": {"temperature": 0.1, "num_predict": 300},
    }).encode()
    req = urllib.request.Request(OLLAMA, data=data, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(req, timeout=300)
    return re.sub(r"<think>.*?</think>", "", json.loads(resp.read())["response"], flags=re.S).strip()


def main() -> int:
    out: dict = {}
    for shot_id, spec in SHOTS.items():
        out[shot_id] = {"frames": {}}
        for frame in spec["frames"]:
            path = QA / frame
            if not path.is_file():
                out[shot_id]["frames"][frame] = "MISSING FRAME"
                continue
            out[shot_id]["frames"][frame] = ask_minicpm(path, spec["question"])
            print(f"[{shot_id} {frame}] {out[shot_id]['frames'][frame][:220]}")
            print("---")
    (PROJ / "artifacts" / "minicpm_gate01_v3.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved:", PROJ / "artifacts" / "minicpm_gate01_v3.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
