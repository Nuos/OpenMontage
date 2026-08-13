# OpenMontage â€" Skill Index

> For the full agent onboarding guide, see [`AGENT_GUIDE.md`](../AGENT_GUIDE.md) in the project root.

This file lists all available Layer 2 skills and documents the 3-layer knowledge architecture.

## Knowledge Architecture

```
Layer 1: tools/tool_registry.py          "What tools exist and what they can do"
         tools/base_tool.py               Each tool declares: capabilities, tier, status,
                                          dependencies, cost, and agent_skills[]

         â†" agent_skills[] points to â†"

Layer 2: skills/                          "How OpenMontage uses these tools"
         Project-specific conventions:     Pipeline integration, artifact mappings,
         {core,creative,meta,pipelines}/   enhancement chain order, quality checklists

         â†" references underlying tech in â†"

Layer 3: .agents/skills/                  "How the technology itself works"
         Generic API knowledge from        Correct import paths, code patterns,
         skills.sh (47 installed skills)   constraints, parameters â€" tech-agnostic
```

**How the agent uses this:**
1. The orchestrator queries Layer 1 (`tool_registry.support_envelope()`) to see what's available
2. Each tool's `agent_skills[]` field names the Layer 3 skills it relies on
3. Layer 2 skills (this directory) teach the agent OpenMontage-specific conventions
4. Layer 3 skills (`.agents/skills/`) provide generic API knowledge, loaded on-demand

## Capability Families & Tool Discovery

Every tool declares a `capability` (what it does) and a `provider` (who/what powers it). The registry groups tools by capability so agents can discover all options for a given task.

### Selector / Provider Pattern

For capability families with multiple providers (TTS, video generation), the architecture uses:
- **Selector tool** (`tts_selector`, `video_selector`, `image_selector`) — routes to the best available provider based on requirements, API key availability, and cost. Selectors auto-discover providers from the registry. Agents should default to selectors when the user hasn't specified a provider.
- **Provider tools** — call a specific provider directly. Agents use these when the user explicitly requests a provider or when the selector's routing isn't appropriate.

### Capability Family Reference

**Do not maintain a hardcoded tool list.** The registry is the single source of truth. Query it at runtime:

```bash
python -c "from tools.tool_registry import registry; import json; registry.discover(); print(json.dumps(registry.capability_catalog(), indent=2))"
```

Key capability families to look for in the output:

| Capability | Selector | Discovery |
|---|---|---|
| `tts` | `tts_selector` | Auto-discovers all `capability="tts"` tools |
| `video_generation` | `video_selector` | Auto-discovers all `capability="video_generation"` tools |
| `image_generation` | `image_selector` | Auto-discovers all `capability="image_generation"` tools |
| `audio_processing` | — | FFmpeg-based local tools |
| `enhancement` | — | Mixed providers |
| `analysis` | — | Mixed providers |
| `character_animation` | — | Local character specs, SVG rigs, pose libraries, action timelines, previews, and QA |
| `graphics` | — | Local rendering tools |
| `music_generation` | — | Single-provider |
| `subtitle` | — | Pure Python |
| `avatar` | — | Local GPU models |
| `video_post` | — | FFmpeg-based local tools |

### Adding New Tools

1. Place the tool in the correct capability folder (or create a new one under `tools/`)
2. Set `capability` and `provider` in the class definition
3. If joining a multi-provider family, the existing selector discovers it automatically
4. Attach relevant Layer 2 and Layer 3 skills via `agent_skills[]`
5. The registry discovers tools automatically — no manual registration needed
6. **No other files need updating** — selectors, manifests, and instructions all derive from the registry

## Core Skills

| Skill | File | Trigger | Agent Skills (Layer 3) |
|-------|------|---------|----------------------|
| FFmpeg | `core/ffmpeg.md` | Video encoding, filtering, composition | `ffmpeg`, `video-toolkit` |
| Remotion | `core/remotion.md` | React-based composition, Phase 3+ | `remotion-best-practices`, `remotion` |
| HyperFrames | `core/hyperframes.md` | HTML/CSS/GSAP composition runtime — kinetic typography, music-to-video, product promos, website capture. Vendored at v0.7.17 (2026-06-27). | `hyperframes` (router) → `hyperframes-core` (contract), `hyperframes-creative` (palette/type/narration), `hyperframes-media` (TTS/BGM/SFX/captions), `hyperframes-animation` (all motion), `hyperframes-cli`, `hyperframes-registry`, `media-use`, `motion-graphics`, `music-to-video` (beats-driven), `website-to-video`, `remotion-to-hyperframes` (migration), `gsap-core`, `gsap-timeline` |
| WhisperX | `core/whisperx.md` | Transcription with word-level timestamps | `speech-to-text` |
| Subtitle Sync | `core/subtitle-sync.md` | Subtitle timing and alignment | `remotion-best-practices` |
| Color Grading | `core/color-grading.md` | FFmpeg color profiles, LUT workflow, accessibility | `ffmpeg` |

