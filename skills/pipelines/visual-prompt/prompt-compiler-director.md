# Prompt Compiler Director — Blueprint to Tagged Prompt

## When to Use
Only after `visual_blueprint_final` exists. Convert approved visual structure into a canonical tagged prompt and a model-adapted prompt. Do not redesign the shot.

## Prerequisites
- visual_prompt_brief
- visual_ir
- visual_blueprint_final
- `references/prompt-tag-spec.md`
- Schema: `schemas/artifacts/prompt_draft.schema.json`

## Compiler Rules
1. Source of truth priority: fixed user requirements → final blueprint → visual IR → flexible brief.
2. Never add a visual choice solely because it sounds cinematic.
3. Preserve entity IDs/counts/relationships in language.
4. Prefer observable descriptions over abstract praise words.
5. One instruction should live in one semantic tag; avoid duplicating it across tags unless it is a critical invariant.
6. Keep local scope explicit: “black mist in upper sky,” not “black scene.”

## Canonical Tag Order
For image:
`<VISUAL_PROMPT> <INTENT> <SUBJECTS> <ACTION> <SCENE> <SPATIAL_LAYOUT> <COMPOSITION> <CAMERA> <LENS_FOCUS> <LIGHTING> <MATERIALS> <COLOR> <ATMOSPHERE> <STYLE> <OVERLAYS> <INVARIANTS> <AVOID> </VISUAL_PROMPT>`

For video, insert after `<CAMERA>`:
`<TEMPORAL> <START_FRAME> <CAMERA_MOTION> <SUBJECT_MOTION> <DYNAMIC_COMPOSITION> <FOCUS_CHOREOGRAPHY> <CONTINUITY> <END_FRAME> </TEMPORAL>`

Empty-but-applicable tags should say `none` only when explicit absence matters. Do not emit video temporal tags for an image.

## Tag Writing Style
Each tag contains compact natural-language directives, not comma-only keyword piles.
Good:
`<LIGHTING>Soft overcast skylight from above-left; weak neutral fill preserves brown timber and gray stone shadow detail; no global black crush.</LIGHTING>`
Bad:
`<LIGHTING>cinematic, dramatic, moody, epic, high contrast, masterpiece</LIGHTING>`

## Model-Adapted Prompt
Create `model_prompt` from the tagged canonical prompt. If the target model is unspecified, retain tags and concise prose. If a specific model is named, adapt ordering/syntax conservatively but do not alter semantics. Record adaptations in `compiler_notes`.

## Negative / Avoid Design
Avoid clauses should target plausible failure modes:
- identity drift,
- wrong count,
- accidental extra limbs/props,
- global material blackening,
- unwanted camera cuts or zoom for video,
- text/watermark if prohibited.
Avoid long generic negative lists unrelated to the scene.

## Self-Evaluation
- Every required blueprint domain has representation.
- No new camera/light/material design introduced.
- Tags are valid and ordered.
- Prompt is readable as instructions.
- `generation_executed=false`.

## Common Pitfalls
- Treating tags as headings followed by keyword soup.
- Flattening spatial relations into an unordered noun list.
- Adding conflicting “85mm portrait” to a wide world-scale blueprint.
