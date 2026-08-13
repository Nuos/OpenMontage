# Asset Director — News Studio

## Mission

Materialize the approved scene plan into a provenance-rich `asset_manifest` using real source captures, original video excerpts, Kokoro Xiaoxiao narration, subtitles, and approved local music.

## Required Tools

- `news_web_capture` — article/report/platform screenshots + source sidecars.
- `tts_selector` — narration; force `preferred_provider="kokoro_http"`, `voice_id="zf_xiaoxiao"` (online free Kokoro Xiaoxiao). If `kokoro_http` is unavailable (no `KOKORO_TTS_BASE_URL`), surface the blocker and only use the same-model local `kokoro-tts` CLI (`zf_xiaoxiao`) with explicit user approval — never silently pick another voice/provider.
- `music_library` — resolve the approved local BGM.
- Subtitles: **disabled by default** (see §5) — Chinese narration video ships WITHOUT Chinese subtitles unless the user explicitly asks for them.

Optional:
- `video_downloader` — fetch cited original video URL;
- `video_trimmer` — cut exact excerpts;
- `frame_sampler` — inspection/contact sheet frames.

## 1. Web Screenshots

For each web source slot:

```python
news_web_capture.execute({
  "url": source_url,
  "output_path": "projects/<id>/assets/sources/<scene>.png",
  "mode": capture_mode,
  "selector": selector_if_any,
  "width": 1920,
  "height": 1080,
  "save_html": False,
})
```

Never use `hide_selectors` to remove publisher identity, dates, disclaimers, qualifiers, or context relevant to meaning.

Store in the asset entry:
- `type: image`;
- `subtype: article_screenshot | report_screenshot | platform_screenshot | source_photo`;
- `source_tool: news_web_capture`;
- `provider: playwright`;
- `original_url`;
- `license` only if known; otherwise use a clear `unknown/rights-review-required` note in metadata rather than inventing a license.

## 2. Self-Made Data Visuals (preferred over dashboard screenshots)

For every numbers-heavy beat (box-office totals, rankings, percentages), produce a **self-made data visual** instead of a full-page dashboard screenshot:

- **Stat cards / data cards**: render with FFmpeg `drawtext` over a branded newsroom-style background (deep blue gradient + white/gold text), e.g. "暑期档总票房 75亿" / "年度总票房 227亿" / "今日占比 31.4%".
- **Charts**: simple bar/ranking charts can be generated with FFmpeg drawtext blocks or a chart tool, exported as PNG, then used as a scene image.
- Numbers must match the research claim ledger exactly; add attribution line ("数据来源：灯塔专业版/猫眼专业版，快照 YYYY-MM-DD").
- Keep the source dashboard screenshot only as a secondary/background element, never the primary visual for a data beat.
- Register these in `asset_manifest` as `type: image`, `subtype: data_viz`, `source_tool: ffmpeg_drawtext | chart_tool`, with the claims they visualize.

## 3. Cast / Actor Personal Photos (人物素材)

For movie/show introductions, collect **actors' own past personal photos** (参演演员以往个人照片):

- Sources: encyclopedia pages (Wikipedia/Baidu Baike) infobox photos, actor's official stills from past films, film festival photos, career timeline photos.
- One photo per main cast member where available; verify with the local vision model that the photo actually shows the named person (source identity check).
- Register as `type: image`, `subtype: person_photo`, with `person` field.

## 4. Video Slices (影片资料视频切片, allowed)

Official trailers/clips for cited movies/shows are allowed and encouraged for movie/show segments:

1. Download the cited original media with `video_downloader` (official trailer/clip URL).
2. Trim only the planned interval with `video_trimmer`; record source URL and in/out timestamps.
3. Register as `type: video`, `subtype: trailer_clip`, with the title/film it belongs to.
4. Default to muting clip audio under narration unless the edit plan explicitly uses the original sound/quote.
5. Do not silently substitute a visually similar stock clip for a source-evidence slot.

## 3. Kokoro Xiaoxiao Narration

**Generate whole paragraphs, one TTS call per script section** — never sentence-by-sentence with artificial silence splicing (that produces choppy, robotic delivery). The model's punctuation prosody provides natural pauses.