## Creative Skills

| Skill | File | Trigger | Agent Skills (Layer 3) |
|-------|------|---------|----------------------|
| Video Editing | `creative/video-editing.md` | Cut decisions, pacing, rhythm | `ffmpeg`, `video-toolkit` |
| Enhancement Strategy | `creative/enhancement-strategy.md` | Overlay placement and density | `ffmpeg` |
| Data Visualization | `creative/data-visualization.md` | Chart type selection, animation, label placement | `d3-viz`, `remotion-best-practices` |
| Video Stitching | `creative/video-stitching.md` | Multi-clip assembly, AI clip chaining, spatial composition | `ffmpeg`, `video-toolkit` |
| Video Gen Prompting | `creative/video-gen-prompting.md` | Universal video generation prompt vocabulary; **canonical 5-aspect spec** (Subject / Motion / Scene / Spatial / Camera); ~200 cinematography primitives | `ai-video-gen`, `ltx2`, `create-video` |
| â†³ Seedance Prompting | `creative/prompting/seedance-prompting.md` | **Preferred premium default.** Seedance 2.0 8-component structure, multi-shot, lip-sync, reference-to-video | `seedance-2-0`, `ai-video-gen` |
| â†³ Grok Prompting | `creative/prompting/grok-prompting.md` | Grok image/video prompting, edit flows, reference-image video | `grok-media` |
| â†³ Sora Prompting | `creative/prompting/sora-prompting.md` | Sora 2 structured template, advanced fields | `ai-video-gen` |
| â†³ VEO Prompting | `creative/prompting/veo-prompting.md` | VEO 3.1 14-component structure, art movements | `ai-video-gen` |
| â†³ LTX Prompting | `creative/prompting/ltx-prompting.md` | LTX-2 6-element structure, audio prompting | `ltx2` |
| â†³ HunyuanVideo Prompting | `creative/prompting/hunyuan-prompting.md` | HunyuanVideo formula, I2V best practices | â€" |
| Storytelling | `creative/storytelling.md` | Narrative structure, hooks, pacing, Mayer's principles | â€" |
| Sound Design | `creative/sound-design.md` | Audio ducking, LUFS targets, SFX timing, AI TTS mixing | `elevenlabs` |
| Typography | `creative/typography.md` | Font selection, text sizing, safe zones, caption styling | â€" |
| ManimCE Usage | `creative/manim-usage.md` | Scene composition, animation timing, color usage | `manimce-best-practices` |
| Image Gen Usage | `creative/image-gen-usage.md` | Prompt consistency, hero reference, batch strategy | `flux-best-practices`, `bfl-api` |
| Image Provider Usage | `creative/image-provider-usage.md` | Provider selection (FLUX/Grok/OpenAI/Recraft/stock), cost-quality tradeoffs | `flux-best-practices`, `bfl-api`, `grok-media` |
| B-Roll Planning | `creative/broll-planning.md` | Stock vs. generated decision, query construction, footage evaluation | — |
| Stock Sourcing Usage | `creative/stock-sourcing-usage.md` | Pexels/Pixabay usage, parameters, licensing, integration | — |
| Scene Detect Usage | `creative/scene-detect-usage.md` | Threshold tuning, algorithm selection, content presets | â€" |
| Diagram Gen Usage | `creative/diagram-gen-usage.md` | Complexity limits, progressive building, themes | `beautiful-mermaid` |
| Music Gen Usage | `creative/music-gen-usage.md` | BPM selection, prompt engineering, duration matching | `music`, `elevenlabs` |
| Background Removal | `creative/bg-remove-usage.md` | Model selection, alpha matting, compositing workflows | â€" |
| Upscaling | `creative/upscale-usage.md` | Scale factor, model selection, face-aware upscaling | â€" |
| Face Restoration | `creative/face-restore-usage.md` | CodeFormer/GFPGAN selection, fidelity tuning, vs face_enhance | â€" |
| Lip Sync | `creative/lip-sync-usage.md` | Wav2Lip model selection, dubbing workflows, input requirements | `faceswap` |
| Talking Head Gen | `creative/talking-head-gen-usage.md` | SadTalker/MuseTalk, photo-to-video, expression tuning | `avatar-video` |
| Video Understanding | `creative/video-understand-usage.md` | Visual QA, quality gating, scene classification | `video-understand` |

## Pipeline Type Skills

Pipeline type skills provide production guidance for specific video formats, independent of the animated-explainer or talking-head pipeline.

| Skill | File | When to Use |
|-------|------|-------------|
| Short-Form | `creative/short-form.md` | TikTok, Reels, Shorts â€" vertical 9:16, under 60s |
| Long-Form | `creative/long-form.md` | YouTube 10+ min â€" chapters, retention, end screens |
| Screen Recording | `creative/screen-recording.md` | Code walkthroughs, tutorials, software demos |
| Animation Pipeline | `creative/animation-pipeline.md` | Motion graphics, easing, transitions, composition |
| Character Animation Pipeline | `pipelines/character-animation/` | Rigged local cartoon characters, pose libraries, action timelines, SVG/Canvas/Remotion/HyperFrames rendering |
| Cinematic | `creative/cinematic.md` | Letterbox, film pacing, layered audio, color grading |

