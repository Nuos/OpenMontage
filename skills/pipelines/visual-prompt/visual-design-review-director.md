# Visual Design Review Director — Gate A

## When to Use
Immediately after `visual_blueprint_draft`. This is the primary photography/cinematography gate. It reviews the design **before prompt writing**.

## Prerequisites
- `visual_prompt_brief`
- `visual_ir`
- `visual_blueprint_draft`
- Schema: `schemas/artifacts/visual_design_review.schema.json`

## Review Method
For each dimension:
1. compare blueprint against source intent and visual IR,
2. identify concrete field-level contradictions or omissions,
3. assign `pass`, `revise`, or `fail`,
4. for each critical finding provide an exact `proposed_fix`,
5. collect an ordered `revision_plan`.

Do not write the prompt here.

## Mandatory Review Dimensions
### A. Narrative / subject hierarchy
Check that the planned frame makes the intended event readable first. Flag if a decorative object or atmospheric effect steals the visual hierarchy.

### B. Composition
Check shot size, crop, subject occupancy, visual weight, negative space, eye path, leading lines, horizon, depth layering. Rules are conditional, not automatic.

### C. Spatial geometry
Verify left/right/front/back/height/occlusion/scale relations. Flag impossible or underspecified arrangements that a generator could resolve arbitrarily.

### D. Camera
Check distance, height, yaw/pitch/roll, viewpoint motivation, and shot size together. A “close-up from hundreds of meters away” is a contradiction unless telephoto framing is explicitly intended.

### E. Lens / optics
Check FOV/focal length, distortion/compression, aperture, bokeh, flare/aberration only where motivated. Optical effects must not hide identity-critical features.

### F. Focus / depth
Verify focus plane and DoF are compatible with the information hierarchy and subject distances.

### G. Lighting / exposure
Check motivated source positions, shadow direction, hardness, fill, dynamic range, highlight protection, shadow readability, and continuity for video.

### H. Materials / texture
Check every important material retains a distinct base color and light response. Specifically search for global-darkness leakage: dark atmosphere must not turn wood, stone, soil, skin, cloth, or metal uniformly black.

### I. Color
Check dominant/secondary/accent hierarchy, local-color locks, skin preservation, luminance separation, saturation and black level.

### J. Character / pose / action
Check anatomy is not over-constrained, actions are renderable, hands/props have clear ownership, gaze and body direction support the event.

### K. Environment / atmosphere
Check geography, scale references, haze/fog/smoke scope, weather, wind and environmental motion. Atmospheric density must not erase required silhouettes or landmarks.

### L. Semantic constraints
Check positive and negative constraints do not fight each other. Ensure every strong adjective has a sensible scope.

### M–P. Video-only
- camera motion: one readable path or justified combination,
- subject motion: separate from camera transform,
- dynamic composition: start/middle/end remain intentional,
- temporal continuity/focus choreography: no teleportation, accidental cut, direction flip, light-source jump, or impossible focus timing.

## Severity
- `critical`: breaks intent, geometry, readability, continuity, or creates high failure risk. Must include `proposed_fix`.
- `suggestion`: meaningful quality improvement. Include `proposed_change`.
- `nitpick`: polish only.
- `investigation`: concern is real but fix is not yet defensible.

## Decision
- 0 critical → `PASS`
- 1+ critical → `REVISE`
- after the third unresolved revision cycle → `PASS_WITH_WARNINGS`, but downstream `production_ready` must remain false for unresolved blockers.

## Self-Evaluation
A good review is field-specific. “Lighting is too dark” is weak. “`lighting_exposure.shadow_readability` conflicts with `materials[wood].local_color_lock`; raise fill/open shadows and scope black atmosphere to upper sky” is actionable.

## Common Pitfalls
- Reviewing only aesthetics and missing geometry.
- Treating every heuristic as a law.
- Fixing wording instead of fixing the blueprint.
