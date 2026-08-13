# Camera Test Director v2

## Binding prerequisites
Do not generate any test media unless `prompt_preflight_report.gate_status == PASS`.

## Purpose
Generate the smallest controlled test that can prove or falsify lens, scale, lighting, exposure, albedo, atmosphere, motion and live-action-reality assumptions before production generation.

## Procedure
1. Select one hypothesis and hold unrelated variables fixed.
2. Generate a low-cost still/clip with the approved technical shot contract; do not invent a new style at provider-call time.
3. Record every generated test file under `camera_test_report.media_outputs[]` with `test_id`, local `path`, `media_type`, optional `shot_id` and provider.
4. Run `visual_reality_qa` on every still or representative frame using the correct day/dawn_dusk/night profile.
5. Record measured metrics and obvious semantic notes, but do not replace the separate Visual Reality Reviewer.
6. Mark the camera-test gate PASS only when no test result is `fail` or `not_run`; `conditional` is allowed only when the condition is explicitly carried forward and is not a live-action/albedo/global-blackening hard failure.

## Mandatory test families for generated live-action imagery
- lens/perspective and scale proof;
- lighting source logic;
- exposure and black-floor behavior;
- dominant material/albedo readability;
- real-human skin/anatomy/hair/costume behavior when people are visible;
- atmosphere separation;
- motion/continuity for video or keyframe transitions.

## Hard failures
- global black wash or crushed shadow detail;
- wood/soil/stone/tile/vegetation/skin losing material identity;
- concept-art, illustration, anime, painterly or mannequin-like human rendering;
- VFX replacing rather than interacting with the physical scene;
- camera test media path missing from the report.

Repair only the failed owner module. Maximum three repair cycles; live-action/albedo hard failures cannot be waived.