## Pipeline Stage Director Skills

Stage director skills teach the agent HOW to execute each pipeline stage. Each skill is a detailed markdown file with process steps, quality rubrics, and self-evaluation criteria.

<!-- visual-prompt-pipeline-v1 -->
### Visual Prompt Pipeline (`pipelines/visual-prompt/`) - v1.0

Prompt-only pipeline: source decomposition -> pre-prompt visual design -> visual audit/revision -> tagged prompt compilation -> prompt-fidelity audit -> preflight/final delivery. It does not generate media.

| Skill | File | Stage |
|---|---|---|
| Executive Producer | `pipelines/visual-prompt/executive-producer.md` | `all` |
| Intake Director | `pipelines/visual-prompt/intake-director.md` | `intake` |
| Scene Decomposition Director | `pipelines/visual-prompt/scene-decomposition-director.md` | `scene_decomposition` |
| Visual Design Director | `pipelines/visual-prompt/visual-design-director.md` | `visual_design` |
| Visual Design Review Director | `pipelines/visual-prompt/visual-design-review-director.md` | `visual_design_review` |
| Visual Design Revision Director | `pipelines/visual-prompt/visual-design-revision-director.md` | `visual_design_revision` |
| Prompt Compiler Director | `pipelines/visual-prompt/prompt-compiler-director.md` | `prompt_compile` |
| Prompt Fidelity Audit Director | `pipelines/visual-prompt/prompt-fidelity-audit-director.md` | `prompt_fidelity_audit` |
| Prompt Revision Director | `pipelines/visual-prompt/prompt-revision-director.md` | `prompt_revision` |
| Preflight Director | `pipelines/visual-prompt/preflight-director.md` | `preflight` |
| Finalize Director | `pipelines/visual-prompt/finalize-director.md` | `finalize` |

### Story Lab Pipeline (`pipelines/story-lab/`) - v2.0

Creative-development pipeline: intake -> analysis -> creative proposal -> story bible -> architecture -> screenplay -> rewrite -> final QA -> packaged delivery. It produces screenplay packages rather than rendered video, and keeps source claims, interpretation, invention, user approval, and continuity traceability separate.

| Skill | File | Stage |
|---|---|---|
| Executive Producer | `pipelines/story-lab/executive-producer.md` | `all` |
| Intake Director | `pipelines/story-lab/intake-director.md` | `intake` |
| Concept Analyst | `pipelines/story-lab/concept-analyst.md` | `analysis` |
| Proposal Director | `pipelines/story-lab/proposal-director.md` | `creative_proposal` |
| Story Bible Director | `pipelines/story-lab/story-bible-director.md` | `story_bible` |
| Architecture Director | `pipelines/story-lab/architecture-director.md` | `architecture` |
| Screenplay Director | `pipelines/story-lab/screenplay-director.md` | `screenplay` |
| Rewrite Director | `pipelines/story-lab/rewrite-director.md` | `rewrite` |
| QA Director | `pipelines/story-lab/qa-director.md` | `final_qa` |
| Delivery Director | `pipelines/story-lab/delivery-director.md` | `delivery` |

### Script-to-Video Pipeline (`pipelines/script-to-video/`) - v1.0

Compiles a base script through the guide's Phase 00-15 contract: current provider verification, semantic locks, shot contracts, per-shot routing, Gate 01/02/03, minimal repair, regression, composition, and secret-free archive. It uses `video_selector`, so Agnes AI or any other configured and registered video provider can be selected without changing pipeline code.

