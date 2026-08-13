# Compose Director — News Studio

## Mission

Render the final news broadcast from approved edit decisions and source assets (FFmpeg-first for still-image montages per AGENT_GUIDE "FFmpeg-First Render Policy"), then produce `render_report` and `final_review`.

## Process

1. Verify the proposal/edit runtime contract (`edit_decisions.render_runtime`). **Default runtime is `ffmpeg`** (per FFmpeg-First policy — news broadcast is a still-image montage). HyperFrames (HTML/CSS/GSAP kinetic typography) and Remotion were considered at proposal time (see the `render_runtime_selection` decision in `decision_log`); a runtime swap without user approval and a revised decision-log entry is a CRITICAL governance violation. If the proposal locked a different runtime, honor it; never silently swap.
2. Build the final narration/music mix with `audio_mixer` using ducking and the target platform loudness policy. **Mix length must cover the full video**: if narration ends earlier than the video, let BGM run to the end (amix `duration=longest`), or pad with the BGM loop re-encoded to the full length — verify with ffprobe that the final audio stream spans the whole video, no silent tail.
3. Render:
   - **FFmpeg path** (default): segment-based assembly — render each scene independently (image + `scale/crop` or blur-fill + `fade` + `drawtext` overlays) to its own mp4, concat with the concat demuxer, then mux narration + BGM (+ subtitles only if requested). Use the full FFmpeg build with libfreetype (`drawtext`) — e.g. Homebrew `ffmpeg-full`; the stock Homebrew `ffmpeg` lacks `drawtext`.
   - **Remotion path**: copy media into `remotion-composer/public/<project>/` (relative staticFile paths; absolute `file://` URIs break static serving), and drive the CLI directly with an explicit timeout — `video_compose`'s 600s subprocess ceiling will kill long 1080p renders.
   - Call `video_compose` operation `render` when it can satisfy the runtime; otherwise invoke the renderer CLI directly with explicit long timeout (see AGENT_GUIDE FFmpeg-First rule 4).
4. Run technical and editorial final QA (below).

## Technical QA

- ffprobe success;
- expected resolution/frame rate/codec/audio stream;
- duration 180–300 seconds **unless an approved exception** (user may approve shorter when content is complete — no padding-for-duration);
- **no black/missing-source frames** — run an automated blackdetect scan over the whole file (`skills/pipelines/news-studio/scripts/check_frames.py <final.mp4>`, uses `ffmpeg -vf blackdetect=d=0.5:pix_th=0.10`) and assert zero black segments; also spot-check luminance (YAVG) of opening frames — a solid-color opening with YAVG < 30 is a FAIL;
- no broken asset paths;
- **subtitles: none by default** (user fixed rule); only present when explicitly requested;
- narration audible throughout (sample volume at ~15s intervals; any window with max < -45dB is a FAIL);
- music stays subordinate (BGM ≈ -12dB under narration / volume ~0.06);
- no silent audio tail at the end of the video.

## Editorial QA

Sample frames around every source transition and verify:
- screenshot source identity is readable;
- headline/date/qualifiers are not cropped out;
- **posters/stills are displayed complete** (blur-fill style, no cropping) — verify by sampling the actual rendered frame and confirming the full poster is visible;
- source clip matches the planned timestamp/content;
- no asset is presented under the wrong claim;
- no synthetic visual is masquerading as source evidence;
- every scene has real visual content (no blank/solid-color frames); opening frame shows headline + episode key points.

Cross-check `asset_manifest.metadata.source_ledger` against actual used cuts. Every evidence-bearing cut should be traceable.

## Hard Blockers

Set final review to blocking when any unresolved item exists in these classes:
- factual claim unsupported/contradicted without qualification;
- fabricated or misattributed quote;
- source URL/provenance mismatch;
- deceptive crop or sequencing;
- material rights concern requiring a decision before distribution;
- silent voice/music/runtime substitution.

Do not downgrade these merely because revision limits were reached.
