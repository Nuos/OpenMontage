# Decompose Prompt

This stage is deterministic. Use the LLM only to interpret tool results and decide
whether extraction coverage is sufficient.

Create `media_inventory` from ffprobe, VideoAnalyzer, SceneDetect, FrameSampler,
transcript and audio outputs. Every asset entry must contain:
`asset_id`, `kind`, `path`, `source`, `start`, `end`, `scene_id`, `sha256`,
`producer_tool`, `producer_version`, and `status`.

Reject the checkpoint when:
- duration disagreement exceeds 0.5 seconds;
- a detected scene has no representative frame;
- audio/subtitle absence is not explicitly recorded;
- a generated artifact lacks provenance or hash.
