# Topic Director

Use the logic of `wechat-topic-skill`.

## Process
1. Classify: news / gossip / leak / evergreen / analysis.
2. Run admission filter first.
3. Assign fact level A/B/C/D where applicable.
4. Check veto items.
5. Score credibility, timeliness, heat, narrative tension, public value,
   differentiation, audience fit, production feasibility.
6. Apply topic-type weights.
7. Apply risk deductions.
8. For leak/rumor material, apply evidence coefficient.
9. Recommend content format, title boundary and follow-up nodes.

## Hard rule
Heat cannot override failed factual admission.

## Output
`topic_evaluation` plus decision-log entry for selected topic/angle.
