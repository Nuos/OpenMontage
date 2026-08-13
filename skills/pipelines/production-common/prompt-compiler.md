# Production Prompt Compiler v2

## Binding gate
Compilation for production is forbidden unless:
- `prompt_preflight_report.gate_status == PASS`, and
- when a Camera Test is part of the pipeline, `visual_reality_report.gate_status == PASS`.

The compiler does not invent visual decisions. It serializes approved contracts into provider-ready prompts.

## Compilation order
1. output mode / aspect ratio / live-action photographic medium;
2. narrative shot function and explicit start/end state;
3. world/location state;
4. real-human identity/body/costume state;
5. spatial geometry, depth layers and measurable scale evidence;
6. **material class + natural base color/albedo + surface state before any lighting language**;
7. camera position, height, angle, focal length/lens behavior, focus/DoF;
8. motivated light sources and material/skin response;
9. exposure, white balance and color hierarchy;
10. atmosphere and depth behavior;
11. subject/environment/VFX motion and physical causality;
12. continuity locks and K1/K2/K3 state deltas when applicable;
13. provider-supported parameters only;
14. negative constraints.

## Mandatory anti-blackening clause
Every live-action prompt must preserve natural object base colors and material identities. Shadow changes apparent value but must not silently redefine albedo. Horror, disaster and oppression come from event, scale, staging, destruction, sound, motion and local contrast — **not** from globally recoloring wood, soil, stone, vegetation, skin, buildings, mountains, air or sky black.

## Mandatory live-action negatives
Include the applicable exclusions: illustration, concept art, digital painting, anime, comic, stylized human, painterly face, plastic CGI skin, mannequin anatomy, matte-painting person, monochrome black wash, crushed blacks, uniformly black architecture, black soil, black air, unreadable shadow materials.

## Output contract
`storyboard_prompt_package` must carry both `preflight_gate_status: PASS` and `visual_reality_gate_status: PASS` when a camera-test path is used.
