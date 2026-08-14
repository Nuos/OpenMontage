# Platform adaptation and HTML rendering Director

> Note: code identifiers, YAML/JSON fields, Artifact IDs, Stage IDs, and status enums are machine interfaces and therefore remain ASCII/English. Human-facing prose in this edition is English.

## Objective

This stage owns **Platform adaptation and HTML rendering** and must not take over responsibilities assigned to later stages. Its canonical output is `publication_artifact`.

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

- `publication_artifact`
- updated `article_decision_log` when applicable
- stage events
- checkpoint/review records

## Required WeChat HTML behavior

When the target is WeChat Official Account:

- use `wechat_html_renderer`;
- emit a paste/API-ready body fragment with no JavaScript dependency;
- keep presentation styles inline;
- body paragraphs use `text-indent:2em`;
- body font is 14px when article units are >5000, otherwise 15px; exactly 5000 uses 15px;
- section headings, Core Summary, and Key Conclusions use 15px;
- image captions are omitted by default; when essential, use 12px;
- apply semantic colors to key concepts/keywords/conclusions, never entire body blocks;
- tables use content-weighted dynamic column widths and must not overflow narrow screens;
- flows/timelines select horizontal / vertical / u_left / u_right based on node count and label length;
- Unicode emoji are safe; do not depend on external icon fonts;
- emit `wechat_render_report` and validate `no_script`, `inline_style_only`, `paragraph_indent`, `font_size_rule`, `table_width_rule`, and `metadata_firewall`.
