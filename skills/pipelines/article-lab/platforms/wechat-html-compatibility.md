# WeChat Official Account HTML Compatibility Skill

## Official API-level constraints and sources

Official entry: `https://developers.weixin.qq.com/doc/`. Draft endpoint documentation: `/doc/offiaccount/Draft_Box/Add_draft.html`.

Article Lab follows the currently verifiable contract: draft `content` accepts HTML; JavaScript is removed; external body-image URLs are filtered and body images should first use WeChat's article-image upload capability; covers reference permanent material through `thumb_media_id`. Platform contracts can change, so network submission must run a fresh preflight.

## Conservative engineering compatibility rules

- emit a body fragment, not a browser application;
- no `<script>`; do not depend on `<style>` and keep presentation styles inline;
- do not depend on CSS Grid, complex positioning, external fonts, or icon libraries;
- image `src` values must be WeChat-accepted uploaded URLs or be replaced before API submission;
- use emoji as Unicode text;
- these rules are production metadata and must never appear in article prose.
