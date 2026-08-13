# Edit Director — News Studio

## Mission

Build schema-valid `edit_decisions` that synchronize evidence-bearing visuals with the Kokoro narration and approved local background music.

## Runtime Contract

Carry forward unchanged:
- `renderer_family: documentary-montage`
- `render_runtime: ffmpeg` (FFmpeg-First policy default; honor whatever the proposal locked)
- `composition_mode: templated` unless the proposal explicitly approved otherwise.

## Cuts

For each cut:
- source must resolve to an asset manifest ID/path;
- `in_seconds`/`out_seconds` cover the narration timeline;
- **data beats use `data_viz`/`stat_card` cuts** (self-made chart/data card) instead of dashboard screenshots;
- for still screenshots/photos, use restrained `transform.animation` such as `static`, `ken-burns-slow-zoom`, or a very slow pan;
- **posters/vertical stills: transform must guarantee full display (blur-fill), never cover-crop** — check the asset's actual pixel dimensions before setting the transform;
- **video slice cuts** (trailer/clip): source resolves to the trimmed clip asset, `in_seconds`/`out_seconds` map to the clip's own timeline; mute clip audio unless the edit plan uses it;
- preserve source masthead/date/qualifiers;
- use hard cuts/dissolves/fades as the normal transition vocabulary;
- **no padding-for-duration**: cut boundaries follow the narration/content; do not stretch holds to hit a target length.

Avoid decorative motion that makes a screenshot difficult to read.

## Audio

Configure:

```yaml
audio:
  narration:
    segments: [...]
  music:
    asset_id: approved_local_music_asset
    volume: 0.06
    fade_in_seconds: 1.0
    fade_out_seconds: 1.5
    ducking:
      enabled: true
      reduction_db: -12
      attack_ms: 180
      release_ms: 450
```

Adjust levels to the actual track; narration always wins.

Original clip audio should be absent/muted unless the script explicitly introduces it as a quote/soundbite. When used, make its role and source explicit and lower/duck narration as editorially appropriate.

## Subtitles

**Default: disabled.** Chinese-narration news videos ship without Chinese subtitles (user fixed rule). Only enable subtitles when the user explicitly requests them; then use readable bottom-center text and do not obscure publisher identity or important source text.

## Evidence Alignment Review

For each script section ask:
1. Does the visual refer to the same claim?
2. Does it come from the cited source or an explicitly labeled contextual source?
3. Could the cut imply a stronger claim than the narration/source supports?
4. Did crop/zoom remove a qualifier?
5. Is attribution visible long enough to read?

Any misleading alignment is critical and must be revised.
