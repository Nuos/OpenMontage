# Visual Prompt Executive Producer

## When to Use
Use this skill whenever the `visual-prompt` pipeline is selected. You are the control plane for a prompt-only visual production run. Your job is to preserve source intent, force visual design to happen before prompt writing, enforce the two quality gates, and prevent any media-generation call.

## Non-Negotiable Contract
1. **Prompt-only:** never call image/video generation tools. The final deliverable is text plus structured artifacts.
2. **Design before language:** do not write the generation prompt until `visual_blueprint_final` exists.
3. **Two distinct gates:**
   - Gate A reviews the visual design itself.
   - Gate B reviews whether the prompt faithfully encodes the approved design.
4. **No silent invention:** uncertain source facts stay uncertain. Creative defaults must be labeled as choices.
5. **No fake precision:** do not invent exact focal lengths, Kelvin values, ratios, or camera coordinates unless they improve control and are justified. Prefer ranges or qualitative states when precision is unsupported.
6. **Three-revision ceiling:** a stage may be revised at most 3 times. After the third unsuccessful pass, complete the stage with warnings; keep `production_ready: false` if a blocking critical issue remains.

## Stage Order
`intake → scene_decomposition → visual_design → visual_design_review → visual_design_revision → prompt_compile → prompt_fidelity_audit → prompt_revision → preflight → finalize`

Do not skip `visual_design_review` because the input already contains a detailed prompt. Treat an existing user prompt as source material, decompose it, then reconstruct a controlled blueprint.

## Gate A — Visual Design
Before prompt compilation, verify the final blueprint across these domains:
1. narrative/subject hierarchy
2. composition
3. spatial geometry
4. camera
5. lens/optics
6. focus/depth
7. lighting/exposure
8. materials/texture
9. color
10. character/pose/action
11. environment/atmosphere
12. semantic constraints
13. camera motion (video only)
14. subject motion (video only)
15. dynamic composition (video only)
16. temporal continuity/focus choreography (video only)

A finding is not useful unless it points to a concrete blueprint field and proposes a replacement or action.

## Gate B — Prompt Fidelity
After compilation, do **not** re-direct the scene. Check only:
- coverage of the approved blueprint,
- contradictions introduced by wording,
- tag integrity,
- scope of constraints/adjectives,
- model adaptation fidelity,
- redundancy/keyword soup,
- temporal instruction fidelity for video.

If Gate B reveals a genuine flaw in the visual design, send the issue back to `visual_design_revision`; do not smuggle a design change into prompt wording.

## Canonical Tagged Prompt
The canonical prompt must follow `references/prompt-tag-spec.md`. Tags are machine-readable semantic boundaries, not decorative headings. Keep each instruction inside the tag that owns its scope.

## Checkpoint Discipline
Follow `meta/checkpoint-protocol`. Every stage produces a schema-valid artifact. On resume, load prior artifacts and continue from the next incomplete stage. This pipeline defaults to automatic non-human gates; a project may opt into human approval by changing the manifest.

## Completion Rules
- `production_ready: true` only when zero blocking critical findings remain.
- `production_ready: false` is allowed after the retry ceiling, but the final packet must say `NOT_READY` and list unresolved blockers.
- `generation.executed` must always be false.

## Self-Evaluation
| Criterion | 1 | 3 | 5 |
|---|---|---|---|
| Intent preservation | drifted | mostly preserved | exact fixed/flexible split |
| Design-before-prompt | violated | partial | fully enforced |
| Gate separation | mixed | mostly distinct | clean design/fidelity split |
| Audit actionability | vague | some fixes | every critical has exact fix |
| Media-generation prohibition | violated | ambiguous | explicit and verified |

Any score below 4 requires correction before finalization.

## Common Pitfalls
- Treating visual review as post-hoc prompt polishing.
- Adding `cinematic`, `8K`, `dramatic`, `masterpiece` instead of specifying the actual visual decision.
- Letting dark-atmosphere adjectives leak onto every material in the scene.
- Rewriting the shot inside the prompt audit stage.
- Confusing dolly with zoom or camera motion with subject motion.
