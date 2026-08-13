# Delivery Director — Story Lab v2

## Purpose
Create a **real delivery package**, not merely a list of files that should exist.

## Preconditions
Final QA gate is completed. If QA verdict is `blocked`, delivery final_status must remain blocked and a ready package must not be claimed.

## Procedure
1. Read final screenplay, story bible, architecture, QA, proposal, and optional intake/analysis/rewrite artifacts.
2. Use `support/delivery-packager.md`.
3. Run the installed packager:
   `python scripts/package_story_lab.py --project-dir projects/<project_id>`
4. Verify the command returns a package root, ZIP path, SHA-256, and file count.
5. Independently confirm every exported file exists, compute byte sizes/checksums, and compare with runtime manifest.
6. Build `delivery_manifest` with actual paths/hashes—not planned paths.
7. Include exports:
   - `screenplay_final.json`
   - `screenplay_final.md`
   - `screenplay_final.fountain`
   - story bible JSON
   - architecture JSON
   - QA JSON
   - `HANDOFF.md`
   - `INDEX.md`
8. Handoff must state character anchors, world rules, visual motifs, sound motifs, hero moments, special-production scenes, and unresolved optional choices.
9. Provenance must carry source summary, approved direction, and approval evidence so downstream work does not reinterpret the project.
10. Set integrity flags only after checks pass.

## Failure Rules
Missing ZIP, checksum mismatch, missing Fountain/Markdown, absent QA, or blocked QA presented as ready = critical failure. Re-run packaging or send back; do not manually type a successful manifest.

## Human Gate
Show actual package path, checksum, inventory, QA verdict, and unresolved issues. Checkpoint `awaiting_human`; END TURN.

## Artifact
Produce `delivery_manifest` v2.0 only after actual package generation.
