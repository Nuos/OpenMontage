# Proposal Director — Story Lab v2

## Purpose
This is the mandatory **consultation-before-creation gate**. It converts analysis into a user-visible decision packet. It does not write the story yet.

## Inputs
`creative_intake` + `concept_analysis`.

## Step 1 — Determine Consultation Mode
If any unresolved blocking gap makes concrete directions unsafe, choose `clarification_required`. Otherwise choose `proposal_ready`.

### clarification_required
- `directions=[]` by schema.
- Still provide at least one **method suggestion** explaining possible treatment at a high level.
- Show what you understand, what is missing, why it matters, and exactly what the user needs to supply/choose.
- Do not invent character, ending, setting, or source content merely to satisfy a “three concepts” ritual.

### proposal_ready
Create at least three genuinely different directions. Diversity must change at least two of: POV, protagonist role, conflict engine, setting/ontology, temporal structure, ending logic, relation to source. Different color palettes are not different concepts.

## Step 2 — User-Facing Diagnosis
Explain concisely what the seed is doing structurally: central tension, latent dramatic engine, philosophical mechanism if any, and the biggest risk. Avoid praise/filler.

## Step 3 — Boundary Report
Separate:
- invariant elements — should remain;
- safe-to-change elements — may be transformed without breaking the chosen fidelity contract;
- missing information — blocking/recommended/optional.

## Step 4 — Methods
List methods before directions: literal embodiment, structural transposition, POV inversion, recursive time, system-as-antagonist, scale shift, meta-fiction, etc. For each: fit and limitation.

## Step 5 — Direction Design (proposal-ready only)
Each direction must include all schema fields and answer: what is transformed; who acts; what opposes them; why conflict repeats/escalates; POV; ontology; time; ending logic; tone; dramatic mechanism; cinematic mechanism; advantages/tradeoffs; fidelity/originality risk; feasibility.

## Step 6 — Recommendation
Recommend one direction only when proposal-ready. Tie the recommendation to the user's constraints and the analysis evidence. In clarification mode, recommendation.direction_id must be null.

## Step 7 — Exact User Decisions
Ask only decisions that materially change downstream work. Give defaults for non-blocking items. Do not re-ask supplied information.

## Step 8 — Approval Lifecycle
Initial artifact: `approval.status=pending`. Write checkpoint `awaiting_human`, present the packet, END TURN.
On reply:
- clarification answer changes source/constraints → update intake and rerun analysis if meaning materially changes;
- revision request → revise proposal and re-gate;
- approval → update the proposal artifact before completion:
  - status=`approved`;
  - selection_mode single/mixed/custom;
  - selected_direction_ids;
  - canonical_direction_summary (this becomes downstream truth);
  - user_modifications;
  - new_constraints with IDs;
  - defaults accepted/rejected;
  - verbatim/faithful `approval_evidence` summary.
Then validate schema, checkpoint completed with `human_approved=true`, and only then advance.

## Hard Prohibitions
Before approval: no canonical beat sheet, story bible, scene list, dialogue sample, or screenplay prose. A tiny illustrative fragment may appear only if unavoidable and clearly labeled non-canonical.

## Artifact
Produce `creative_proposal` v2.0.