```python
tts_selector.execute({
  "text": provider_ready_text,   # the WHOLE section text with normal punctuation
  "preferred_provider": "kokoro_http",
  "allowed_providers": ["kokoro_http"],
  "voice_id": "zf_xiaoxiao",
  "model_id": "Kokoro-82M",
  "speed": 1.0,          # FIXED 1.0x — never slow speech to pad duration (user hard requirement)
  "output_format": "wav",
  "output_path": "projects/<id>/assets/narration/sec_001.wav",
})
```

A failure here is a blocker, not permission to use another provider. If `kokoro_http` is not configured, stop and ask the user for the online service URL, or obtain explicit approval to use the same-model local CLI fallback.

For each narration asset, record provider/model/voice settings and `voice_performance` metadata.

## 4. Local Background Music

Call `music_library` and verify the exact track path stored in the approved proposal. Add it to the manifest as:
- `type: music`;
- `provider: local`;
- `source_tool: music_library`;
- `cost_usd: 0`;
- appropriate provenance/rights note supplied by the user/library metadata.

Do not generate replacement music silently. When the user supplies an exact BGM file (e.g. a FLAC attachment), copy it into `music_library/` and point `music_source.track_path` at it; loop it to cover the full video length (flac concat can yield undecodable WAVs — re-encode loops with ffmpeg and verify duration with ffprobe before mixing).

## 5. Subtitles

**Default: NO subtitles.** Chinese-narration news videos ship without Chinese subtitle tracks unless the user explicitly requests them (user preference, fixed rule). Only generate subtitles when requested, and then follow the subtitle tool contract with sentence/phrase readability.

## 6. Asset Pre-Render Review (HARD RULE)

**Before any rendering starts, every visual asset must be verified as approved content** — the footage is system-provided local images, so quality is determinable pre-render, never after:

1. **Existence & dimensions**: every asset referenced by the scene plan exists; get exact pixel size with PIL/`ffprobe` (posters are typically vertical — plan blur-fill display accordingly, never cover-crop).
2. **Content correctness**: run a local vision model (e.g. ollama MiniCPM via `/v1/chat/completions` with image_url data URL) over each image and confirm it shows what the scene claims (poster = right film, screenshot = right page + readable data, still = right subject). A screenshot that is a Forbidden/error page or a wrong-format capture FAILS this gate.
3. **Source identity**: screenshots keep masthead/date/qualifiers (see scene-director Misleading-Crop Check).
4. **Richness**: distinct image count ≥ ~1 per 10s of video; posters + cast photos + stills present per scene-director Material Richness.
5. Only after all assets pass, proceed to compose. Never "render first, inspect later".

## 6b. Execution Discipline (HARD RULE — from production review)

The asset stage is where the following review findings live; do not repeat them:

1. **Render-time choice transparency**: when choosing between FFmpeg and Remotion/Chrome for the same capability, prefer FFmpeg (AGENT_GUIDE FFmpeg-First policy) and state the choice + rationale to the user — do not let the user discover the engine from a background process.
2. **Pre-render inspection is mandatory, not optional**: since all visuals are system-provided local images, the agent can and must verify content BEFORE rendering. Rendered-then-inspected discovery of blank frames, cropped posters, or error-page screenshots is a process failure, not a rendering accident.
3. **Never fill time**: do not hold a scene, slow TTS, or pad silence to reach a target duration. If the content completes earlier, deliver a shorter, tighter piece.
4. **Never insert artificial narration pauses**: whole-paragraph synthesis only; no silent-WAV splicing between sentences.

## 7. Source Ledger

Add:

```yaml
metadata:
  source_ledger:
    - asset_id: src_img_001
      scene_id: scene_001
      claim_ref: claim_001
      original_url: https://...
      captured_at: "..."
      source_metadata_path: "...source.json"
      rights_status: unknown
      usage_note: "evidence screenshot"
  rights_review:
    - asset_id: src_img_001
      status: review_required
      note: "No license claim inferred from web availability."
```

## 7. Asset Gate

Before compose:
- all paths exist;
- source URLs match approved slots;
- screenshots show the intended content and source identity;
- clips show the intended timestamp;
- narration sample/voice is correct;
- local music is correct;
- create/reuse the Backlot storyboard/contact sheet;
- **every visual asset passed the Pre-Render Review (§6)**;
- checkpoint `awaiting_human` and stop.
