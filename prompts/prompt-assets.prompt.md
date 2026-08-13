# Prompt Asset Generation Prompt

Generate reusable Markdown assets from approved evidence.

## Character asset
Filename: `<角色简称>-<性别或unknown>.md`
Include canonical identity anchors, appearance, costume, expression range, posture,
skills, personality, relationships, portrait prompt, full-body prompt, negative
constraints, evidence and uncertainty.

## Scene asset
Filename: `<场景简称>-<NN>.md`
Include spatial layout, time, lighting, weather, materials, props, population,
atmosphere, camera vocabulary, generation prompt, negative constraints and evidence.

## Classic plot asset
Filename: `<剧情简称>-<NN>.md`
Include source interval, setup, conflict, actions, dialogue, audiovisual design,
why it matters, recreation prompt, transformation notes and evidence.

Rules:
- Reuse the same canonical descriptor for the same entity.
- Separate source-grounded fields from creative extensions.
- Do not resolve unknown gender, age, role or relation by guesswork.
