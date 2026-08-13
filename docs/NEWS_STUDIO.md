# News Studio / 新闻播报室

`news-studio` is a source-first OpenMontage pipeline for turning a user-selected news topic into a **3–5 minute Mandarin news broadcast**.

## Delivery Contract

- Duration: 180–300 seconds; default 240 seconds.
- Language: zh-CN by default.
- Visuals: real photos, original article/report screenshots, platform-report/post screenshots, original video excerpts.
- Narration: online Kokoro HTTP provider, default voice `zf_xiaoxiao` (Xiaoxiao).
- Background music: an explicitly selected local file from `music_library/`.
- Default renderer family: `documentary-montage`.
- Default runtime: `remotion`.
- AI-generated reenactments of real news events: disabled by default.

## Pipeline

```text
user topic direction
        ↓
research
  research_brief
  + claim ledger
  + source candidates
        ↓
proposal ── HUMAN GATE
  proposal_packet
  + decision_log
  + local BGM lock
  + Kokoro Xiaoxiao lock
        ↓
script ── HUMAN GATE
  source_ref on factual sections
        ↓
scene_plan ── HUMAN GATE
  scene → claim → source map
        ↓
assets ── HUMAN GATE
  article/report screenshots
  original video excerpts
  Kokoro narration
  subtitles
  approved local BGM
  + source ledger / rights review
        ↓
edit
  evidence/narration alignment
  music ducking
  subtitles
        ↓
compose
  audio_mixer + video_compose/remotion
  + final_review
        ↓
publish ── HUMAN GATE
  export_bundle
  + source/rights sidecars
```

## Why this fits OpenMontage rather than creating a parallel framework

OpenMontage already discovers pipeline manifests from `pipeline_defs/*.yaml`, discovers concrete tools recursively under `tools/`, and uses artifacts + reviewers + checkpoints as stage contracts. News Studio therefore adds only:

1. one pipeline manifest;
2. stage skills;
3. one playbook;
4. one browser-source capture tool;
5. one remote Kokoro TTS provider;
6. smoke/contract tests.

The existing common artifact schemas are reused. News-specific state lives in the existing `metadata` extension fields and existing provenance fields such as `source_ref`, `original_url`, `license`, `provider`, and `source_tool`.

## New files

```text
pipeline_defs/news-studio.yaml
skills/pipelines/news-studio/
  executive-producer.md
  research-director.md
  proposal-director.md
  script-director.md
  scene-director.md
  asset-director.md
  edit-director.md
  compose-director.md
  publish-director.md
styles/news-broadcast.yaml
tools/audio/kokoro_http_tts.py
tools/capture/news_web_capture.py
tests/pipelines/test_news_studio_manifest.py
tests/tools/test_news_studio_tools.py
```

## 1. Install the overlay

From the unpacked patch directory:

```bash
python install_news_studio.py /path/to/OpenMontage
```

Use `--force` only when deliberately replacing an earlier News Studio installation.

## 2. Install web capture dependency

```bash
cd /path/to/OpenMontage
python -m pip install playwright
python -m playwright install chromium
```

`news_web_capture` accepts only `http://` and `https://` URLs. It does not support `file://` capture and is not designed to bypass authentication, DRM, or paywalls.

## 3. Configure online Kokoro

Add to `.env`:

```bash
KOKORO_TTS_BASE_URL=https://your-kokoro-service.example
KOKORO_TTS_API_STYLE=kokoro_simple
KOKORO_TTS_API_KEY=
KOKORO_TTS_API_KEY_HEADER=Authorization
KOKORO_TTS_ENDPOINT=
KOKORO_TTS_TIMEOUT_SECONDS=120
```

### Supported HTTP shapes

#### `kokoro_simple`

Default endpoint `/tts`:

```json
{
  "text": "这里是新闻播报室。",
  "zh_voice": "zf_xiaoxiao",
  "en_voice": "af_heart",
  "speed": 1.0
}
```

