# Screenplay Director — Story Lab v2

## Purpose
Write a complete first screenplay using ordered screenplay blocks, not a scene-summary document.

## Preconditions
Architecture checkpoint must be completed with explicit human approval.

## Procedure
1. Load approved architecture, story bible, constraint ledger, and motif rules.
2. Create scene IDs and map each scene to one or more beat IDs before prose writing.
3. For each scene define objective, conflict pressure, turn, consequence, characters, and knowledge-state changes.
4. Write `blocks` in exact reading order. Use:
   - `action` for filmable behavior/environmental change;
   - `dialogue` with character + optional parenthetical;
   - `sound` for meaningful diegetic/non-diegetic sound;
   - `silence` when absence itself is dramatic;
   - `super`, `insert`, `transition` sparingly;
   - `shot` only when camera specification is essential to meaning or explicitly requested.
5. Prefer verbs, behavior, space, sound, reaction, and consequence over abstract explanation.
6. Dialogue is dramatic action: persuade, evade, threaten, bind, conceal, test, seduce, expose, bargain, misdirect, or confess. If a line only tells the theme, dramatize or cut it.
7. Preserve knowledge states. A character cannot act on information they have not received unless the script marks how they know.
8. Preserve world rules and constraints scene-by-scene.
9. Use motifs with development: recurrence must change pressure, information, relationship, or meaning.
10. Estimate runtime from scene density and target. If architecture cannot fit, stop and send back rather than silently deleting approved beats.
11. Fill traceability: every architecture beat → scene(s); every immutable constraint → implementation; philosophy movement → scene embodiment.
12. Add unresolved issues honestly.

## Formatting Contract
Follow `support/screenplay-format.md`. The JSON screenplay must export deterministically to Markdown and Fountain via `scripts/story_lab_io.py`.

## Human Gate
Present the actual draft, scene count, runtime estimate, coverage status, strongest/weakest scenes, and unresolved issues. Checkpoint `awaiting_human`; END TURN. User may approve, revise scenes, or send back to architecture.

## Artifact
Produce `screenplay_draft` v2.0.
