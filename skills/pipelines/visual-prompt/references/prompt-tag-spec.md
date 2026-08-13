# Canonical Visual Prompt Tag Specification v1.0

Tags define semantic ownership and allow deterministic audit/revision. They are not HTML for display and should remain plain text in prompt artifacts.

## Root
`<VISUAL_PROMPT media="image|video_clip" version="1.0"> ... </VISUAL_PROMPT>`

## Image Tag Order
1. `<INTENT>` why this frame exists; primary visual event.
2. `<SUBJECTS>` identity, count, appearance anchors, required visibility.
3. `<ACTION>` current observable action/state.
4. `<SCENE>` location, time, environment facts.
5. `<SPATIAL_LAYOUT>` FG/MG/BG, relative positions, scale, occlusion.
6. `<COMPOSITION>` shot size, crop, frame placement, visual hierarchy, negative space, eye path.
7. `<CAMERA>` camera position, height, angle, viewpoint.
8. `<LENS_FOCUS>` FOV/focal length intent, DoF, focus plane, optical traits.
9. `<LIGHTING>` motivated sources, direction, hardness, contrast, exposure/readability.
10. `<MATERIALS>` local colors and surface/light response.
11. `<COLOR>` dominant/secondary/accent, WB, saturation/luminance hierarchy.
12. `<ATMOSPHERE>` fog/haze/smoke/dust/wind/weather and spatial scope.
13. `<STYLE>` medium/genre/look only; must not override factual domains.
14. `<OVERLAYS>` text/HUD/watermark/graphics, or `none` when their absence is critical.
15. `<INVARIANTS>` short high-priority facts that must not drift.
16. `<AVOID>` targeted known failure modes.

## Video Temporal Block
Insert after `<CAMERA>`:
```
<TEMPORAL duration="8s">
  <START_FRAME>...</START_FRAME>
  <CAMERA_MOTION>...</CAMERA_MOTION>
  <SUBJECT_MOTION>...</SUBJECT_MOTION>
  <DYNAMIC_COMPOSITION>...</DYNAMIC_COMPOSITION>
  <FOCUS_CHOREOGRAPHY>...</FOCUS_CHOREOGRAPHY>
  <CONTINUITY>...</CONTINUITY>
  <END_FRAME>...</END_FRAME>
</TEMPORAL>
```

## Scope Rules
- A modifier belongs to the narrowest correct tag/entity.
- Do not put lighting adjectives inside `<MATERIALS>` unless describing light response.
- Do not put character movement inside `<CAMERA_MOTION>`.
- Do not put titles/HUD inside FG/MG/BG.
- Avoid repeating “dark/black/red/glowing” globally if only one region/object has that property.

## Example
```
<VISUAL_PROMPT media="image" version="1.0">
<INTENT>Establish the impossible scale of a ruined town beneath a skeletal giant; the environment is the primary read.</INTENT>
<SUBJECTS>One full-body skeletal giant in the distant background; one small human in the midground as scale reference.</SUBJECTS>
<ACTION>The giant advances slowly; the human braces beside a damaged shelter.</ACTION>
<SCENE>Ancient Chinese market town at overcast dawn, damaged timber buildings, gray tile roofs, wet stone and earth.</SCENE>
<SPATIAL_LAYOUT>Splintered timber in foreground; human and street chaos in midground; giant fully visible beyond rooftops in background.</SPATIAL_LAYOUT>
<COMPOSITION>Ultra-wide establishing frame, deep vertical scale, giant kept entirely inside frame, human intentionally small and off-center.</COMPOSITION>
<CAMERA>Low-to-waist-height distant viewpoint, nearly level horizon with a slight upward pitch to preserve the giant's full height.</CAMERA>
<LENS_FOCUS>Wide field of view with deep focus sufficient to read foreground debris, town scale, and giant silhouette.</LENS_FOCUS>
<LIGHTING>Soft overcast skylight; readable open shadows; black death-energy is confined to the upper cloud layer.</LIGHTING>
<MATERIALS>Weathered timber remains warm brown; roof tiles remain gray-blue; stone and soil retain natural gray and earth tones; bone remains pale ivory.</MATERIALS>
<COLOR>Muted natural environment with localized black cloud mass and restrained blood-red atmospheric accent.</COLOR>
<ATMOSPHERE>Low gray haze and localized red mist occupy part of the lower distance without obscuring scale references.</ATMOSPHERE>
<STYLE>Photorealistic live-action cinematic still, grounded texture and realistic light response.</STYLE>
<OVERLAYS>none</OVERLAYS>
<INVARIANTS>Full giant visible; buildings much smaller than giant; timber and ground must not turn black.</INVARIANTS>
<AVOID>No hero portrait crop, no all-black environment, no material color collapse, no extra giant.</AVOID>
</VISUAL_PROMPT>
```
