# Publish Director — News Studio

## Mission

Prepare the approved final video for distribution using the existing OpenMontage export/publish pattern. This stage packages; it does not silently upload.

## Inputs

- `render_report`
- `final_review`
- `asset_manifest`
- optional `research_brief` and `proposal_packet`

## Precondition

Abort the publish stage if `final_review` contains an unresolved critical in factual accuracy, provenance, misleading visual implication, or rights review.

## Metadata

Prepare platform-specific:
- title/headline;
- short description/dek;
- chapter markers where useful;
- tags/hashtags;
- thumbnail concept based on a real source image or neutral newsroom graphic, not a fabricated event depiction;
- short source note where platform format permits.

Avoid claims stronger than the script/research supports.

## Export Bundle

Use `export_bundle` for the canonical video/metadata package. Then place or copy News Studio audit sidecars under the project export directory, for example:

```text
exports/<project>/
  video/output.mp4
  metadata/metadata.json
  metadata/description.txt
  metadata/chapters.txt
  thumbnails/concept.json
  sources/source_ledger.json
  sources/rights_review.json
  sources/research_sources.json
```

If `export_bundle` does not natively copy these extra sidecars, copy them deterministically after the canonical bundle is created; do not modify the schema-valid `publish_log` with undeclared fields.

## Gate

This stage requires human approval. Present:
- final output path;
- headline/description/thumbnail concept;
- factual/provenance final status;
- rights review summary;
- export directory.

Checkpoint `awaiting_human` and stop. A later platform upload/schedule action is separate from this export gate.
