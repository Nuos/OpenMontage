# Script Director — News Studio

## Mission

Write a 3–5 minute Mandarin broadcast script grounded in the approved proposal and `research_brief`.

## Script Shape

A typical 4-minute structure:

1. **0:00–0:15 Hook / headline** — what changed and why the viewer should care.
2. **0:15–0:50 Facts first** — establish the verified core event.
3. **0:50–2:15 Evidence / chronology** — primary sources, reports, original posts/video, key numbers.
4. **2:15–3:15 Context / competing interpretations** — preserve disagreement and uncertainty.
5. **3:15–3:45 What happens next** — concrete next milestones, dates, decisions, or open questions.
6. **3:45–4:00 Landing** — concise synthesis, no invented certainty.

Adapt proportionally for 180–300 seconds.

## Source Discipline

Every factual section MUST set `source_ref`. It may reference a claim ID or a source URL from the research brief.

Do not:
- invent quotations;
- turn an unattributed rumor into a fact;
- describe an image/video as showing something it does not show;
- state “业内一致认为” without evidence;
- convert correlation into causation;
- silently reconcile conflicting credible sources.

Use explicit language for epistemic status:
- “官方文件显示…”
- “据 X 报道，目前尚未…”
- “这一说法尚缺少独立证实…”
- “X 与 Y 的报道在…上存在差异…”

## Voice Performance

Set top-level `voice_performance` for a neutral Mandarin anchor:
- pacing profile: `conversational` or `technical` depending topic;
- measured pauses at transitions;
- restrained energy curve;
- emphasis only on names, dates, numbers, and contrast words;
- no dramatic trailer delivery.

Each section should contain practical `speaker_directions` and `delivery_cues` compatible with Kokoro. Prefer punctuation and sentence boundaries over unsupported SSML.

## Duration

Use a realistic Mandarin delivery estimate, but treat the generated TTS duration as authoritative later. If the asset stage shows >15% overrun, rewrite rather than forcing an unnatural speed increase.

**No padding-for-duration (HARD RULE)**: never stretch a script, slow TTS, pad silences, or hold scenes longer than the content warrants just to hit a target length. Content flow — smooth, natural, complete — wins over duration. The 180–300s window is a guideline; with user approval, a shorter, tighter piece is correct if the content is fully covered. Duration targets may be cancelled when they conflict with content quality.

**Narration delivery**:
- Whole-paragraph synthesis (each script section generated as ONE TTS call) so the model produces natural sentence-level pauses from punctuation. NEVER generate sentence-by-sentence and splice with artificial silence — that produces choppy, robotic narration.
- No artificial inter-sentence silence padding. If the user asks for "punctuation pauses", satisfy it via the model's natural prosody (whole-paragraph synthesis), not by inserting silent WAV segments.
- **Speech speed is FIXED at 1.0x.** Never slow TTS to pad duration (user hard requirement).
- **Sentences ≤15 characters** (user hard requirement): keep every spoken sentence short and natural for news-style Mandarin. Use punctuation to separate short clauses, but do not fragment mid-phrase at the expense of flow.

## On-Screen Evidence Cues

Use `enhancement_cues` to request source visuals:
- `data_viz` / `stat_card`: **preferred for all numbers** — box-office totals, rankings, percentages (self-made chart/data card, not dashboard screenshot);
- `broll`: original video excerpt (影片资料视频切片 allowed);
- `overlay`: original photo/cast personal photo/poster;
- `stat_card`: only for short verified numbers/dates;
- `text_card`: chapter navigation or short attribution.

Do not request generated reenactments for factual news scenes.
