# Dialogue Analysis Prompt

Create an evidence-grounded transcript and narrative-language analysis.

For each segment return:
`start`, `end`, `speaker_id`, `raw_text`, `normalized_text`, `language`,
`confidence`, `speech_act`, `emotion_cues`, `subtext_hypothesis`,
`plot_function`, and `evidence_refs`.

Rules:
- Keep platform subtitle, embedded subtitle and ASR variants when they conflict.
- Align speaker IDs to visual character clusters only when temporal evidence supports it.
- Mark unresolved speakers as `unknown`; do not guess.
- Preserve context around classic-line candidates.
- Separate quoted source text from paraphrase and analysis.
