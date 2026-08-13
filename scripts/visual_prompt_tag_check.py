#!/usr/bin/env python3
"""Deterministic structural validator for canonical visual-prompt tags.
Does not judge aesthetics and does not generate media.
"""
from __future__ import annotations
import argparse, re, sys
from pathlib import Path

IMAGE_ORDER = [
    "INTENT", "SUBJECTS", "ACTION", "SCENE", "SPATIAL_LAYOUT", "COMPOSITION",
    "CAMERA", "LENS_FOCUS", "LIGHTING", "MATERIALS", "COLOR", "ATMOSPHERE",
    "STYLE", "OVERLAYS", "INVARIANTS", "AVOID",
]
TEMPORAL_ORDER = [
    "START_FRAME", "CAMERA_MOTION", "SUBJECT_MOTION", "DYNAMIC_COMPOSITION",
    "FOCUS_CHOREOGRAPHY", "CONTINUITY", "END_FRAME",
]


def tag_positions(text: str, tags: list[str]) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    pos = []
    for tag in tags:
        opens = list(re.finditer(fr"<{tag}(?:\s[^>]*)?>", text))
        closes = list(re.finditer(fr"</{tag}>", text))
        if len(opens) != 1 or len(closes) != 1:
            errors.append(f"{tag}: expected one open/close pair, got {len(opens)}/{len(closes)}")
            continue
        if opens[0].start() > closes[0].start():
            errors.append(f"{tag}: closing tag occurs before opening tag")
        pos.append((tag, opens[0].start()))
    if [t for t, _ in sorted(pos, key=lambda x: x[1])] != [t for t in tags if any(p[0] == t for p in pos)]:
        errors.append("Required tag order is invalid")
    return errors, warnings


def validate(text: str) -> list[str]:
    errors = []
    root = re.search(r'<VISUAL_PROMPT\s+media="(image|video_clip)"\s+version="1\.0">', text)
    if not root:
        errors.append("Missing or invalid VISUAL_PROMPT root")
        return errors
    media = root.group(1)
    if text.count("</VISUAL_PROMPT>") != 1:
        errors.append("Expected exactly one </VISUAL_PROMPT>")
    base_errors, _ = tag_positions(text, IMAGE_ORDER)
    errors.extend(base_errors)

    temporal_open = list(re.finditer(r'<TEMPORAL(?:\s[^>]*)?>', text))
    temporal_close = list(re.finditer(r'</TEMPORAL>', text))
    if media == "image":
        if temporal_open or temporal_close:
            errors.append("Image prompt must not contain TEMPORAL block")
    else:
        if len(temporal_open) != 1 or len(temporal_close) != 1:
            errors.append("Video prompt requires exactly one TEMPORAL block")
        else:
            block = text[temporal_open[0].start():temporal_close[0].end()]
            temporal_errors, _ = tag_positions(block, TEMPORAL_ORDER)
            errors.extend(["TEMPORAL: " + e for e in temporal_errors])
            # TEMPORAL must live after CAMERA and before LENS_FOCUS.
            cam_end = text.find("</CAMERA>")
            lens_start = text.find("<LENS_FOCUS")
            if not (cam_end < temporal_open[0].start() < temporal_close[0].end() < lens_start):
                errors.append("TEMPORAL block must be between CAMERA and LENS_FOCUS")

    for tag in IMAGE_ORDER + (TEMPORAL_ORDER if media == "video_clip" else []):
        m = re.search(fr"<{tag}(?:\s[^>]*)?>(.*?)</{tag}>", text, re.S)
        if m and not m.group(1).strip():
            errors.append(f"{tag}: empty content")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt_file")
    args = ap.parse_args()
    text = Path(args.prompt_file).read_text(encoding="utf-8")
    errors = validate(text)
    if errors:
        print("FAIL")
        for e in errors: print("-", e)
        return 1
    print("PASS: canonical visual prompt tag structure is valid")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
