# Prompt Revision Director — Gate B Resolution

## When to Use
After prompt fidelity audit. Repair the prompt without changing the approved visual blueprint.

## Prerequisites
- visual_blueprint_final
- prompt_draft
- prompt_fidelity_review
- Schema: `schemas/artifacts/prompt_revision.schema.json`

## Process
1. Copy the canonical tag structure intact.
2. Apply critical fixes first: missing fixed requirements, contradictions, incorrect scope, dropped spatial/temporal relation.
3. Apply suggestions only when they increase control without changing visual design.
4. Regenerate `model_prompt` from the revised canonical prompt, not by independently editing both versions.
5. Recompare canonical vs model-adapted semantics.
6. Record `change_log` with finding ID and changed tag.

## Hard Boundary
If the fidelity audit has `design_send_back: true`, do not invent a local wording fix for the design flaw. Carry the issue forward for the executive producer to send back to visual design. If the configured run is single-pass and cannot send back, keep `production_ready=false`.

## Self-Evaluation
- same shot before/after revision,
- fewer contradictions,
- all tags valid,
- no lost user invariant,
- no generation executed.

## Common Pitfalls
- Making every tag longer.
- Independently changing model prompt so it diverges from canonical.
- Solving blueprint errors with vague wording.
