# Visual Design Revision Director — Gate A Resolution

## When to Use
After `visual_design_review`. Produce the authoritative `visual_blueprint_final` used by the prompt compiler.

## Prerequisites
- visual_prompt_brief
- visual_ir
- visual_blueprint_draft
- visual_design_review
- Schema: `schemas/artifacts/visual_blueprint_final.schema.json`

## Process
### 1. Build a fix queue
Order fixes by dependency:
1. source/identity/scene facts,
2. spatial geometry and scale,
3. composition,
4. camera,
5. lens/focus,
6. lighting,
7. material/color,
8. atmosphere,
9. temporal design,
10. minor style polish.
Fix upstream geometry before downstream wording-like details.

### 2. Apply fixes to fields
Modify actual structured fields. Do not append a paragraph that says “make composition better.”

### 3. Re-run local consistency checks
For every changed field, inspect dependent fields. Example: changing camera distance may require new focal length, subject occupancy, DoF and parallax expectations.

### 4. Preserve invariants
Compare final blueprint against `fixed_requirements`. Any required change to a fixed requirement must be explicitly marked unresolved; never silently override the user.

### 5. Decide readiness
- no blocking critical → `design_status: approved`, `production_ready: true`
- retry ceiling reached with blocker → `approved_with_warnings`, `production_ready: false`

### 6. Record revision history
Each entry: finding id → fields changed → before summary → after summary → rationale.

## Self-Evaluation
The final blueprint should be usable by a different prompt compiler without access to the original conversation. If not, it is incomplete.

## Common Pitfalls
- Making the prompt longer instead of repairing the blueprint.
- Fixing one camera field but leaving dependent focus/composition fields stale.
- Hiding unresolved user contradictions.
