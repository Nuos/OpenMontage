# Article Checkpoint Protocol

- Write `in_progress` on stage entry; after review write `completed` or `awaiting_human`.
- When `human_approval_default:true`, stop execution and wait for explicit user approval.
- Persist artifact refs, review, event-log location, content hashes, version, and history-check status.
- On resume, load the latest checkpoint and partial progress; do not repeat completed research from scratch.
- Archive superseded versions instead of destructively overwriting them.
