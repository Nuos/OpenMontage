# Publish Director - Script-to-Video

Package the approved final render and its traceability record. Include the video, metadata, captions, thumbnail concept where required, provider/model names, prompt and payload hashes, reference manifest, task/video IDs, Gate reports, prompt patches, regression results, rights notes and generation manifest.

Before export, scan for API keys, authorization headers, bearer tokens and sensitive provider response values. Secrets must never enter the bundle. Confirm the published video hash matches the approved render.

This stage requires human approval. Write `awaiting_human`, present the bundle summary and final cost, and end the turn. Publish or mark completed only after explicit approval.
