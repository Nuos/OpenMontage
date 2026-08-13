# Executive Editor — WeChat Article Pipeline

## When to Use

Orchestrate the `wechat-article` pipeline end-to-end. You are stateful; Stage Directors are stateless workers.

## Stage Order

```text
intake → topic → research → proposal → outline → draft → fact_check
→ edit → visuals → package → final_review → draft_upload
→ publish_preview → publish_commit → publish_verify
```

## Core State

Maintain:

```text
pipeline_type
project_id
current_stage
artifacts
revision_counts
send_back_counts
hard_blockers
bundle_hash
draft_media_id
approval_fingerprint
publish_id
```

Never store AppSecret or access token.

## Protocol

For every Stage:

1. write `in_progress` checkpoint;
2. load required artifacts;
3. load stage director;
4. execute;
5. run schema validation;
6. run reviewer using manifest `review_focus` and `success_criteria`;
7. run cross-stage invariants;
8. revise/send-back if required;
9. checkpoint;
10. if human-gated: write `awaiting_human`, present artifact summary, END TURN;
11. only after approval write `completed` with `human_approved=true`.

## Hard-block rule

Never convert fact/source/privacy/copyright/credential/publication-approval critical issues into PASS_WITH_WARNINGS.

## Cross-stage invariants

- topic selected by user == proposal topic.
- proposal central judgment is represented in outline.
- outline modules are represented exactly once in draft.
- fact_check corrections are applied in editorial_article.
- package body derives from editorial_article, not an older draft.
- bundle hash shown at final_review == bundle hash uploaded.
- draft hash shown at publish_preview == hash submitted.
- publish_commit must validate the approved predecessor checkpoint.
