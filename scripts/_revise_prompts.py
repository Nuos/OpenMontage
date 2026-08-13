"""Prompt revision pass for dont-look-back — user-mandated quality fixes.

Rules applied to every prompt_<shot>.txt:
1. SHOT SIZE: near/close framing priority; explicitly forbid wide establishing
   shots, city panoramas, crowd scenes. Main subject must fill >=60% of frame.
2. SINGLE TASK: one subject, one action, one event per clip. Remove multi-object
   checklists from acceptance criteria (e.g. 'at least 3 objects deleted').
3. DURATION: >=10 seconds (num_frames 241 @ 24fps) — Agnes minimum per user.
4. Keep all semantic protections (L0-L2, forbidden items) intact.

Usage: env -u PYTHONPATH .venv/bin/python scripts/_revise_prompts.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJ = ROOT / "projects" / "dont-look-back"
PROMPTS = PROJ / "prompts"
ART = PROJ / "artifacts"

# Per-shot overrides: (shot_id, single_task_focus, shot_size_directive)
OVERRIDES = {
    "P-S01": ("one alien construct hovering over a city", "medium shot of the construct's fissured underside against the sky, buildings visible but not dominant"),
    "P-S02": ("ONE building being erased by the white beam, seen close", "medium close-up of a single building facade as the beam passes through it; the building disappears leaving a smooth void"),
    "P-S03": ("a few people running past the camera, seen close", "medium close-up of fleeing people passing the camera; faces/backs near frame, no city-wide view"),
    "P-S04": ("Lu Chen's wounded arm, blood drops floating upward", "extreme close-up on Lu Chen's injured left arm; blood drops detach and rise against the sky"),
    "P-S05": ("Lu Chen falling into darkness", "close-up on Lu Chen's face/upper body as he falls; darkness swallows the frame"),
    "C5-S01": ("Lu Chen gasping awake", "close-up on Lu Chen's eyes opening in the subway tunnel"),
    "C5-S02": ("the red light flashing every 7 seconds", "close-up of the red light on the tunnel wall flashing; then the yellow-jacket woman passing the same door close"),
    "C5-S03": ("the shell casing flying back into the gun", "extreme close-up of the soldier's hand and the shell casing returning into the chamber"),
    "C5-S04": ("blood drops floating upward in front of Lu Chen", "close-up of the blood drops rising past Lu Chen's face; the burning car seen behind him, unfocused"),
    "C6-S01": ("the gyroscope spinning on the ground", "extreme close-up of the three-ring gyroscope spinning; fills most of frame"),
    "C6-S02": ("one person falling then reappearing", "medium close-up of one person collapsing and then the same person reappearing in the same spot"),
    "C6-S03": ("the sky crumpling like paper", "close-up on the sky/horizon crumpling and folding like paper overhead"),
    "C6-S04": ("the ground turning into book pages", "close-up of the ground beneath Lu Chen turning into gray book pages with printed letters"),
    "C7-S01": ("the young man waking at the desk", "close-up on the young man's face lifting from the desk in morning light"),
    "C7-S02": ("the Republic page and the cave illustration", "extreme close-up of the book page: the cave illustration with fire, wall, prisoners, shadows, and the climbing figure"),
    "C7-S03": ("the gyroscope toppling", "extreme close-up of the three-ring gyroscope spinning, wobbling, then toppling with a clink"),
    "C7-S04": ("the illustration figure turning to look out of the page", "extreme close-up of the small climbing figure in the illustration turning its head toward the camera"),
    "E-S01": ("the silhouette of a viewer in the cave", "medium shot of a human silhouette seated in a dark cave opening; mostly dark frame"),
}

# P0/P1 forbidden phrases to strip from acceptance sections (multi-object checklists)
STRIP_PATTERNS = [
    r"at least 3 distinct objects[\s\S]*?deleted",
    r"3 distinct objects[\s\S]*?fully deleted",
]


def revise(text: str, shot_id: str) -> str:
    lines = text.split("\n")
    # remove the shot_id first line
    if lines and lines[0].strip() == shot_id:
        lines = lines[1:]
    body = "\n".join(lines).strip()

    # --- strip multi-object acceptance checklists ---
    for pat in STRIP_PATTERNS:
        body = re.sub(pat, "", body, flags=re.I)

    ov = OVERRIDES.get(shot_id)
    if ov:
        focus, size_directive = ov
    else:
        focus, size_directive = None, None

    # --- inject SHOT SIZE / SINGLE TASK / DURATION block at the end ---
    lines_out = [shot_id]
    if body:
        lines_out.append(body)
    lines_out.append("")
    lines_out.append("[SHOT SIZE & FRAMING - MANDATORY] Near framing throughout this clip. " +
                     (size_directive or "Close-up or medium close-up on ONE subject; the subject fills at least 60% of the frame."))
    lines_out.append("Forbidden framing: wide establishing shots, city panoramas, aerial views, crowd scenes, empty streets as the main subject.")
    if focus:
        lines_out.append(f"[SINGLE TASK - MANDATORY] This clip shows exactly ONE event: {focus}. Nothing else happens in this clip.")
    else:
        lines_out.append("[SINGLE TASK - MANDATORY] This clip shows exactly ONE main subject performing ONE action. One event, one location, one continuity. Do not include secondary story events.")
    lines_out.append("[DURATION - MANDATORY] Clip must be at least 10 seconds: num_frames 241, frame_rate 24 (10.04s). One continuous unbroken take; no time jumps, no montage, no multi-scene compression.")
    return "\n".join(lines_out)


def main() -> int:
    files = sorted(PROMPTS.glob("prompt_*.txt"))
    hashes: dict[str, str] = {}
    for pf in files:
        shot_id = pf.stem.replace("prompt_", "")
        original = pf.read_text(encoding="utf-8")
        revised = revise(original, shot_id)
        pf.write_text(revised, encoding="utf-8")
        hashes[shot_id] = hashlib.sha256(revised.encode("utf-8")).hexdigest()
    (ART / "prompt_hashes_v2.json").write_text(json.dumps(hashes, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"revised {len(files)} prompts; hashes -> prompt_hashes_v2.json")

    # show a sample diff for P-S02
    sample = PROMPTS / "prompt_P-S02.txt"
    print("\n=== P-S02 revised (tail) ===")
    print("\n".join(sample.read_text(encoding="utf-8").split("\n")[-8:]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
