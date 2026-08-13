# Scene Director — News Studio

## Mission

Convert the approved script into a source-evidence scene plan. The visual track should help the viewer verify and understand the narration, not merely fill time.

## Visual Priority

Prefer, in order (user preference, fixed rule):
1. **self-made data visual** (自制图表/数据卡) for box-office figures, rankings, statistics — generate with ffmpeg drawtext/stat-card or a chart tool; do NOT use a full-page data-dashboard screenshot as the primary visual;
2. original/official photo;
3. **cast/actor personal photos** (参演演员以往个人照片) — actor's own past film/still photos from encyclopedia/wiki/photo sources for movie/show introductions;
4. short clip from original video (影片资料视频切片 allowed);
5. original report/document screenshot (use sparingly, only when the page itself is the evidence);
6. screenshot of reputable coverage;
7. screenshot of relevant platform post (use sparingly);
8. brief text/stat card.

Do not use AI-generated depictions of real events as documentary evidence.

## Material Richness (HARD RULE)

A news broadcast must NOT be built from a handful of ranking-page screenshots alone. Per-scene evidence mix:
- **Self-made data visuals** for every numbers-heavy beat (box-office total, rankings, percentages) — stat cards/charts generated at render time, not dashboard screenshots;
- **Posters** (official movie/TV poster) for every film/show the narration names;
- **Cast/character personal photos** (参演演员以往个人照片) — an actor's own past work photos/stills for each main cast member where available;
- **Video slices** (影片资料视频切片) — official trailers/clips cut to the cited timestamps, allowed and encouraged for movie/show segments;
- ranking/report screenshots only for the data sections they evidence (avoid full-page dashboard captures);
- vary visual grammar across consecutive scenes (data-viz → poster → actor photo → video slice → data-viz) — never 3+ scenes of the same visual type.

Before approving the scene plan, count distinct source images: fewer than one distinct image per ~10 seconds of video is a red flag and must be expanded.

## No Blank / Solid-Color Frames (HARD RULE)

- **Never** use long solid-color frames as video content. A pure-color background with only text (e.g. a dark blue title card held for 10+ seconds) reads as a black/broken screen on many displays.
- Title cards must sit on a real image background (blurred/ darkened source screenshot, poster, or newsroom graphic) with text overlaid, OR be cut to under 2 seconds as a transition.
- **Opening / cover frame**: the very first scene must present the episode's main content up front — headline + the episode's key points list (e.g. "本期看点: 75亿大盘 / 功夫女足22.3亿 / 蜘蛛侠10.8亿超前上映 / 欢迎来龙餐馆8/11定档") over a real blurred background image. Do not make the viewer wait through an empty branded intro.

## Poster / Image Full Display (HARD RULE)

- Posters and vertical stills must be displayed **complete, never cropped**. Determine the asset's exact dimensions BEFORE rendering (they are local files — always check with PIL/`ffprobe`), then choose the display transform accordingly.
- For vertical posters in a 16:9 frame: use **blur-fill** (background = image blurred + darkened full-frame; foreground = image scaled to full height, width auto, centered) — the "画中画" style. `cover`-style crop is forbidden for posters/portraits.
- `cover` crop is acceptable only for wide 16:9 page screenshots where cropping loses no information.
- In `edit_decisions`, every poster cut must carry a transform that guarantees full display; verify by sampling the actual frame after render, not by assumption.

## Timing

- Typical screenshot/photo hold: 5–10 seconds with restrained pan/zoom.
- Typical source video excerpt: 4–12 seconds.
- Use faster cuts only when multiple sources are being compared and each remains legible.
- Avoid 3+ consecutive scenes with the exact same visual grammar.

## Required Metadata

Add `scene_plan.metadata.news_source_slots`:

```yaml
news_source_slots:
  - scene_id: scene_001
    script_section_id: sec_001
    claim_ref: claim_001
    source_id: src_001
    source_url: https://...
    source_type: article
    capture_mode: viewport
    selector: null
    desired_context: "publisher + headline + date + first key paragraph"
    source_in_seconds: null
    source_out_seconds: null
    attribution_text: "Source: ..."
    rights_note: "..."
```

For video slots, fill `source_in_seconds` and `source_out_seconds`.

## Scene Types

Use existing schema values:
- `broll` for source video/photo evidence;
- `screen_recording` for article/platform screenshots;
- `text_card` for very short factual navigation;
- `diagram` only for explanatory structure, not to fabricate an event.

## Misleading-Crop Check

A crop fails if it removes or obscures information needed to interpret the source correctly, including:
- publisher/account identity;
- publication/post date;
- “opinion”, “analysis”, “satire”, or sponsored labels;
- chart axis/legend;
- “alleged/reported/estimated” qualifiers;
- surrounding text that materially changes a quotation.

## Screenshot Capture Pitfalls (from production)

- Verify the captured screenshot actually shows the intended content BEFORE it becomes an asset: JS-heavy pages (maoyan dashboard, weibo hot-search) often render anti-bot error pages ("Forbidden", "页面无法访问") that pass as "screenshots". A direct URL fetch may 404 while the page works in a browser; use playwright with a mobile/desktop UA, and fall back to an aggregator page (e.g. tophub) when the platform blocks capture.
- Confirm the final screenshot is a real content page (list items, numbers, dates visible) via local vision model — never ship an error-page screenshot as evidence.
- Opening/title frames: check luminance (YAVG) — a "deep blue" background can read as black (YAVG < 30). Verify brightness on a sampled frame; add a real blurred image background rather than pure color.

## Gate

Present the planned source map and visual rhythm to the user before assets are downloaded/captured in bulk.
