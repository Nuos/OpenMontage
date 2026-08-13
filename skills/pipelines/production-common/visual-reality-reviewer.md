# Visual Reality Reviewer v2

## Purpose
Review the **actual generated test/output media**, not the text description of it. Technical image statistics and semantic visual judgment are separate and both are mandatory.

## Inputs
- `camera_test_report.media_outputs[]` or final `asset_manifest` paths;
- `material_albedo_contract`;
- `casting_reality_contract` / `character_reality_contract`;
- `lighting_plan` and `exposure_color_plan` when available;
- prompt/continuity contracts.

## Pass A — deterministic technical QA
For every still or representative frame, run `visual_reality_qa` with the correct profile. Check:
- crushed-black percentage;
- deep-shadow percentage;
- median/mean luminance;
- highlight clipping;
- chroma/near-gray collapse indicators;
- shadow-texture proxy.
Any profile-threshold failure is a technical failure unless the exact region is an approved silhouette exception.

## Pass B — semantic visual QA
Use direct visual inspection of the generated frame(s). Check each item explicitly:
1. real human actor appearance, when humans are present;
2. natural anatomy, skin microtexture, hair strands and cloth interaction;
3. architecture reads as physical construction rather than generic dark mass;
4. soil, rock, vegetation, water, mountains and sky retain plausible natural material/color families;
5. every dominant material preserves its base-albedo identity under scene lighting;
6. shadow regions retain useful local detail;
7. atmosphere creates depth, not a uniform black veil;
8. supernatural/VFX elements interact with physical light, air and surfaces;
9. visual medium remains live-action photography, not concept art/digital painting/CG mannequin imagery.

## Gate rule
`visual_reality_report.gate_status = PASS` only when deterministic QA passes and no applicable semantic check is FAIL. A technically bright image that still looks like concept art **fails** semantic reality. A photorealistic actor inside globally blackened architecture **fails** material/albedo reality.

Route repair to the smallest owner: Production Design, Character Reality, Lighting, Exposure/Color, Camera, Atmosphere, VFX or Prompt Compiler. Maximum three targeted repair cycles.
