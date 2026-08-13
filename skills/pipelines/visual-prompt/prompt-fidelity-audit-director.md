# Prompt Fidelity Audit Director — Gate B

## When to Use
After prompt compilation. This gate checks translation fidelity; it is not a second visual-design stage.

## Prerequisites
- visual_prompt_brief
- visual_blueprint_final
- prompt_draft
- Schema: `schemas/artifacts/prompt_fidelity_review.schema.json`

## Review Dimensions
### 1. Coverage
Create a coverage map from blueprint fields to prompt tags. Critical fixed requirements and visual hierarchy must have explicit coverage.

### 2. Contradiction
Search for mutually exclusive instructions introduced by wording, e.g.:
- `static camera` + `fast dolly in`,
- `deep focus entire scene` + `extreme shallow focus only eyes`,
- `warm brown timber preserved` + `all structures pitch black`,
- `full-body giant visible` + `tight close-up crop`.

### 3. Tag integrity
Check required tags, legal order, one opening/closing pair, correct temporal nesting, and no content placed under the wrong semantic owner.

### 4. Constraint scope
Check modifiers and negatives have bounded scope. Broad `dark/black/foggy` language is a critical risk when it can erase material/color requirements.

### 5. Model adaptation
Compare canonical tagged prompt with `model_prompt`. The adapted version must not drop counts, spatial relations, camera path, duration, or invariants.

### 6. Redundancy and keyword soup
Repeated adjectives can overweight unintended concepts. Remove duplicates that add no control signal.

### 7. Temporal fidelity for video
Verify start/middle/end, camera motion, subject motion, focus choreography, screen direction and continuity remain represented in the same order.

## Boundary Rule
If a problem originates in `visual_blueprint_final`, classify it `design_send_back` instead of rewriting the scene here.

## Decision
- no critical → PASS
- critical prompt-translation issue → REVISE
- critical design issue → REVISE + design_send_back true

## Self-Evaluation
Every critical finding must include prompt excerpt/tag, blueprint source field, and exact proposed replacement/action.

## Common Pitfalls
- Adding new creative ideas while auditing.
- Judging only grammar/readability.
- Comparing `model_prompt` to the user input but not to the final blueprint.