### Animated Explainer Pipeline (`pipelines/explainer/`) — v2.0

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/explainer/executive-producer.md` | `all` | **8-stage serial orchestration, quality gates, cross-stage checks, send-back** |
| **Research Director** | `pipelines/explainer/research-director.md` | `research` | **Web research methodology, 5 search batches, landscape/trending/data/audience/expert analysis** |
| **Proposal Director** | `pipelines/explainer/proposal-director.md` | `proposal` | **Concept options from research, production plan, cost estimate, approval gate** |
| Script Director | `pipelines/explainer/script-director.md` | `script` | Narrative architecture, timing, enhancement cues, research integration |
| Scene Director | `pipelines/explainer/scene-director.md` | `scene_plan` | Visual planning, technique library, feasibility |
| Asset Director | `pipelines/explainer/asset-director.md` | `assets` | TTS, image gen, diagram gen, music, budget |
| Edit Director | `pipelines/explainer/edit-director.md` | `edit` | Timeline assembly, subtitles, audio ducking |
| Compose Director | `pipelines/explainer/compose-director.md` | `compose` | FFmpeg/Remotion render, audio mixing |
| Publish Director | `pipelines/explainer/publish-director.md` | `publish` | SEO metadata, chapters, export packaging |

> **Note:** The old `idea-director.md` still exists for reference but is superseded by the research + proposal two-stage flow in v2.0. The talking-head pipeline continues to use its own `idea-director`.

### Talking Head Pipeline (`pipelines/talking-head/`)

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| Idea Director | `pipelines/talking-head/idea-director.md` | `idea` | Footage inspection, content assessment |
| Script Director | `pipelines/talking-head/script-director.md` | `script` | Transcription, section segmentation |
| Scene Director | `pipelines/talking-head/scene-director.md` | `scene_plan` | Enhancement planning, overlay placement |
| Asset Director | `pipelines/talking-head/asset-director.md` | `assets` | Subtitle gen, audio extraction |
| Edit Director | `pipelines/talking-head/edit-director.md` | `edit` | Cut assembly, subtitle config |
| Compose Director | `pipelines/talking-head/compose-director.md` | `compose` | Enhancement chain, render |
| Publish Director | `pipelines/talking-head/publish-director.md` | `publish` | Metadata, export packaging |

### Screen Demo Pipeline (`pipelines/screen-demo/`) — v2.0

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/screen-demo/executive-producer.md` | `all` | **7-stage serial orchestration, legibility gates, audio clarity, pacing checks** |
| Idea Director | `pipelines/screen-demo/idea-director.md` | `idea` | Workflow scoping, UI density assessment, output-shape choice |
| Script Director | `pipelines/screen-demo/script-director.md` | `script` | Action mapping, procedural narration, speed planning |
| Scene Director | `pipelines/screen-demo/scene-director.md` | `scene_plan` | Crop planning, callout restraint, aspect-ratio viability |
| Asset Director | `pipelines/screen-demo/asset-director.md` | `assets` | Subtitle-first asset kit, audio cleanup, reusable overlays |
| Edit Director | `pipelines/screen-demo/edit-director.md` | `edit` | Tight timeline planning, speed notes, subtitle zone control |
| Compose Director | `pipelines/screen-demo/compose-director.md` | `compose` | Legibility-first render, crisp screen output, verification |
| Publish Director | `pipelines/screen-demo/publish-director.md` | `publish` | Searchable metadata, chapter packaging, thumbnail concepts |

### Clip Factory Pipeline (`pipelines/clip-factory/`) — v2.0

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/clip-factory/executive-producer.md` | `all` | **7-stage serial orchestration, clip selection gates, batch consistency, hook placement** |
| Idea Director | `pipelines/clip-factory/idea-director.md` | `idea` | Batch strategy, clip families, yield planning |
| Script Director | `pipelines/clip-factory/script-director.md` | `script` | Transcript mining, ranking, standalone validation |
| Scene Director | `pipelines/clip-factory/scene-director.md` | `scene_plan` | Platform framing, safe zones, crop-viability planning |
| Asset Director | `pipelines/clip-factory/asset-director.md` | `assets` | Shared brand kit, rebased subtitles, batch audio consistency |
| Edit Director | `pipelines/clip-factory/edit-director.md` | `edit` | Hook-first mini-edits, series consistency |
| Compose Director | `pipelines/clip-factory/compose-director.md` | `compose` | Multi-job rendering, batch resilience, per-output verification |
| Publish Director | `pipelines/clip-factory/publish-director.md` | `publish` | Posting order, platform copy, batch cataloging |

### Podcast Repurpose Pipeline (`pipelines/podcast-repurpose/`) — v2.0

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/podcast-repurpose/executive-producer.md` | `all` | **7-stage serial orchestration, audio preservation gates, clip quality, multi-deliverable** |
| Idea Director | `pipelines/podcast-repurpose/idea-director.md` | `idea` | Deliverable mix by source mode, realistic long-form planning |
| Script Director | `pipelines/podcast-repurpose/script-director.md` | `script` | Diarized transcript truth, highlight ranking, chapter mapping |
| Scene Director | `pipelines/podcast-repurpose/scene-director.md` | `scene_plan` | Source-faithful treatments, audiogram vs quote vs companion planning |
| Asset Director | `pipelines/podcast-repurpose/asset-director.md` | `assets` | Subtitle-first packaging, speaker assets, optional topic art |
| Edit Director | `pipelines/podcast-repurpose/edit-director.md` | `edit` | Hook-led podcast clips, quote hold time, companion simplicity |
| Compose Director | `pipelines/podcast-repurpose/compose-director.md` | `compose` | Audio-first rendering, deliverable prioritization |
| Publish Director | `pipelines/podcast-repurpose/publish-director.md` | `publish` | Episode cross-linking, guest attribution, staggered release logic |

