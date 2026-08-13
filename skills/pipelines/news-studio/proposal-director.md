# Proposal Director — News Studio

## Mission

Convert `research_brief` into a schema-valid `proposal_packet` plus `decision_log`, then stop for the proposal approval gate.

## Editorial Options

Produce at least 3 genuinely different concepts, for example:

- **Straight News** — what happened → verified facts → responses → what happens next.
- **Timeline / Reconstruction** — chronological development with original posts, reports, and video clips.
- **Explainer / Why It Matters** — current event → context → evidence → competing interpretations → implications.

Do not make three cosmetic variants of the same structure.

## News Studio Production Locks

The selected production plan should normally contain:

```yaml
pipeline: news-studio
renderer_family: documentary-montage
render_runtime: ffmpeg          # FFmpeg-First policy: still-image montages render with FFmpeg
composition_mode: templated
delivery_promise:
  promise_type: source_led
  motion_required: false
  source_required: true
  tone_mode: educational
  quality_floor: broadcast
  approved_fallback: null
music_source:
  source_type: user_library
  track_path: /exact/path/from/music_library
voice_selection:
  provider: kokoro_http          # prefer online free Kokoro service when configured
  voice_id: zf_xiaoxiao
  speed: 1.0                      # FIXED 1.0x — never slow speech to pad duration
  delivery_style: neutral Mandarin news anchor; clear and restrained
  pacing_policy: natural sentence pauses from whole-paragraph synthesis; never insert artificial silences
  sample_approval_required: true
```

## Preflight

1. Query `music_library` and resolve an exact local track. If the user supplied an exact path, verify it exists.
2. Query `tts_selector`/registry. Require `kokoro_http_tts` availability for the default News Studio configuration (online free Kokoro Xiaoxiao preferred). If no `KOKORO_TTS_BASE_URL` is configured, surface the blocker to the user; a same-model local Kokoro (`kokoro-tts` CLI, `zf_xiaoxiao`) is an acceptable fallback ONLY with the user's approval, and the decision must be logged as a `voice_selection` revision. Never silently swap providers.
3. Query `video_compose.get_info()`. Per the FFmpeg-First policy, default News Studio runtime is **FFmpeg** for still-image/screenshot/poster montages. Present the runtime shortlist per the HARD RULE, with FFmpeg as the recommended candidate when the brief is still-dominated.
4. Estimate any remote TTS cost if configured; screenshot capture, video trim, local music, and local compose are normally local-cost operations.

## Runtime Selection Contract (HARD RULE)

News Studio's default `render_runtime` is **`ffmpeg`** (FFmpeg-First policy: the news broadcast is a still-image montage — screenshots, posters, stills, charts — which FFmpeg renders correctly in minutes without Chrome). When heavyweight runtimes are also available (`video_compose.get_info()["render_engines"]` shows `remotion`/`hyperframes` true), you MUST present the runtime shortlist to the user before locking, per AGENT_GUIDE.md "Present Both Composition Runtimes (HARD RULE)" + "FFmpeg-First Render Policy". For each runtime give: (1) one sentence on what it is best at for this specific brief, (2) one honest tradeoff, (3) your recommendation with rationale. Record the full shortlist (ffmpeg, remotion, hyperframes as applicable) as `options_considered` in a `render_runtime_selection` decision in `decision_log`, with the rejected option carrying `rejected_because`. If only one runtime is available, proceed with it but say so explicitly and record the unavailable ones as `rejected_because: "runtime not available on this machine"`.

- Default choice: **FFmpeg** for source-led news montage (still images + drawtext overlays + fades; use the full build with libfreetype, e.g. Homebrew `ffmpeg-full` — stock `ffmpeg` lacks `drawtext`).
- **Remotion** alternative: useful only if the concept genuinely needs React-driven motion, animated data-viz, or interactive compositions that static filters cannot express.
- **HyperFrames** (hyperframes) alternative: HTML/CSS/GSAP kinetic typography — useful if the concept is headline-driven kinetic text rather than evidence-led montage.
- Silent runtime substitution at compose time is a CRITICAL governance violation. Lock `render_runtime` here and carry it unchanged through `edit_decisions`.

## Proposal Contents

Each concept must state:
- title and hook;
- narrative structure;
- audience;
- exact 180–300 second duration target;
- primary claims it will establish;
- visual approach and expected source mix;
- why this angle is timely and supported by research.

## Decision Log

Record at least:
- editorial angle selection;
- voice provider/voice ID;
- local BGM track;
- renderer family;
- render runtime;
- composition mode;
- any source/right tradeoffs known before production.

## Gate

After review passes, checkpoint as `awaiting_human` and stop. Do not begin script production until the user approves this proposal gate.
