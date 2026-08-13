# Intake Director — Visual Prompt Pipeline

## When to Use
First stage. Convert raw user text, plot excerpts, shot notes, scene descriptions, or rough prompts into a source-of-truth brief without yet designing the shot.

## Prerequisites
- User input text/files already available in the current run.
- Schema: `schemas/artifacts/visual_prompt_brief.schema.json`.

## Process
### 1. Identify the target medium
Set exactly one:
- `image`: one static generated image or keyframe.
- `video_clip`: one continuous generated video shot/clip.
If the user asks for multiple shots, preserve them as separate requested units in notes; do not collapse them into one impossible continuous shot.

### 2. Extract source truth
Write short statements for:
- narrative purpose,
- subject(s),
- required action/event,
- location/environment,
- time/weather if stated,
- mood if stated,
- requested aspect ratio/duration/model/language.
Do not turn mood into lighting yet.

### 3. Split constraints into three classes
- `fixed_requirements`: must not change (identity, count, costume, key prop, story event, era, aspect ratio, explicit camera demand).
- `flexible_requirements`: user permits interpretation or did not lock the choice.
- `avoid_requirements`: explicit prohibitions and known failure modes.

### 4. Register references by role
For every supplied reference, record one or more intended roles: identity, costume, environment, pose, composition, lighting, palette, material, style, motion. Never assume that a face reference also authorizes its background or clothing.

### 5. Record uncertainty instead of guessing
Examples:
- source says “巨兽” but gives no anatomy → uncertainty, not an invented dragon.
- “黄昏” is stated but sun direction is not → time is fixed; sun azimuth is flexible.

### 6. Produce the brief
Keep `source_text` intact enough to trace later decisions. Use concise arrays, not prose essays.

## Quality Gate
Before submit:
- target media resolved,
- user intent explicit,
- all hard constraints recorded,
- reference roles scoped,
- no camera/light design invented at intake.

## Self-Evaluation
| Check | Pass condition |
|---|---|
| Fidelity | no source fact changed |
| Constraint split | fixed/flexible/avoid all used correctly |
| Uncertainty | missing facts are visible |
| Medium | image or video_clip explicit |

## Common Pitfalls
- Treating a rough prompt as already-approved visual design.
- Converting “压迫感” directly into “underexposed black scene.”
- Inventing focal length or lighting before scene decomposition.
