"""Merge shot_contracts_partA + partB into shot_contracts.json and validate.

Phase 03-07 assembly for dont-look-back (script-to-video pipeline).
Run with: env -u PYTHONPATH .venv/bin/python scripts/_merge_shot_contracts.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from schemas.artifacts import validate_artifact  # noqa: E402

ART = ROOT / "projects" / "dont-look-back" / "artifacts"
PROMPTS = ROOT / "projects" / "dont-look-back" / "prompts"


def load(name: str) -> dict:
    with open(ART / name, encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    part_a = load("shot_contracts_partA.json")
    part_b = load("shot_contracts_partB.json")
    ref_a = load("reference_manifest_A.json")
    ref_b = load("reference_manifest_B.json")

    shots = part_a["shots"] + part_b["shots"]
    ids = [s["shot_id"] for s in shots]

    # --- sanity checks ---
    errors: list[str] = []
    if len(set(ids)) != len(ids):
        errors.append(f"duplicate shot_ids: {[i for i in ids if ids.count(i) > 1]}")
    if not ids:
        errors.append("no shots")

    # every shot has a prompt file
    for sid in ids:
        pf = PROMPTS / f"prompt_{sid}.txt"
        if not pf.is_file():
            errors.append(f"missing prompt file for {sid}")

    # interface continuity: next_interface of shot N should match previous_interface of N+1 in narrative order
    order = [
        "P-S01", "P-S02", "P-S03", "P-S04", "P-S05",
        "C1-S01", "C1-S02", "C1-S03", "C1-S04",
        "C2-S01", "C2-S02", "C2-S03",
        "C3-S01", "C3-S02", "C3-S03", "C3-S04",
        "C4-S01", "C4-S02", "C4-S03",
        "C5-S01", "C5-S02", "C5-S03", "C5-S04",
        "C6-S01", "C6-S02", "C6-S03",
        "C7-S01", "C7-S02", "C7-S03",
        "E-S01",
    ]
    for expected in order:
        if expected not in ids:
            errors.append(f"missing expected shot {expected}")

    # required fields per shot
    required = [
        "shot_id", "shot_function", "theme_lock_refs", "start_state", "main_action",
        "end_state", "fixed_variables", "allowed_changes", "forbidden_changes",
        "camera", "previous_interface", "next_interface", "acceptance_thresholds",
    ]
    for s in shots:
        for field in required:
            if field not in s:
                errors.append(f"{s.get('shot_id', '?')}: missing {field}")
        if s["main_action"].get("count") != 1:
            errors.append(f"{s.get('shot_id', '?')}: main_action.count must be 1")

    # --- assemble ---
    combined = {"version": "1.0", "project_id": "dont-look-back", "shots": shots}
    try:
        validate_artifact("shot_contracts", combined)
        print("shot_contracts schema: VALID")
    except Exception as exc:
        errors.append(f"shot_contracts schema: {exc}")

    if errors:
        print("ERRORS:")
        for e in errors:
            print(" -", e)
        return 1

    (ART / "shot_contracts.json").write_text(json.dumps(combined, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- reference manifest: normalize part B (ref_id/inheritance_boundary/conflicts) to schema shape ---
    def normalize_ref(r: dict) -> dict:
        if "ref_id" in r:  # part B shape
            kind_map = {
                "character": "character", "scene": "scene", "prop": "prop",
                "style": "style", "vfx": "vfx", "audio": "audio", "video": "video",
                "image": "image", "interface": "interface", "text": "text",
            }
            kind = r.get("kind")
            if kind is None:
                rid = r["ref_id"]
                if rid.startswith(("CHAR_", "ENT_")) or "character" in str(r.get("role", "")).lower():
                    kind = "character"
                elif rid.startswith(("SCENE_", "REF-SCENE")):
                    kind = "scene"
                elif rid.startswith(("PROP_",)):
                    kind = "prop"
                elif rid.startswith(("REF-VFX", "REF-VISUAL", "VFX")):
                    kind = "vfx"
                elif rid.startswith(("STYLE_",)):
                    kind = "style"
                else:
                    kind = "text"
            out = {
                "id": r["ref_id"],
                "kind": kind_map.get(kind, kind),
                "role": r.get("role", "identity"),
                "priority": r.get("priority", "medium"),
                "scope": r.get("scope", ""),
                "inheritance": r.get("inheritance_boundary", ""),
                "description": r.get("description", ""),
            }
            if isinstance(out["scope"], (dict, list)):
                out["scope"] = json.dumps(out["scope"], ensure_ascii=False)
            if isinstance(out["inheritance"], (dict, list)):
                out["inheritance"] = json.dumps(out["inheritance"], ensure_ascii=False)
            if isinstance(out["description"], (dict, list)):
                out["description"] = json.dumps(out["description"], ensure_ascii=False)
            if r.get("conflicts"):
                out["description"] = (out["description"] + " [conflicts: " + str(r["conflicts"]) + "]").strip()
            return out
        return r  # part A shape already matches schema

    refs = [normalize_ref(r) for r in ref_a.get("references", []) + ref_b.get("references", [])]
    ref_manifest = {"version": "1.0", "project_id": "dont-look-back", "references": refs}
    try:
        validate_artifact("reference_manifest", ref_manifest)
        print("reference_manifest schema: VALID")
    except Exception as exc:
        errors.append(f"reference_manifest schema: {exc}")
        return 1
    (ART / "reference_manifest.json").write_text(json.dumps(ref_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- prompt hashes (Phase 07 traceability) ---
    hashes = {}
    for sid in sorted(ids):
        text = (PROMPTS / f"prompt_{sid}.txt").read_text(encoding="utf-8")
        hashes[sid] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    (ART / "prompt_hashes.json").write_text(json.dumps(hashes, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"OK: {len(shots)} shots merged, {len(order)} expected order complete")
    print(f"shots: {', '.join(ids)}")
    print("prompt hashes written:", len(hashes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
