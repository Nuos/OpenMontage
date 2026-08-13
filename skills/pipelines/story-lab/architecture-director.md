# Architecture Director — Story Lab v2

## Purpose
Design causality, escalation, reversals, climax, and ending before full scenes are written.

## Inputs
Approved `creative_proposal` + `story_bible`. Use `dramaturgy-review` and `continuity-traceability`.

## Procedure
1. Choose structure model appropriate to runtime: compressed short-form, three-act, sequence, five-part, recursive/loop, parallel, or custom. Do not force a feature template onto a 5-minute short.
2. Define one central dramatic question answerable by events, not an essay question.
3. Set target runtime and an initial scene budget.
4. Build beat sequence. Every beat must contain objective, obstacle, action, turn, consequence and explicit state changes. “They discuss X” is not sufficient action.
5. Link beats with causality edges: B follows A **because**, not merely “and then.”
6. Create escalation by increasing cost, narrowing options, changing knowledge, shifting power, damaging relationships, or changing world rules.
7. Place reversals where prior assumptions become unusable.
8. Design climax as a costly choice/action that resolves the dramatic question. Avoid deus ex machina unless the approved concept explicitly depends on it.
9. Design ending as state change + image/action + meaning change. For philosophical stories, the same action may recur with changed meaning.
10. Map constraint IDs, world-rule IDs, and character IDs into coverage.
11. Estimate duration per beat and reconcile total with target runtime. If over budget by >15%, restructure now rather than assuming editing will fix it.

## Reviewer Tests
- Delete any beat: if nothing downstream changes, it is likely non-causal.
- For every beat ask “what becomes harder or newly possible?”
- Verify the protagonist or focal agent makes consequential choices.
- Verify philosophy appears as pressures/choices/changes, not just thematic labels.
- Verify the climax pays off setup mechanisms established earlier.

## Human Gate
Present structure model, beat chain, causal logic, reversals, climax, ending, runtime allocation, and important deviations. Checkpoint `awaiting_human` and END TURN. No screenplay before approval.

## Artifact
Produce `story_architecture` v2.0.
