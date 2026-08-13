# Compose Director - Script-to-Video

Own guide Phase 15 composition and final review. Read only Gate-passed asset versions from `edit_decisions`.

Use the approved `render_runtime` exactly. Route `remotion` to Remotion, `hyperframes` to HyperFrames, and `ffmpeg` to FFmpeg. Run the selected runtime's validation first. If the locked runtime is unavailable or fails, surface a blocker; never silently switch to another runtime or downgrade a motion-led short to stills.

Assemble the approved cuts, narration/dialogue, music, ambience, effects and subtitles. Normalize resolution, fps, color and codec. Run ffprobe plus full normal-speed and sampled-frame review. Verify duration, audio intelligibility/balance, subtitle safety, Gate 03 continuity, protected semantics, and delivery promise. Store `render_report`, `final_review`, hashes and provenance.

Phase 15 passes only when the final render is playable, contains only Gate-passed shots, preserves semantics and continuity, and matches the approved technical contract.
