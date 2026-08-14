# Article Extension Protocol

Extensions must not directly rewrite the core pipeline:
- `genre_provider` for new genres
- `platform_adapter` for Zhihu/blog/PDF/etc.
- `cover_provider` for local libraries or exported WeChat material indexes
- `history_backend` for Markdown/JSONL/database storage
- `source_policy_extension` for domain evidence rules

Declare extensions in `extensions/providers/*.json` with `id/version/capability/hooks/config_schema`. Hooks run only at explicit event points; failures must be observable and non-destructive by default.
