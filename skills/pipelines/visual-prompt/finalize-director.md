# Finalize Director — Prompt Delivery

## When to Use
Last stage. Package the approved prompt and audit trace for downstream manual or external generation.

## Prerequisites
- visual_prompt_brief
- visual_blueprint_final
- prompt_revision
- visual_prompt_preflight_report
- Schema: `schemas/artifacts/final_prompt_packet.schema.json`

## Output Contract
Produce:
1. `status`: READY or NOT_READY.
2. `target_media` and target model if supplied.
3. `canonical_tagged_prompt`: authoritative structured prompt.
4. `model_prompt`: copy-ready adapted prompt.
5. `avoid`: focused negative/avoid guidance.
6. `design_summary`: short summary of composition/camera/light/material/temporal decisions.
7. `audit_summary`: revision counts, fixed criticals, unresolved blockers.
8. `generation.executed: false` and `generation.media_artifacts: []`.

Do not call a generator “just to test.” This pipeline ends at prompt delivery.

## Presentation Rule
If `production_ready=false`, retain the best current prompt but label it NOT_READY and list blockers above it. Never disguise a warned result as approved.

## Self-Evaluation
- prompts are copy-ready,
- audit status transparent,
- no media artifact,
- canonical and model prompt semantically aligned.

## Common Pitfalls
- Dropping the canonical tagged version and delivering only flattened prose.
- Hiding NOT_READY blockers below the prompt.
- Calling a generator to “verify” the prompt, which violates pipeline scope.
