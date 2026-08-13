# Multimodal Fusion Prompt

Build one canonical timeline from visual, audio/music and dialogue artifacts.

For each beat:
- start/end and scene IDs;
- visible characters, speaker IDs, actions, setting and camera;
- dialogue, music, sound effects and silence;
- narrative function and causal links;
- evidence_refs from at least one source, preferably two;
- confidence and unresolved contradictions.

Use this evidence priority:
1. Original embedded metadata/tracks.
2. Deterministic extraction measurements.
3. Agreement across independent models.
4. Single-model inference.
5. Analyst interpretation.

Never erase contradictions. Put them in `uncertainty_register` and identify the
earliest stage that can resolve each one.
