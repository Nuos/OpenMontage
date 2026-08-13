# Support Skill — Screenplay Format

Story Lab stores screenplay as an **ordered block stream** so action and dialogue interleave correctly.

## Scene
Every scene has slugline, beat refs, characters, objective, conflict pressure, turn, consequence, knowledge-state changes, constraint refs, and `blocks`.

## Block Types
- `action`: filmable prose in present tense.
- `dialogue`: character, optional parenthetical, spoken text.
- `sound`: narratively material sound.
- `silence`: meaningful absence with dramatic function.
- `super`: on-screen text.
- `insert`: close content insert when story-critical.
- `transition`: rare explicit transition.
- `shot`: camera instruction only when essential.

## Writing Discipline
Do not store all scene action in one field and dialogue in a detached array. Preserve exact order. Avoid novelistic internal thoughts unless made observable or explicitly voiceover (if supported by user direction).

## Export
`scripts/story_lab_io.py` deterministically exports final JSON to Markdown and Fountain. Fountain is a compatibility export, not a claim of perfect Final Draft pagination.
