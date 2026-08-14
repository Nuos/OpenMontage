# WeChat Publication Adapter Skill

Inputs: `editorial_article`, `article_visual_plan`, `publication_history_check`.

Outputs: HTML, metadata JSON, resource manifest, `wechat_render_report`, and `publication_artifact`.

## Required checks
- front order: Core Summary → Key Conclusions → Section Navigation
- font-size threshold
- natural-paragraph indentation
- semantic color emphasis exists but is restrained
- dynamic table widths
- flow/timeline layout fits node length
- no script/style dependency
- no production-rule leakage
- cover source resolved or explicitly held at human gate
- body image URLs prepared for WeChat-accepted sources

This skill creates compatible content but does not auto-publish publicly. Network draft submission/publication is a separate side effect requiring explicit authorization.