### Cinematic Pipeline (`pipelines/cinematic/`) — v2.0

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/cinematic/executive-producer.md` | `all` | **7-stage serial orchestration, emotional pacing gates, color consistency, audio dynamics** |
| Idea Director | `pipelines/cinematic/idea-director.md` | `idea` | Emotional arc selection, source truth, delivery-shape planning |
| Script Director | `pipelines/cinematic/script-director.md` | `script` | Beat mapping, dialogue selects, title-card restraint |
| Scene Director | `pipelines/cinematic/scene-director.md` | `scene_plan` | Hero-frame planning, reveal structure, transition limits |
| Asset Director | `pipelines/cinematic/asset-director.md` | `assets` | Source selects, support-insert discipline, music/ambience planning |
| Edit Director | `pipelines/cinematic/edit-director.md` | `edit` | Emotion-first pacing, reveal timing, audio-driven rhythm |
| Compose Director | `pipelines/cinematic/compose-director.md` | `compose` | Grade and mix finishing, frame-treatment judgment |
| Publish Director | `pipelines/cinematic/publish-director.md` | `publish` | Hero vs teaser packaging, poster-frame concepts |

### Animation Pipeline (`pipelines/animation/`) — v2.0

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/animation/executive-producer.md` | `all` | **8-stage serial orchestration, quality gates, motion consistency, math accuracy checks** |
| **Research Director** | `pipelines/animation/research-director.md` | `research` | **Topic + animation technique research, visual reference scan, mode-informed angles** |
| **Proposal Director** | `pipelines/animation/proposal-director.md` | `proposal` | **Animation mode selection (Manim/Remotion/AI/diagram), reuse strategy, cost estimate, approval gate** |
| Script Director | `pipelines/animation/script-director.md` | `script` | Animation-ready beats, text restraint, research integration, mode-aware writing |
| Scene Director | `pipelines/animation/scene-director.md` | `scene_plan` | Animatic planning, transition systems, tool-path mapping |
| Asset Director | `pipelines/animation/asset-director.md` | `assets` | Deterministic asset choice, reusable motifs, feasibility truth |
| Edit Director | `pipelines/animation/edit-director.md` | `edit` | Hold timing, stagger rules, readable motion planning |
| Compose Director | `pipelines/animation/compose-director.md` | `compose` | Sharp render output, timing integrity, safe-zone checks |
| Publish Director | `pipelines/animation/publish-director.md` | `publish` | Animation-mode packaging, thumbnail-system alignment |

> **Note:** The old `idea-director.md` still exists for reference but is superseded by the research + proposal two-stage flow in v2.0.

### Hybrid Pipeline (`pipelines/hybrid/`) — v2.0

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/hybrid/executive-producer.md` | `all` | **7-stage serial orchestration, source/support balance gates, overlay density, coherence** |
| Idea Director | `pipelines/hybrid/idea-director.md` | `idea` | Anchor-medium selection, support-layer planning, fallback visibility |
| Script Director | `pipelines/hybrid/script-director.md` | `script` | Source-vs-support beat mapping, dialogue retention, support justification |
| Scene Director | `pipelines/hybrid/scene-director.md` | `scene_plan` | Source-primary layout rules, overlay density control, variant-safe planning |
| Asset Director | `pipelines/hybrid/asset-director.md` | `assets` | Shared support kits, source-vs-generated asset tracking |
| Edit Director | `pipelines/hybrid/edit-director.md` | `edit` | Anchor-cut-first workflow, layered support timing, readable variants |
| Compose Director | `pipelines/hybrid/compose-director.md` | `compose` | Source/support balance checks, variant verification, coherent mix |
| Publish Director | `pipelines/hybrid/publish-director.md` | `publish` | Master-vs-derivative packaging, source-mix metadata |

### Avatar Spokesperson Pipeline (`pipelines/avatar-spokesperson/`) — v2.0

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/avatar-spokesperson/executive-producer.md` | `all` | **7-stage serial orchestration, lip-sync quality gates, presenter framing, CTA landing** |
| Idea Director | `pipelines/avatar-spokesperson/idea-director.md` | `idea` | Avatar-path classification, CTA scoping, capability truth |
| Script Director | `pipelines/avatar-spokesperson/script-director.md` | `script` | Spoken-copy shaping, scene-safe pacing, text restraint |
| Scene Director | `pipelines/avatar-spokesperson/scene-director.md` | `scene_plan` | Presenter layout, background discipline, variant realism |
| Asset Director | `pipelines/avatar-spokesperson/asset-director.md` | `assets` | Avatar-path locking, narration resolution, minimal support kits |
| Edit Director | `pipelines/avatar-spokesperson/edit-director.md` | `edit` | Presenter-first cut planning, overlay timing, CTA landing |
| Compose Director | `pipelines/avatar-spokesperson/compose-director.md` | `compose` | Lip-sync verification, subtitle-safe framing, clean render checks |
| Publish Director | `pipelines/avatar-spokesperson/publish-director.md` | `publish` | Audience-led packaging, presenter-first thumbnail concepts |

