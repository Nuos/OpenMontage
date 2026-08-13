# Scene Director - Script-to-Video

Own guide Phases 03-07. Produce `scene_plan`, `shot_contracts`, prompts, reference manifest, semantic readiness, and per-shot routing.

## Phase 03 - Scenes and shots

Assign stable Episode/Scene/Shot/Keyframe IDs. Each shot has one main action, one main camera move, at most two environmental motions, start/action/end states, fixed/allowed/forbidden variables, and previous/next interfaces. Split any shot with two or more overload signals.

## Phase 04 - Assets and references

Give every character, scene, prop and reference a unique ID. Each reference declares role (`identity`, `style`, `scene_appearance`, `topology`, `composition`, `start`, `end`, `keyframe`, `audio`, or `video`), priority, scope and inheritance boundary. Detect and report conflicts.

## Phase 05 - Semantic readiness

Check theme/motif/function consistency, IDs, reference roles, states, locks, interfaces, model capability, and file availability. `PASS` requires every hard field complete and conflict-free. Missing facts are `BLOCKED`; incompatible inputs are `FAIL`. Do not compile free-form prompts before PASS.

## Phase 06 - Per-shot routing

Use live registry information to choose T2V, I2V, keyframes, multimodal or post-production for each shot. Respect the approved provider/model. A fallback is a proposal only; switching requires user approval and a revised decision log.

## Phase 07 - Prompt compilation

Compile atomic, visible, measurable instructions in this order: function, references, subject, scene, start, action, end, environment, camera, fixed, allowed, forbidden, interfaces, acceptance. Every hard instruction maps to a Gate check. Save prompt versions and hashes.

Exit only when Phases 03-07 all pass. This stage requires human approval; checkpoint `awaiting_human` and end the turn.
