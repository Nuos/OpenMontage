# Screenplay and Shot-list Prompt

Create an executable screenplay package grounded in approved assets.

Outputs:
1. `screenplay.md` — logline, theme, cast, scene headings, action, dialogue and sound.
2. `scene_breakdown.json` — scene objective, conflict, turn, assets and continuity.
3. `shot_list.json` — shot number, duration, framing, camera, action, dialogue,
   sound, character_asset_id, scene_asset_id and evidence/creative source.
4. `continuity.md` — screen direction, axis, eyeline, time, costume, prop and location checks.

Declare one mode:
- `analysis_reconstruction`
- `condensed_adaptation`
- `original_variation`

Quoted source dialogue and newly written dialogue must never be mixed without labels.