### Localization Dub Pipeline (`pipelines/localization-dub/`) — v2.0

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/localization-dub/executive-producer.md` | `all` | **7-stage serial orchestration, translation accuracy gates, timing preservation, per-locale QA** |
| Idea Director | `pipelines/localization-dub/idea-director.md` | `idea` | Scope definition, locale planning, glossary and review capture |
| Script Director | `pipelines/localization-dub/script-director.md` | `script` | Transcript truth, translated script packaging, term preservation |
| Scene Director | `pipelines/localization-dub/scene-director.md` | `scene_plan` | Dub-mode selection, timing-risk mapping, on-screen text planning |
| Asset Director | `pipelines/localization-dub/asset-director.md` | `assets` | Subtitle-first localization kit, dubbed audio generation, optional lip sync |
| Edit Director | `pipelines/localization-dub/edit-director.md` | `edit` | Locale-specific timelines, coverage planning, timing adjustments |
| Compose Director | `pipelines/localization-dub/compose-director.md` | `compose` | Per-locale rendering, subtitle-fit checks, output labeling |
| Publish Director | `pipelines/localization-dub/publish-director.md` | `publish` | Locale packaging, metadata precision, QA-note retention |

### Video Analysis Assets Pipeline (`pipelines/video-analysis-assets/`) — v1.0

Analysis-first pipeline for URL or local video inputs. Reuses OpenMontage's deterministic extraction tools, enriches results with local-first multimodal understanding (MiniCPM-V local backend by default, optional Gemini/Qwen behind explicit cloud permission), fuses visual/audio/dialogue evidence, and produces film critique reports, reusable character/scene/classic-plot prompt assets, and screenplay/shot-list assets. Routes visual understanding through `video_understand_selector`; audio through `audio_probe`/`audio_energy` (+ optional `audio_source_separator`/`music_analyzer`); timeline fusion through `multimodal_timeline_builder`.

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/video-analysis-assets/executive-producer.md` | `all` | **10-stage serial orchestration, backend policy (local-first), cross-stage evidence rules, send-back** |
| Intake Director | `pipelines/video-analysis-assets/intake-director.md` | `intake` | Source contract, analysis depth, privacy/cloud-upload permission, dependency preflight |
| Decompose Director | `pipelines/video-analysis-assets/decompose-director.md` | `decompose` | ffprobe metadata, scenes, keyframes, audio/subtitle inventory with provenance + hashes |
| Visual Analysis Director | `pipelines/video-analysis-assets/visual-analysis-director.md` | `visual_analysis` | Five-aspect per-scene visual description, character clusters, evidence-grounded identities |
| Audio Analysis Director | `pipelines/video-analysis-assets/audio-analysis-director.md` | `audio_music_analysis` | Speech/music/effects separation, BPM/key/segments, narrative function, no song-title claims |
| Dialogue Analysis Director | `pipelines/video-analysis-assets/dialogue-analysis-director.md` | `dialogue_analysis` | Timecoded transcript, speaker IDs, speech acts, classic-line candidates |
| Fusion Director | `pipelines/video-analysis-assets/fusion-director.md` | `multimodal_fusion` | One canonical timeline, character↔speaker mapping, uncertainty register, ≥99% coverage |
| Report Director | `pipelines/video-analysis-assets/report-director.md` | `report` | Film critique with facts/interpretation/evaluation layers, timestamp-grounded |
| Prompt Assets Director | `pipelines/video-analysis-assets/prompt-assets-director.md` | `prompt_assets` | Character/scene/classic-plot prompt assets with stable identity anchors |
| Screenplay Director | `pipelines/video-analysis-assets/screenplay-director.md` | `screenplay_assets` | Executable screenplay, scene breakdown, shot list, continuity checks |
| Package Director | `pipelines/video-analysis-assets/package-director.md` | `package` | Offline delivery index, secret scan, rerun instructions, release status |
| Gateway (meta) | `meta/video-analysis-gateway.md` | `all` | Independent PASS/REVISE/BLOCK review, evidence sampling, send-back to owning stage |

> **Note:** This pipeline has no `idea`/`proposal`/`edit`/`compose` stages — the source video is the brief. It extends analysis, not composition, and produces no render.

### WeChat Article Pipeline (`pipelines/wechat-article/`) — v1.0

