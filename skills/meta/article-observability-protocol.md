# Article Observability Protocol

Log behavior, not private reasoning. Events go to `projects/<id>/events/article_events.jsonl`.

Allowed fields: timestamp, project_id, stage, event_type, status, artifact_ref, hash, duration_ms, warning_count, revision_round, tool_name, history_risk, renderer_profile, package_version.

Never log chain-of-thought, full prompts, access tokens, cookies, API keys, or unredacted personal data.

Standard events: `pipeline_start`, `stage_start`, `artifact_written`, `gateway_result`, `revision`, `history_check`, `render_complete`, `stage_complete`, `pipeline_complete`.
