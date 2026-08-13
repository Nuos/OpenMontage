# Proposal Director - Script-to-Video

Turn the approved brief into an explicit production choice. Use the live registry summary, not remembered provider names or availability.

Present 2-3 feasible paths when possible. Each path states provider tool, provider/model family, T2V/I2V/keyframe mix, sample and batch plan, expected quality, limits, itemized cost, timing, fallback boundary, audio/music plan, and render approach. Recommend one with reasons tied to the brief.

If Agnes is preferred and available, show `agnes_video` directly. Other configured providers remain alternatives. An unknown API key without a registered provider contract is not “generic compatibility”; offer a provider-tool extension as a separate implementation task.

## Required decisions

- `provider_selection` and model/mode policy;
- sample-before-batch policy and retry/cost ceiling;
- music source and narration/TTS path;
- `composition_mode`: templated or atelier;
- `render_runtime_selection`.

Query `video_compose.get_info()["render_engines"]`. When both Remotion and hyperframes are available, **present both** with one-sentence fit and tradeoff for this brief, recommend one, and wait for explicit approval. Record both in `options_considered`. If only one is available, name the unavailable alternative and reason. Never silently pick or swap `render_runtime`.

Write the proposal packet and append-only decision log. This stage requires human approval; checkpoint `awaiting_human` and end the turn.
