# Visual Design Director — Pre-Prompt Creation Stage

## When to Use
After scene decomposition. Create the actual photographic/cinematographic solution **before any generation prompt is written**.

## Prerequisites
- `visual_prompt_brief`
- `visual_ir`
- Schema: `schemas/artifacts/visual_blueprint_draft.schema.json`
- References: `references/visual-design-grammar.md`, `references/video-temporal-grammar.md`

## Operating Principle
Every domain below is a creation task, not a checklist after writing. Design from narrative function → spatial needs → camera → light/material/color. Do not start from fashionable lens names or generic “cinematic” adjectives.

## Process
### 1. Narrative and subject hierarchy
Lock:
- primary visual subject/event,
- secondary support,
- what may be partially hidden,
- what must remain clearly readable.
Translate emotional intent into a visual strategy only after this hierarchy is explicit.

### 2. Composition
Create:
- shot size,
- framing/crop,
- subject frame position and approximate occupancy,
- balance/asymmetry,
- eye path,
- negative space,
- leading or framing lines if useful,
- horizon/vanishing point,
- depth strategy and FG/MG/BG roles.
Do not force thirds/golden-ratio rules when centered symmetry or deliberate imbalance better serves the shot.

### 3. Camera geometry
Specify camera position before focal length:
- distance class,
- height relative to subject/world,
- yaw/pitch/roll intent,
- eye/low/high/overhead/etc. semantic label,
- viewpoint motivation.
Perspective is principally determined by camera position. If you change focal length while preserving framing by moving the camera, perspective changes because the camera moved.

### 4. Lens and focus
Choose focal length/FOV as a framing and optical tool, not a personality label. Define:
- equivalent focal length or FOV range,
- distortion/compression intent,
- aperture only if it materially controls DoF/exposure/look,
- focus target/plane,
- foreground and background sharpness.
Never specify both “deep focus across the whole landscape” and “extremely shallow depth of field” without a deliberate split-diopter or composite rationale.

### 5. Lighting and exposure
Create a world-space lighting model:
- motivated key source and direction,
- fill source/level,
- rim/back source if needed,
- practical lights,
- ambient/skylight,
- hardness/source size,
- color temperature relationship,
- contrast and shadow readability,
- highlight roll-off/dynamic range.
Mood adjectives must be localized: “black dead air in upper sky” is not permission to make timber, stone, skin, and ground black.

### 6. Materials and texture
For each important material define observable properties:
- base/local color,
- roughness/gloss/specularity,
- translucency/subsurface where relevant,
- surface wear/grain/fibers,
- how it responds to key and ambient light.
Preserve material separation under atmospheric haze or colored light.

### 7. Color
Define:
- dominant / secondary / accent roles,
- local-color locks for critical objects,
- white-balance relationship,
- saturation strategy,
- luminance hierarchy,
- skin-tone protection if people exist,
- black level and contrast floor.

### 8. Subject staging / pose / action
Create renderable body state:
- body orientation,
- gaze,
- weight distribution,
- hands/props,
- interaction target,
- motion phase for video.
Avoid generic “hero pose” unless user explicitly wants it.

### 9. Environment and atmosphere
Specify weather, haze, dust, fog, smoke, particles, wind, water state and environmental motion. Define **where** each effect exists and how dense it is. Atmosphere must not erase required scale references.

### 10. Constraint scope
Write positive invariants first, then avoid rules. Scope every constraint to an entity/region whenever possible.
Bad: `dark, black, gloomy, deep black shadows everywhere`.
Better: `upper cloud layer carries dense black death-energy; ground and timber retain readable natural local colors with open shadow detail`.

### 11. Temporal design for video only
If target is `video_clip`, set `temporal.enabled: true` and design:
- duration,
- start/middle/end composition,
- camera transform path,
- subject motion separately,
- dynamic re-composition,
- focus choreography,
- screen direction/action axis,
- lighting/material continuity.
If image, set `temporal.enabled: false` and do not fabricate movement.

## Required Twelve Design Domains
1 narrative
2 composition
3 spatial_geometry
4 camera
5 lens_optics
6 focus_depth
7 lighting_exposure
8 materials_texture
9 color
10 subject_staging
11 environment_atmosphere
12 constraints
Plus temporal design for video.

## Self-Evaluation
Score each 1–5. Any domain below 4 must be revised before submit.
- narrative support
- spatial readability
- camera/lens coherence
- light/material coherence
- color readability
- constraint scoping
- temporal coherence when video

## Common Pitfalls
- Choosing 24/35/85mm as style badges.
- Treating low angle = power as a law rather than an artistic convention.
- Describing “cinematic lighting” without source geometry.
- Letting atmosphere destroy material identity.
- Packing several incompatible camera moves into an 8-second clip.
