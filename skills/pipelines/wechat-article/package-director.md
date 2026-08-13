# Package Director — WeChat

Use the deterministic `wechat_html_packager` tool.

## Required package
- `wechat_body_fragment.html`
- `draft_payload.template.json`
- `media_upload_manifest.json`
- `trace_map.json`
- `quality_report.md`
- `source_scope_report.md`
- `assets/cover_4_3.(png|jpg)`
- selected source snapshot
- optional local preview

## Hard checks
- body text <=14px
- all text <=15px
- body paragraphs text-indent:2em
- no script/style/link/iframe/form/input/button/canvas/video/audio
- no class/id/data-* or on*
- no hyperlink in final body
- only allowed CSS
- local images use assets/... path
- no process metadata
- dedup scan
- bundle hash generated

## Output
`wechat_publish_bundle`.
