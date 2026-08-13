# Story Bible Director — Story Lab v2

## Purpose
Translate the approved direction into stable creative constraints so later stages do not drift.

## Preconditions
`creative_proposal.approval.status` must equal `approved`. If not, stop: this is a gate violation.

## Procedure
1. Copy `canonical_direction_summary` as the creative source of truth; do not reinterpret it silently.
2. Write one logline and one thematic question. The thematic question is not an answer the script must preach.
3. Design characters by dramatic function. For each: desire (what they pursue), need (what change may be required), contradiction, agency rule, arc, and relationships.
4. Define opposition as person/system/environment/self/metaphysical/mixed. Specify its pressure mechanism and escalation rule.
5. Define world rules only when they generate decisions/consequences. Every rule must state dramatic consequence and violation consequence.
6. If philosophy applies, encode it as `embodied_mechanics`: repetition, information asymmetry, constrained choice, spatial hierarchy, object transformation, system feedback, identity discontinuity, etc. Add `forbidden_shortcuts` such as explanatory monologues that replace dramatization.
7. Build motif system separately for visual, sound, object, and space. A motif should change function or context rather than repeat decoratively.
8. Lock tone contract: genre, tone, do, avoid.
9. Define escalation rules and ending promise. The ending promise is a contract for architecture, not exact scene prose.
10. Build constraint ledger from intake + approved proposal. Every immutable/new approved constraint needs a stable ID and implementation note.
11. Record assumptions and any deviation from proposal. A deviation with `user_visibility=false` is a reviewer failure.

## Quality Tests
- Can a writer make scene decisions from the bible without guessing the protagonist's engine?
- Does every world rule create pressure rather than trivia?
- Does philosophical meaning survive if philosophical vocabulary is removed?
- Does the ending promise answer the central dramatic mechanism rather than merely explain the theme?

## Artifact
Produce `story_bible` v2.0.
