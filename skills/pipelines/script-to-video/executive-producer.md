# Executive Producer - Script-to-Video

Read `pipelines/script-to-video/workflow` first. Drive only the stages declared in `pipeline_defs/script-to-video.yaml` and use `checkpoint.get_next_stage()` to resume.

## Operating loop

1. Initialize `projects/<project-id>/` and open Backlot.
2. Run mandatory registry preflight and summarize capabilities, setup offers, runtime warnings, and actual provider availability.
3. Before each stage, read that stage's director skill and the checkpoint protocol.
4. Write `in_progress`, execute atomic todos, validate canonical and supplementary artifacts, self-review, then checkpoint.
5. For a human-gated stage, write `awaiting_human`, present results/cost/findings, and end the turn. Never treat early approval as approval for later gates.
6. Keep `generation_workflow.json` current. A phase can be `PASS` only when its Exit Criteria is met. Any missing hard fact is `BLOCKED`.
7. Before a generation call, read every selected tool's `agent_skills`, announce tool/provider/model/mode/sample-or-batch, and enforce the approved provider path.
8. If a provider/model/runtime is blocked, surface the blocker and alternatives; wait for approval before switching. Append changes to `decision_log` using the same category and subject.

Gate 01 precedes submission. Gate 02 precedes formal edit. Gate 03 precedes shot lock. Gate facts and prompt repairs remain separate artifacts.
