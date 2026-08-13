# Idea Director - Script-to-Video

Own guide Phases 00 and 01. Produce `brief` plus `generation_workflow`.

## Phase 00 - Current provider contract

Run `registry.provider_menu_summary()` before creative work. For the intended video providers, inspect live registry contracts and current official model/API/error/pricing pages. For Agnes, read `.agents/skills/agnes-ai-stable-i2v/SKILL.md` and verify its three official URLs.

Record a dated capability snapshot and delta covering model ID, create/result endpoints, T2V/I2V/keyframe fields, image URL rules, duration/frames/fps/resolution, statuses, result URL, errors, pricing/quota, account constraints, and sources. If critical documentation is unreachable, set Phase 00 to `BLOCKED`; do not use a stale contract for batch production.

## Phase 01 - Brief

Compile the supplied base script and user intent into a brief with:

- one-sentence theme, purpose, audience, platform, duration, per-shot target, aspect ratio, resolution, fps, codec;
- visual style and forbidden styles;
- narration, dialogue, subtitles, native/generated/post audio and music plan;
- identity, scene and continuity requirements;
- budget, retry ceiling, schedule, human checkpoints;
- rights, likeness, brand, safety and policy limits;
- exact delivery files.

Do not invent a field that affects story, provider selection, cost, safety, or delivery. Mark it `BLOCKED` and ask for the missing decision.

## Runtime planning notice

Do not lock `render_runtime` here. If both Remotion and hyperframes are available, the proposal stage must **present both** and log `render_runtime_selection`. Mention this upcoming decision in the brief.

Exit only when Phase 00 and Phase 01 are `PASS`. This stage requires human approval; checkpoint as `awaiting_human` and end the turn.
