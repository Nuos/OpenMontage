# WeChat Publish Director

## When to Use

Handle the final four stages of `wechat-article`:
`draft_upload`, `publish_preview`, `publish_commit`, `publish_verify`.

Use `wechat_official_account` for all network operations.

## Secret rule

Never emit/store:
- WECHAT_APP_SECRET
- access_token

Only keep an AppID fingerprint where account identity must be audited.

## Stage: draft_upload

1. Verify `article_final_review` completed and approved.
2. Verify bundle hash.
3. Tool action `preflight`.
4. Upload inline images; rewrite local `assets/...` image src to WeChat CDN URLs.
5. Upload cover and obtain `thumb_media_id`.
6. Add/update private draft.
7. Record draft media_id and hashes.
8. Redaction scan.

Output: `wechat_draft_record`.

## Stage: publish_preview

Present exactly:
- account alias + AppID fingerprint
- title/author/digest
- cover
- draft media_id
- bundle hash
- draft body hash
- platform capability status

Compute `approval_fingerprint`.

Write awaiting_human checkpoint and END TURN.

Output: `wechat_publish_preview`.

## Stage: publish_commit

Before any public API call:

1. Read `checkpoint_publish_preview.json`.
2. Require status=`completed`.
3. Require human_approved=`true`.
4. Recompute approval fingerprint.
5. Recompute bundle/draft hash.
6. If any mismatch: BLOCK as stale approval.
7. Call `publish_submit`.
8. Save publish_id.

Output: `wechat_publish_receipt`.

## Stage: publish_verify

Poll publish status with bounded retries.
If still pending, checkpoint `in_progress` and allow future resume.
When terminal, save article ID/URL if returned and compare final metadata.

Output: `wechat_publish_report`.
