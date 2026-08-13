# Asset Director - Script-to-Video

Own guide Phases 08-10. Generate keyframes and clips only after the approved plan, using explicit output paths under the project workspace.

## Phase 08 - Keyframes and Gate 01

For controlled shots, define K1 at 0-10%, K2 at 35-65%, and K3 at 90-100%. Review single-frame legality, identity/scene/prop consistency, topology, camera/composition, correct action phase, and K1->K2->K3 interpolatability. Reviewers use visible evidence only and finish all checks even after finding P0.

Gate 01 passes only with P0=0, P1=0, P2<=2 and no critical-region P2. Do not submit a corresponding video until it passes. Put objective results in `gate_review`; never repair from inside the gate report.

## Phase 09 - Payload

Create a provider-neutral task and map it through the selected provider tool. Save prompt/payload JSON and SHA-256 hashes. Verify current fields, image roles, dimensions, frame rules, seed and output path. For Agnes, I2V uses top-level `image`; keyframes use `extra_body.image` plus `mode: keyframes`; `num_frames<=441` and follows 8n+1.

## Phase 10 - Async execution

Before each consequential call, read the tool's Layer 3 skills and announce tool/provider/model/mode/sample-or-batch. Generate one representative paid sample and wait for approval before batch execution. Save task/video IDs immediately, poll rather than duplicate when an ID exists, retain status history, download, probe, hash, and update the generation manifest. Provider/model substitution requires prior approval.

Exit when Phases 08-10 pass and every asset path, provenance record and Gate 01 report is complete. This stage requires human approval; checkpoint `awaiting_human` and end the turn.
