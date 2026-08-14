# Publication-history duplicate check and differentiation Director

> Note: code identifiers, YAML/JSON fields, Artifact IDs, Stage IDs, and status enums are machine interfaces and therefore remain ASCII/English. Human-facing prose in this edition is English.

## Objective

This stage owns **Publication-history duplicate check and differentiation** and must not take over responsibilities assigned to later stages. Its canonical output is `publication_history_check`.

## Input contract

1. Load all `required_artifacts_in` declared by the manifest.
2. Load hard requirements and prohibitions from `article_intake` when available.
3. Load `genre_profile` when available; genre rules override generic editorial habits.
4. If WeChat Official Account is a target, load the relevant `platforms/wechat-*` skills.
5. Never treat agent memory as a substitute for an artifact.

## Todo

1. Emit a `stage_start` observable event.
2. Validate required upstream artifacts.
3. Perform only this stage's responsibility.
4. Record major decisions in `article_decision_log` or the canonical artifact.
5. Run `article-process-firewall` so production rules never leak into the publishable article.
6. Self-review against manifest `review_focus` and `success_criteria`.
7. Run `article-stage-gateway`.
8. After PASS, checkpoint; if human approval is required, stop at `awaiting_human`.
9. Emit `stage_complete` or `stage_blocked`.

## Revision policy

- At most three revisions after the initial review.
- Each revision must address concrete findings; no aimless full rewrite.
- Non-blocking quality issues may become `PASS_WITH_NONCOMPLIANCE` after three revisions and must remain visible in final review.
- Schema failure, missing required inputs, unsupported critical facts, violation of explicit user prohibitions, or production-metadata leakage are hard blockers and may not be force-passed.

## Output

- `publication_history_check`
- updated `article_decision_log` when applicable
- stage events
- checkpoint/review records

## Publication-history gate

Default history root is `~/Documents/wechat-final-publish/`. Prefer structured `index.jsonl`; import `PUBLISH_LOG.md` when needed.

Risk levels:
- `<0.62`: `DISTINCT`
- `0.62–0.81`: `SAME_TOPIC_NEW_ANGLE_REQUIRED`
- `>=0.82`: `NEAR_DUPLICATE_BLOCK`

A same-topic revision must change at least two substantive axes: core question, central thesis, time window, primary sources, audience, structure, case set, or visual narrative. Title/layout-only V2/V3 changes do not count as a new angle.