End-to-end WeChat Official Account article production (15 stages, 6 human gates). Produces a locally reproducible publish bundle (`wechat_html_packager`) with strict WeChat HTML compatibility (≤14px body text, `text-indent: 2em`, no links/scripts/forbidden CSS, canonical SHA-256), then optional private draft upload and approval-fingerprint-gated public publish (`wechat_official_account`). Credentials come only from env vars; access tokens never enter artifacts/checkpoints/logs.

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Editor** | `pipelines/wechat-article/executive-editor.md` | `all` | 15-stage serial orchestration, cross-stage invariants, hard-block rule, gate protocol |
| Intake Director | `pipelines/wechat-article/intake-director.md` | `intake` | Scope/platform/audience/publish-intent contract, source vs process-note separation |
| Topic Director | `pipelines/wechat-article/topic-director.md` | `topic` | Admission filter first, fact level A–D, vetoes, 8-module scoring, weights, evidence coefficient |
| Research Director | `pipelines/wechat-article/research-director.md` | `research` | Claim-oriented brief (verified/attributed/inference/opinion), source-to-claim mapping |
| Proposal Director | `pipelines/wechat-article/proposal-director.md` | `proposal` | Surface/mid/deep topic, core question, central judgment, ≥3 directions, 4:3 cover concept |
| Outline Director | `pipelines/wechat-article/outline-director.md` | `outline` | Module unique-function control plan, anti-redundancy, visual/table needs |
| Draft Director | `pipelines/wechat-article/draft-director.md` | `draft` | Body purity (no process metadata), claim anchors in metadata only |
| Fact Check Director | `pipelines/wechat-article/fact-check-director.md` | `fact_check` | **HARD GATE**: names/dates/roles/numbers/quotes, privacy/defamation/copyright, no PASS_WITH_WARNINGS |
| Editorial Director | `pipelines/wechat-article/edit-director.md` | `edit` | Macro/meso/micro editing, anti-redundancy, dedup scan |
| Visual Director | `pipelines/wechat-article/visual-director.md` | `visuals` | 4:3 cover, info-role visuals, ≤4 nodes/row, provenance |
| Package Director | `pipelines/wechat-article/package-director.md` | `package` | `wechat_html_packager`: HTML/CSS compat, asset paths, dedup, bundle hash |
| Final Review Director | `pipelines/wechat-article/final-review-director.md` | `final_review` | Holistic pre-upload review, bundle hash shown to human |
| WeChat Publish Director | `pipelines/wechat-article/wechat-publish-director.md` | `draft_upload`–`publish_verify` | `wechat_official_account` actions, CDN image mapping, approval fingerprint, stale-approval guard |

### News Studio Pipeline (`pipelines/news-studio/`) — v1.0

Source-first Mandarin news broadcast pipeline (3–5 min). Turns a user topic direction into a claim/source-led broadcast: research builds a claim ledger + source candidates, the proposal locks a local `music_library` track and Kokoro Xiaoxiao (`zf_xiaoxiao`) narration, and scenes use real source visuals (article/report screenshots via `news_web_capture`, original video excerpts via `video_downloader`/`video_trimmer`). No AI reenactment of real events by default. Narration via `kokoro_http_tts`; render via `video_compose` (default `remotion`); publish ships source/rights sidecars.

| Skill | File | Stage | Key Capabilities |
|-------|------|-------|-----------------|
| **Executive Producer** | `pipelines/news-studio/executive-producer.md` | `all` | 8-stage serial orchestration, claim/source discipline, source-first visual policy, runtime lock |
| Research Director | `pipelines/news-studio/research-director.md` | `research` | Freshness/timestamps, ≥5 credible sources, claim ledger, source candidates, contested-claim marking |
| Proposal Director | `pipelines/news-studio/proposal-director.md` | `proposal` | ≥3 distinct editorial angles, 180–300s source-led concept, BGM track lock, voice sample sub-stage, runtime contract |
| Script Director | `pipelines/news-studio/script-director.md` | `script` | source_ref on every factual section, fact/allegation/interpretation distinction, spoken Mandarin pacing |
| Scene Director | `pipelines/news-studio/scene-director.md` | `scene_plan` | Evidence-tracks-claim scene mapping, real-source visual mix, no reenactment, provenance slots |
| Asset Director | `pipelines/news-studio/asset-director.md` | `assets` | Screenshot sidecars (final URL/title/timestamp/hash), source ledger, rights review, narration/music lock |
| Edit Director | `pipelines/news-studio/edit-director.md` | `edit` | Evidence/narration alignment, honest crops, clip audio muting, music ducking, subtitles |
| Compose Director | `pipelines/news-studio/compose-director.md` | `compose` | Remotion render, ducked mix, source-transition editorial QA, hard-blocker classes |
| Publish Director | `pipelines/news-studio/publish-director.md` | `publish` | Export bundle + source/rights sidecars, headline fact/uncertainty precision, publish gate |

## Meta Skills

Cross-cutting skills that apply to all pipelines:

| Skill | File | Purpose |
|-------|------|---------|
| Onboarding | `meta/onboarding.md` | First-interaction greeting, capability discovery, starter prompts |
| Reviewer | `meta/reviewer.md` | Self-review protocol after every stage |
| Checkpoint Protocol | `meta/checkpoint-protocol.md` | When/how to checkpoint and request human approval |
| Skill Creator | `meta/skill-creator.md` | Dynamically create new skills during pipeline runs |
| Animation Runtime Selector | `meta/animation-runtime-selector.md` | Choose render runtime + animation library per scene |
| Taste Direction | `meta/taste-direction.md` | Convert a brief into taste dials, anti-patterns, and reference strategy for proposal/playbook/atelier work |
| Bespoke Composition (Atelier) | `meta/bespoke-composition.md` | Hand-author a composition from scratch (hero work) — no stock scene-types; routes art-direction → motion principles → engine mechanics → atelier render |

## Style Playbooks

Style playbooks (`styles/*.yaml`) define visual language, typography, motion, audio, and asset generation constraints. They are validated against `schemas/styles/playbook.schema.json`.

