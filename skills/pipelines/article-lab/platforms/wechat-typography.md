# WeChat Typography Skill

## Font sizes
- article units `>5000`: body 14px
- `<=5000`: body 15px
- section headings, Core Summary, Key Conclusions, and key navigation text: 15px
- omit image captions by default; when essential, use 12px

“Article units” = CJK characters + non-CJK words; HTML tags are excluded.

## Paragraphs
Natural body paragraphs: `text-indent:2em; line-height:1.85; margin:0 0 0.9em 0;`. Lists, table cells, headings, quotes, and summary cards are exempt from first-line indentation.

## Color
Keep body text at the default dark text color. Apply semantic emphasis classes to key words/concepts/conclusions: `concept` blue, `mechanism` green, `conclusion` orange-red, `risk` red. Never color whole body paragraphs at high saturation.

## Font family
Do not force a custom font family; use the platform default.