The service returns audio bytes (WAV is the recommended default).

#### `openai_compatible`

Default endpoint `/v1/audio/speech`:

```json
{
  "model": "Kokoro-82M",
  "input": "这里是新闻播报室。",
  "voice": "zf_xiaoxiao",
  "response_format": "wav",
  "speed": 1.0
}
```

If your hosted provider uses another endpoint, set `KOKORO_TTS_ENDPOINT`. If it uses a custom auth header, set `KOKORO_TTS_API_KEY_HEADER`.

## 4. Add the default local BGM

Example:

```text
OpenMontage/
  music_library/
    news-studio-default.mp3
```

The proposal stage calls the existing `music_library` tool and records the **exact path** in `proposal_packet.production_plan.music_source.track_path`. There is no silent music replacement downstream.

## 5. Validate installation

```bash
python -c "from lib.pipeline_loader import load_pipeline; p=load_pipeline('news-studio'); print(p['name'], [s['name'] for s in p['stages']])"
```

Expected stage order:

```text
research proposal script scene_plan assets edit compose publish
```

Check tool discovery:

```bash
python -c "from tools.tool_registry import registry; registry.discover(); print(registry.get('kokoro_http_tts').get_info()); print(registry.get('news_web_capture').get_info())"
```

Run tests:

```bash
pytest -q tests/pipelines/test_news_studio_manifest.py tests/tools/test_news_studio_tools.py
```

## 6. User prompt examples

```text
Use news-studio to make a 4-minute Mandarin news report about [topic].
Use real source screenshots/photos/original video excerpts only.
Use Kokoro Xiaoxiao narration and music_library/news-studio-default.mp3.
```

Or:

```text
新闻播报室：围绕“[选题方向]”做一条 3-5 分钟新闻视频。
优先官方原文、论文/报告原文、人物真实照片、原始视频和主流平台报道截图；
所有事实都要有来源，存在争议的地方明确说明。
```

## 7. Source asset contract

### Screenshot asset

`news_web_capture` produces:

```text
scene_001.png
scene_001.png.source.json
```

The sidecar stores:
- requested source URL;
- final URL after redirects;
- page title;
- UTC capture timestamp;
- HTTP status when available;
- viewport/capture mode;
- screenshot SHA-256;
- optional HTML snapshot path.

### Video excerpt

Use existing tools:

```text
video_downloader(source URL)
       ↓
video_trimmer(start_seconds, end_seconds)
       ↓
asset_manifest entry with original_url + provenance
```

The clip is source evidence. Do not replace it with “similar” stock footage when the scene is supposed to prove a factual claim.

## 8. Artifact data model

### research_brief.metadata

```yaml
claim_ledger: [...]
source_candidates: [...]
```

### scene_plan.metadata

```yaml
news_source_slots: [...]
```

### asset_manifest.metadata

```yaml
source_ledger: [...]
rights_review: [...]
```

This avoids modifying shared artifact schemas while still preserving complete news-specific state.

## 9. Review / Gateway policy

Normal OpenMontage reviewer severity is retained, but News Studio adds a stricter publish rule:

**Never publish with unresolved critical findings in these classes:**
- unsupported material facts;
- fabricated/misattributed quotations;
- source/provenance mismatch;
- deceptive crop or source sequencing;
- silent Kokoro/music/runtime substitution;
- a rights issue that requires a decision before distribution.

Creative polish and minor pacing issues may be warnings. Evidence-integrity defects are hard blockers.

## 10. Known boundaries of this patch

- `news_web_capture` is designed for publicly reachable pages. Logged-in/private/paywalled pages may require a user-provided screenshot or a separately approved authenticated capture workflow.
- The patch does not choose a commercial Kokoro hosting vendor. It integrates against a configurable HTTP endpoint so the user can use the online deployment they already have.
- The patch prepares an export package via OpenMontage's publish mechanism. It does not automatically upload to YouTube/WeChat/TikTok without a separate network publisher action.
