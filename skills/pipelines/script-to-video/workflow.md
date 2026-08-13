# Script-to-Video Workflow Contract

This pipeline compiles a user-supplied base script into a complete short video while preserving the script's protected meaning and enforcing deterministic production gates.

## Binding phase map

| Guide phase | OpenMontage stage | Required outcome |
|---|---|---|
| 00 | idea | Current provider documentation snapshot and delta |
| 01 | idea | Complete brief, delivery contract, risk and budget limits |
| 02 | script | L0 theme, L1 motifs, L2 scene functions, protected semantics |
| 03-07 | scene_plan | Shot contracts, reference roles, semantic readiness, per-shot provider routing, compiled prompts |
| 08-10 | assets | K1/K2/K3 where required, Gate 01 PASS, payload hashes, async task history, downloaded assets |
| 11-14 | edit | Gate 02 and Gate 03 reports, minimal patches, defect and semantic regression |
| 15 | compose/publish | Gate-passed versions only, final review, render and traceable archive |

## Non-negotiable rules

1. A checked todo is not a pass. Every phase must meet its Exit Criteria.
2. Status values are `NOT_STARTED`, `IN_PROGRESS`, `BLOCKED`, `READY`, `PASS`, `FAIL`, and `WAIVED`. Only P2 may be explicitly waived by a human.
3. A gate passes only with `P0=0`, `P1=0`, and `P2<=2`. P2 cannot be on a face, hand, core prop, subtitle area, or narrative focal point.
4. Semantic anchoring is pre-generation prevention. Gate review is post-generation verification. Prompt optimization consumes a gate report; none substitutes for another.
5. Missing hard facts produce `BLOCKED`; the agent must not invent them.
6. Each shot has one main action, one main camera move, and at most two secondary environmental motions. Split overloaded shots.
7. Every reference declares a role, priority, and inheritance boundary. Never mix references without roles.
8. Gate 01 must pass before video submission. Gate 02 must pass before formal editing. Gate 03 must pass before locking adjacent shots.
9. Gate reviewers report visible facts and do not lower thresholds. Optimizers issue minimal diffs and do not change L0-L2 protected semantics.
10. All outputs remain traceable to provider, model, prompt version/hash, references, payload/hash, seed, task/video IDs, gate reports, patches, and regression results.

## Provider policy

- Use `video_selector` so any configured and registered video provider can participate.
- A user preference such as `agnes-ai` is binding when that provider is available and suitable. Announce and obtain approval before any provider or model-family switch.
- An arbitrary API key is usable only when OpenMontage has a registered provider tool for its API contract. Never pretend one provider's payload is portable to an unrelated API.
- For Agnes, read `.agents/skills/agnes-ai-stable-i2v/SKILL.md` immediately before use and verify the official documentation during Phase 00.
- Secrets live only in environment variables or ignored secret stores. Never write keys into artifacts, prompts, logs, HTML, or exported bundles.

## Required run files

Store these below `projects/<project-id>/`:

```text
artifacts/generation_workflow.json
artifacts/semantic_readiness_report.json
artifacts/shot_contracts.json
artifacts/gate_review.json
artifacts/prompt_patch.json
prompts/
payloads/
assets/images/
assets/video/
assets/audio/
renders/final.mp4
generation_manifest.json
```

Each stage director adds its phase result to `generation_workflow.phases`; prior phase entries are append-only audit history.
