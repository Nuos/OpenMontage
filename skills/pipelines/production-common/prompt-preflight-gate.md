# Production Common — Prompt Preflight Gate v2

## Binding rule
No image/video generation tool may be called before this gate passes. This includes samples, previews, look tests, keyframes and final media.

## Goal
Audit the structured prompt specification before generation. Do not only inspect grammar; verify that all subsystems can coexist physically, narratively and photographically.

## Required 16 checks
Each check must be explicit `PASS`; any `FAIL` blocks generation:

1. `narrative_intent` — shot purpose, information reveal and end state.
2. `world_state` — time, weather, geography and environment state.
3. `subject_identity` — identity, body, costume and current injury/state.
4. `live_action_reality` — real-human/live-action lock when required; illustration/concept-art modes forbidden.
5. `spatial_geometry` — sizes, positions, distances, directions, depth and scale references.
6. `materials_albedo` — every dominant material has material class, base color/albedo, surface response and condition.
7. `lighting_sources` — motivated source geometry and compatible shadow/reflection direction.
8. `exposure_shadow_floor` — exposure priority, highlight protection and bounded crushed blacks/deep shadows.
9. `color_hierarchy` — base/secondary/accent/neutral families; no accidental global monochrome wash.
10. `camera` — height, distance, angle, focal family, framing and focus.
11. `atmosphere` — source, density, depth band and optical role; no generic black veil.
12. `motion` — stable initial/end states, primary action, <=1 dominant camera move per generated beat unless justified.
13. `continuity` — incoming/outgoing identity, world, material, light and screen-direction locks.
14. `negative_constraints` — likely failure modes explicitly blocked.
15. `contradiction_free` — no approved artifact conflicts with a higher-priority lock.
16. `provider_validity` — provider-specific syntax only when a provider is actually selected/known.

## Mood leakage audit
Mood is a scoped control, never a global recoloring operator.
- `horror` may affect event, tension, timing and local contrast.
- `horror` may NOT automatically turn wood, soil, skin, vegetation, sky or air black.
- `catastrophic` may affect destruction state and atmosphere.
- `catastrophic` may NOT erase material identity or natural base color.

## Live-action hard gate
When `visual_medium=live_action`, require positive photographic cues: real human actors, real skin, real hair, real cloth, real architecture/materials, physically plausible light. Explicitly exclude illustration, concept art, digital painting, anime, comic, stylized character, painterly face, plastic CG skin and mannequin-like humans.

## Material hard gate
Each dominant visible object must have: `material_id`, material class, base color/albedo, roughness/reflectance behavior, condition and shadow-readability rule.

## Decision
All 16 PASS + zero hard conflict => PASS. Otherwise FAIL and return exact failed fields to the owning stage. Maximum 3 targeted repair cycles. Hard live-action/albedo/global-blackening failures may never be silently waived.
