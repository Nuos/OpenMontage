# Dialogue Analysis Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `dialogue_analysis` of `video-analysis-assets`.
Its purpose is: 生成时码化台词、说话人、语气、潜台词与叙事功能分析，并抽取经典台词候选。

## Prerequisites

| Resource | Requirement |
|---|---|
| `media_inventory` | Must exist or be explicitly marked unavailable |
| `transcriber` | Must exist or be explicitly marked unavailable |
| `transcript_fetcher` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/dialogue-analysis.prompt.md` |

## Inputs

media_inventory、audio_music_analysis

## Produces

`dialogue_analysis`

## Tools

| Tool | Role |
|---|---|
| `transcriber` | required/planned |
| `transcript_fetcher` | optional/fallback |
| `azure_stt` | optional/fallback |
| `dashscope_asr` | optional/fallback |
| `subtitle_gen` | optional/fallback |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Layer 3 Skills

- `video-analyzer` (转写与分析模板，ClawHub @minilozio)：yt-dlp 快速字幕 → whisper-cpp 兜底的两层策略；TL;DR + Key Moments + Actionable Insights 输出模板，用于经典台词候选与剧情要点摘录。脚本仅作参考，产物以 `dialogue_analysis` 契约为准。

## Process

1. 优先使用嵌入/平台字幕；ASR 作为补充或校正来源。
2. 统一标点、数字、专名与多语言片段；保留 raw_text 和 normalized_text。
3. 进行 speaker diarization；将 speaker_id 与 visual character_cluster_id 对齐。
4. 逐段分析言语行为：陈述、命令、询问、威胁、讽刺、沉默等。
5. 标记剧情功能：铺垫、冲突、转折、揭示、高潮、回收、主题表达。
6. 经典台词候选必须包含时间戳、上下文、说话人和选择理由。
7. 台词与字幕冲突时保留双版本并给出证据优先级。
8. 生成 dialogue.json、transcript.md、subtitles.srt。

## Prompt Contract

Read and apply `prompts/dialogue-analysis.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G4 台词准确性

### Acceptance checklist

- [ ] 抽检 WER/CER 或人工抽检达到项目阈值；专名错误已单列。
- [ ] 每条台词有 start/end、speaker_id、text 和 confidence。
- [ ] 关键台词与画面人物对齐；无法对齐者标 unknown。
- [ ] 经典台词不脱离上下文摘录。

### Send-back rule

ASR 错误集中在某语言/人物时切换模型或增加词表；时间轴漂移返回 S1 重抽音频。

## Self-Evaluation

| Dimension | 1 | 3 | 5 |
|---|---|---|---|
| Evidence | Missing/untraceable | Partial references | Every conclusion traceable |
| Schema | Invalid | Valid with weak optional fields | Valid and complete |
| Coverage | Major gaps | Core content covered | Full declared scope covered |
| Uncertainty | Hidden guesses | Some labels | All uncertainty explicit |
| Reproducibility | No versions/params | Partial log | Full versions, params, hashes |

A stage may request PASS only when no dimension scores below 4 and all hard acceptance
criteria are satisfied.

## Submit

1. Validate `dialogue_analysis` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
