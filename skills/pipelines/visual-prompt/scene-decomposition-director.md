# Scene Decomposition Director — Visual Prompt Pipeline

## When to Use
After intake. Convert narrative text into observable spatial and action primitives. This stage answers “what exists, where is it, what is happening?” — not “how should we photograph it?”

## Prerequisites
- `visual_prompt_brief`
- Schema: `schemas/artifacts/visual_ir.schema.json`

## Process
### 1. Define the narrative beat
Write:
- `shot_intent`: why this image/clip exists,
- `primary_visual_event`: the single event the viewer must read first,
- `emotional_beat`: what the viewer should feel, without prescribing a lighting solution.

### 2. Decompose subjects
For each subject assign stable ID and record:
- category/person/creature/object,
- identity anchors,
- appearance facts explicitly given,
- story importance,
- required visibility,
- current action/state.
Avoid style adjectives that are not observable.

### 3. Build scene geometry
Explicitly separate:
- foreground,
- midground,
- background,
- overlays,
- off-screen implied space.
Overlays are not foreground objects.

For each major element, record relative relationships such as:
- left/right/center,
- front/behind,
- above/below,
- near/far,
- facing direction,
- occlusion,
- scale reference.

### 4. Extract action topology
For every action identify actor → verb → target/object → direction → result. For video, retain temporal order, but do not yet choose camera motion.

### 5. Preserve scale
Use explicit relative statements: “giant occupies most vertical world scale; houses are small scale references.” Do not use a close portrait description that destroys an explicitly requested world-scale relationship.

### 6. Separate fact, inference, choice
Each uncertain item goes to `uncertainties`. Do not silently promote it to fact.

## Quality Gate
A stranger reading only `visual_ir` should be able to sketch the scene geometry without knowing the final lens or lighting.

## Self-Evaluation
| Dimension | 1 | 3 | 5 |
|---|---|---|---|
| Spatial clarity | vague | mostly placed | all major relations explicit |
| Action clarity | abstract | action present | actor-target-direction-result clear |
| Depth layers | missing | partial | FG/MG/BG/overlay separated |
| Scale | ambiguous | some cues | explicit references and hierarchy |

## Common Pitfalls
- Writing “epic cinematic composition” here; composition belongs to the next stage.
- Mixing title cards/HUD with foreground depth.
- Using “black” as an atmosphere label that later contaminates material colors.