| Playbook | Category | Mood | Best For |
|----------|----------|------|----------|
| `clean-professional` | motion-graphics | polished, trustworthy | Corporate, educational, SaaS |
| `premium-minimalist` | minimalist | calm, editorial | Investor updates, expert explainers, product narratives |
| `flat-motion-graphics` | motion-graphics | energetic, bold | Social media, TikTok, startups |
| `minimalist-diagram` | whiteboard | focused, technical | Technical deep-dives, architecture |

Load via `styles/playbook_loader.py`: `load_playbook("clean-professional")`

## Installed Agent Skills (Layer 3)

All agent skills live in `.agents/skills/` and are managed via `npx skills add`.
Claude Code accesses them via symlinks in `.claude/skills/`.

| Category | Installed Skills | Source |
|----------|-----------------|--------|
| **Video Composition** | `remotion-best-practices`, `remotion`, `hyperframes` (router), `hyperframes-core`, `hyperframes-creative`, `hyperframes-media`, `hyperframes-animation`, `hyperframes-cli`, `hyperframes-registry`, `media-use`, `motion-graphics`, `music-to-video`, `remotion-to-hyperframes`, `website-to-video` | `remotion-dev/skills`, `digitalsamba/claude-code-video-toolkit`, `heygen-com/hyperframes` (vendored v0.7.17, see `.agents/skills/hyperframes/PROVENANCE.md`) |
| **Video Processing** | `ffmpeg`, `video-toolkit` | `digitalsamba/claude-code-video-toolkit` |
| **TTS & Audio** | `text-to-speech`, `speech-to-text`, `music`, `sound-effects`, `elevenlabs`, `agents`, `setup-api-key` | `elevenlabs/skills`, `digitalsamba/claude-code-video-toolkit` |
| **Image Generation** | `flux-best-practices`, `bfl-api`, `grok-media` | `black-forest-labs/skills`, local OpenMontage skill |
| **Math Animation** | `manimce-best-practices`, `manimgl-best-practices`, `manim-composer` | `adithya-s-k/manim_skill` |
| **3D Graphics** | `threejs-animation`, `threejs-fundamentals`, `threejs-geometry`, `threejs-interaction`, `threejs-lighting`, `threejs-loaders`, `threejs-materials`, `threejs-postprocessing`, `threejs-shaders`, `threejs-textures` | `cloudai-x/threejs-skills` |
| **Diagrams** | `beautiful-mermaid`, `d3-viz` | `intellectronica/agent-skills`, `davila7/claude-code-templates` |
| **Animation** | `framer-motion`, `lottie-bodymovin` | `pproenca/dot-skills`, `dylantarre/animation-principles` |
| **Design** | `tailwind-design-system`, `web-design-guidelines`, `vercel-react-best-practices`, `vercel-composition-patterns` | `wshobson/agents`, `vercel-labs/agent-skills` |
| **AI Video (HeyGen)** | `heygen`, `avatar-video`, `create-video`, `faceswap`, `ai-video-gen`, `video-download`, `video-edit`, `video-translate`, `video-understand`, `visual-style` | `heygen-com/skills` |
| **Video Analysis (ClawHub)** | `video-understanding` (Gemini multimodal, `gemini_video_understand` backend), `video-analyzer` (yt-dlp→whisper transcript + TL;DR/key-moments template), `video-to-screenplay` (transcript → story DNA → screenplay) | ClawHub: `@bill492/video-understanding`, `@minilozio/video-analyzer-skill`, `@hyldmh/video-to-screenplay` |
| **AI Video (Premium)** | `seedance-2-0` — preferred premium default (cinematic, trailer, multi-shot, lip-sync, synced audio); accessed via `seedance_video` (fal.ai) or `heygen_video` Avatar Shots | Local OpenMontage skill |
| **Infrastructure** | `acestep`, `ltx2`, `playwright-recording` | `digitalsamba/claude-code-video-toolkit` |

<!-- BEGIN director-cinematography-pipelines -->

### Director + Cinematography Pipelines (extension)

| Pipeline | Stage skills | Purpose |
|---|---|---|
| Director | `pipelines/director/` + `pipelines/production-common/` | Script breakdown, directorial concept, scene state, blocking, shot intent, continuity, previs prompt package, handoff |
| Cinematography | `pipelines/cinematography/` + `pipelines/production-common/` | Visual strategy, camera/lens, lighting, exposure/color, movement, technical shot plan, camera tests, prompt package, handoff |

Shared skills are intentionally single-source to prevent Director/DP overlap drift.

<!-- END director-cinematography-pipelines -->
<!-- BEGIN visual-production-control-v2 -->

### Visual Production Control v2

- `visual-production`: recommended end-to-end live-action generated-media pipeline
- `director`: directing only; no image/video generation tools
- `cinematography`: production design + character reality + DP + prompt preflight + camera test + visual reality QA

Hard rule: no generated media before Prompt Preflight PASS.

<!-- END visual-production-control-v2 -->
