# Preflight Director — Final Prompt Gate

## When to Use
Immediately before final packaging. This is a deterministic-style readiness check, not a creative pass.

## Prerequisites
- visual_prompt_brief
- visual_blueprint_final
- prompt_revision
- Schema: `schemas/artifacts/visual_prompt_preflight_report.schema.json`

## Preflight Checklist
### Source and identity
- required subject count unchanged,
- names/identity anchors/costume/props preserved,
- explicit prohibitions preserved.

### Spatial and composition
- no crop conflicts with required visibility,
- scale references survive,
- foreground/midground/background relations are not reversed,
- overlays not confused with world depth.

### Camera / lens / focus
- shot size, camera distance, height, angle, FOV/focal length, and DoF are compatible,
- dolly is not described as zoom unless both are intentionally present.

### Lighting / material / color
- light sources and shadow logic are coherent,
- material local colors remain distinguishable,
- dark atmosphere is localized,
- skin/critical accents are not unintentionally contaminated,
- no contradictory exposure instruction.

### Video only
- duration supports action density,
- camera path is readable,
- subject path is separate,
- start/middle/end composition is continuous,
- focus pulls fit the timeline,
- no unrequested cut/teleport/direction flip/light jump.

### Tag grammar
- legal tag set,
- correct order,
- correct nesting,
- exactly one root,
- required image/video tags present.

### Governance
- `generation_executed` remains false.

## Decision
Set `blocking_critical_count`. `production_ready=true` iff it is 0. Never force readiness to true merely because the retry limit has been reached.

## Self-Evaluation
Preflight findings must be binary enough to re-check. Avoid aesthetic opinions such as “could be more cinematic.”

## Common Pitfalls
- Using preflight to add style ideas instead of checking readiness.
- Treating a warning as a blocker without explaining impact.
- Marking READY after retry ceiling while critical conflicts still exist.
