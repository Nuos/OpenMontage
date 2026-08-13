# Visual Prompt Pipeline — Architecture and Contracts

## 1. Problem
A common prompt workflow writes a long prompt first and only then checks composition, camera, light, materials, and motion. This makes the review stage a language-polishing step and encourages fixes such as adding more adjectives instead of repairing the visual design.

This pipeline reverses the dependency:

1. source truth is extracted;
2. scene geometry is decomposed;
3. a structured visual blueprint is **created**;
4. the blueprint is audited and revised;
5. only then is the prompt compiled;
6. the prompt is audited only for fidelity to the blueprint.

## 2. Artifact chain

| Stage | Artifact | Responsibility |
|---|---|---|
| intake | `visual_prompt_brief` | user/source truth, fixed/flexible/avoid split |
| scene_decomposition | `visual_ir` | observable subjects/actions/scene/spatial geometry |
| visual_design | `visual_blueprint_draft` | pre-prompt photography/cinematography creation |
| visual_design_review | `visual_design_review` | Gate A: visual design audit |
| visual_design_revision | `visual_blueprint_final` | authoritative approved design |
| prompt_compile | `prompt_draft` | tagged canonical + model-adapted prompt |
| prompt_fidelity_audit | `prompt_fidelity_review` | Gate B: translation/fidelity audit |
| prompt_revision | `prompt_revision` | corrected prompt, no shot redesign |
| preflight | `visual_prompt_preflight_report` | deterministic-style final readiness checks |
| finalize | `final_prompt_packet` | copy-ready prompt delivery |

## 3. Gate A: design before prompt
Mandatory domains:
- narrative / subject hierarchy
- composition
- spatial geometry
- camera
- lens / optics
- focus / depth
- lighting / exposure
- materials / texture
- color
- character / pose / action
- environment / atmosphere
- semantic constraints
- camera motion, subject motion, dynamic composition, temporal continuity for video

The review must point to blueprint fields. A critical finding requires a concrete proposed fix.

## 4. Gate B: prompt fidelity
Checks only:
- blueprint coverage,
- wording contradictions,
- tag integrity,
- modifier/negative scope,
- model adaptation equivalence,
- redundancy/keyword soup,
- temporal instruction fidelity.

If Gate B uncovers a design defect, it is marked `design_send_back`; the prompt audit is not allowed to redesign the shot silently.

## 5. Tag strategy
Tags create stable semantic boundaries so future agents can revise `<LIGHTING>` without accidentally changing `<MATERIALS>` or camera motion. They also make diff/audit easier.

The canonical tagged prompt is the source of truth. `model_prompt` is an adapter output derived from it. When the target model is unknown, preserve tags. When a model is known, syntax/order may be adapted conservatively while semantic content remains equivalent.

## 6. Dark-scene/material rule
Global mood words are a known failure amplifier. The pipeline requires spatial scope and local-color locks. Example:

Bad: `dark black gloomy town, deep black shadows everywhere`.

Controlled: `dense black death-energy is confined to the upper cloud layer; weathered timber remains warm brown, gray stone remains readable, and shadow detail stays open`.

This rule belongs in visual design before prompt compilation, not merely in a post-generation correction loop.

## 7. Video design
Video prompts add time as a first-class axis:
- camera transform ≠ optical zoom ≠ subject motion;
- start/middle/end composition is explicit;
- focus choreography is independent;
- continuity tracks screen direction, action axis, props, lighting and environment;
- action density must fit clip duration.

## 8. Revision ceiling
The manifest sets 3 revisions per stage. If blocking critical issues remain after the ceiling, the pipeline may complete with warnings but must output `production_ready: false` and `status: NOT_READY`. It never silently upgrades a failed design to ready.

## 9. OpenMontage integration
The package uses only fields accepted by OpenMontage's current pipeline manifest schema. It avoids expression-style sub-stage conditions because the current loader treats the `condition` value as a context key rather than evaluating arbitrary expressions.

New artifact names are registered through the installer so checkpoint validation uses the supplied schemas.
