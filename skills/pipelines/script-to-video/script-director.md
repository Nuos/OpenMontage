# Script Director - Script-to-Video

Own guide Phase 02. Convert the approved base script into a timed production script without changing its meaning.

Create and lock:

- L0 theme;
- L1 motifs and core symbols;
- core conflict, viewpoint, and causal chain;
- beginning, development, turn, and result;
- L2 function and start/end state for every scene;
- character motivations, forbidden early events, and prohibited semantic substitutions.

Store these as semantic protected fields referenced by `generation_workflow`. L0-L2 are immutable after approval. L3 events may be split or reduced only; they cannot be reinterpreted. L4 visual execution remains adjustable.

Time narration/dialogue and mark pauses, emphasis, subtitles, music and sound cues. Ensure duration matches the brief. Preserve supplied wording where it is identity-bearing; make necessary timing edits explicit.

Exit when the script is schema-valid, timing is feasible, protected semantics are complete, and the agent can state what each scene means and what must never change. This stage requires human approval; checkpoint `awaiting_human` and end the turn.
