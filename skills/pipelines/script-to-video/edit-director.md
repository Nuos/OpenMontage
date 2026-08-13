# Edit Director - Script-to-Video

Own guide Phases 11-14. Gate review and repair are separate operations and separate artifacts.

## Phase 11 - Gate 02

Check technical validity, normal-speed playback, scheduled frame samples, identity through time, action trajectory, camera trajectory, scene anchors, flicker/deformation, and start/end states. For about six seconds, sample start/end and at least every 0.5 seconds; densify around action, occlusion, camera turns and anomalies. At 24 fps, the final state normally holds at least 12 frames. A fixed camera's background anchors move no more than 3% of frame width unless the contract overrides it.

## Phase 12 - Gate 03

Declare each transition as continuous action, reaction/viewpoint, establishing-to-detail, or explicit time/place jump. If absent, use strict continuous-action rules. Compare identities, costume, pose, gaze, props, topology, light, axis, screen direction, action phase, emotion, dialogue and sound. Unannounced changes fail.

## Phase 13 - Minimal repair

For every failure record evidence, expected/observed, severity, root-cause layer and confidence. Apply the smallest valid `ADD`, `DELETE`, `REPLACE`, `QUANTIFY`, `REORDER`, `LOCK`, `RELAX`, or `SPLIT` patch. Prefer local prompt, timing/amplitude, parameters, one keyframe, one shot, split, then scene return. Never alter L0-L2 or add an unrequested event.

## Phase 14 - Regression

Regenerate only affected material after approval if a provider/model choice changes. Re-run original-defect, new-defect, semantic and continuity checks. Exit requires original defect resolved, new P0=0, new P1=0, no semantic regression, and continuity PASS.

Only Gate-passed versions enter `edit_decisions`.
