# WeChat Table Layout Skill

## Goal
Tables must remain readable on narrow mobile screens and column widths must reflect actual content.

## Dynamic width algorithm
1. Column weight = header length × 1.4 + median effective cell length.
2. Normalize weights to percentages.
3. Clamp each column to 12–45%; two-column tables may allow one column up to 72%.
4. Redistribute overflow/underflow across remaining columns.
5. Write widths to both `width` attributes and inline `style`.
6. Use `word-break:break-word; overflow-wrap:anywhere; vertical-align:top;`.
7. When there are 5+ columns or cells are too long, prefer cards/split tables rather than crushing columns.

Never default to equal-width columns.
