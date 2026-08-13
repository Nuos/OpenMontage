# Delivery Package Prompt

Build a release package without altering approved content.

Check:
- JSON Schema validation for every artifact;
- file existence, non-zero size and SHA-256;
- relative links from index.html;
- model/tool version and parameter logs;
- checkpoint, review, decision and cost history;
- known limitations, unresolved evidence and rerun commands;
- secret scan and privacy-path redaction.

Return `release_status` as:
- `pass`
- `pass_with_known_limits`
- `block`

Raw source video is excluded from the ZIP by default; retain a fingerprint and controlled
reference unless the user explicitly requests inclusion and has permission.
