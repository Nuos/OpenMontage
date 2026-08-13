# Executive Producer — Video Analysis Assets Pipeline

## When to Use

Use when the user provides a video URL or local video and wants a structured analysis,
film critique, character/scene/classic-plot prompts, or screenplay/shot-list assets.

Do not route here when the main goal is only trimming clips, dubbing/localization,
publishing, or producing a new video from a reference. Those belong to existing
OpenMontage production pipelines.

## Architectural Position

The agent is the control plane. The YAML manifest defines stage order; stage-director
Markdown defines reasoning and quality; Python tools perform deterministic extraction
or provider calls; JSON Schema and checkpoints prevent bad artifacts from propagating.

This pipeline extends analysis, not composition. It does not create a second Python
orchestrator.

## Stages

| Stage | Director | Produces | Human Gate |
|---|---|---|---|
| intake | intake-director | source_intake | yes |
| decompose | decompose-director | media_inventory, video_analysis_brief | no |
| visual_analysis | visual-analysis-director | visual_analysis | no |
| audio_music_analysis | audio-analysis-director | audio_music_analysis | no |
| dialogue_analysis | dialogue-analysis-director | dialogue_analysis | no |
| multimodal_fusion | fusion-director | multimodal_timeline | yes |
| report | report-director | film_critique_report | yes |
| prompt_assets | prompt-assets-director | prompt_asset_manifest | yes |
| screenplay_assets | screenplay-director | screenplay_package | yes |
| package | package-director | analysis_delivery_report | no |

## Backend Policy

1. Reuse `video_analyzer` for metadata, URL/local handling, scenes, keyframes,
   transcript and audio energy.
2. `video_understand_selector` is the single visual-backend entry point.
3. Local-first order: MiniCPM-V → existing local video_understand/agent vision.
4. Cloud providers are optional and require explicit permission and configured keys.
5. Provider/model names are configuration values, not embedded in prompts.
6. Cross-provider disagreement becomes uncertainty, not silent majority voting.

## Cross-Stage Rules

- Every semantic conclusion must carry evidence references.
- Deterministic facts take precedence over model inference.
- Raw inputs and raw transcripts are immutable.
- Human approval is mandatory before prompt and screenplay assets become approved.
- Checkpoint after every stage; resume from latest valid checkpoint.
- A stage defect is corrected by its owning stage through send-back.
- Never include API keys or unnecessary raw media in the delivery ZIP.

## Final Definition of Done

The package contains schema-valid artifacts, approved report and assets, complete
provenance, model/tool versions, hashes, checkpoint/review history, known limits and
rerun instructions.
