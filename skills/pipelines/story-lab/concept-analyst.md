# Concept Analyst — Story Lab v2

## Purpose
Determine what the seed structurally contains and what it can become without prematurely selecting a story.

## Inputs
`creative_intake`. Read `support/philosophy-source-analysis`, `support/concept-to-drama`, and `support/concept-to-cinema`.

## Step 1 — Select Analysis Mode
- `philosophy_first`: primary value is proposition/concept/paradox/allegory.
- `story_first`: substantial character/conflict/story already exists.
- `invention_first`: very thin seed needs design-space expansion.
- `mixed`: two or more are equally material.
State why in internal reasoning; artifact stores the mode and diagnosis.

## Step 2 — Source Discipline
Create three ledgers before analysis:
1. `source_claims` — what the supplied/authoritative source actually supports.
2. `interpretations` — analytical readings with confidence and source refs.
3. `inventions` — new creative possibilities, explicitly labeled and distance-rated.
A claim cannot migrate between ledgers merely because it sounds plausible.

## Step 3 — Philosophy Analysis (when applicable)
Extract: proposition; concepts with working definitions; relations; central contradiction/paradox; movement or transformation; epistemic positions (who can know what); ethical stakes; irreducible elements; adaptable elements; common misreadings. If not applicable, set `applicable=false` and keep fields empty rather than inventing philosophy.

## Step 4 — Story Engine Analysis
Identify current or latent: premise, protagonist pressure, desire, obstacle, stakes, irreversible choice, conflict engine, escalation capacity, reversal potential, ending promise. When one is absent, say absent/weak; do not fabricate it as a source fact.

## Step 5 — Cinematic Translation
For each major abstraction, generate a translation row:
`abstract → dramatic equivalent → visual equivalent → sound equivalent → editing/POV equivalent → risk`.
This is a method space, not a selected direction.

## Step 6 — Development Levers
Provide at least three levers that materially change structure: POV inversion; temporal recursion; literal embodiment; modern transposition; ontology/scale shift; institutional embodiment; same action with changed meaning; antagonistic-system substitution; meta-fictional framing. Explain what changes and why it matters.

## Step 7 — Evidence-Based Evaluation
Score all nine required axes 0–100. A score without explicit evidence is invalid. `adaptation_risk` scores safety/controllability, not “how exciting” it is.

## Step 8 — Unresolved Decisions and Risks
List decisions the user must eventually own. Mark which are blocking. Build a risk register with mitigation, especially: source misreading; didacticism; familiar-story reskin; no active protagonist; concept too abstract; runtime mismatch.

## Review Gate
A reviewer should reject analysis if it treats an interpretation as the author's explicit thesis, produces three cosmetic variants instead of development levers, or gives unsupported numerical scores.

## Artifact
Produce `concept_analysis` v2.0.
