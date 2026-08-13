# Fusion Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `multimodal_fusion` of `video-analysis-assets`.
Its purpose is: 把镜头、人物、动作、台词、音乐和剧情事件绑定到统一时间轴，形成后续报告与资产抽取的唯一事实层。

## Prerequisites

| Resource | Requirement |
|---|---|
| `visual_analysis` | Must exist or be explicitly marked unavailable |
| `audio_music_analysis` | Must exist or be explicitly marked unavailable |
| `dialogue_analysis` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/fusion.prompt.md` |

## Inputs

visual_analysis、audio_music_analysis、dialogue_analysis

## Produces

`multimodal_timeline`

## Tools

| Tool | Role |
|---|---|
| `multimodal_timeline_builder` | required/planned |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Process

1. 统一 timebase、fps、毫秒精度与 scene_id。
2. 为每个场景合并视觉、台词、音乐、音效和剧情功能。
3. 构建 character↔speaker、scene↔location、beat↔music 的关系。
4. 识别 hook、setup、escalation、turn、climax、resolution 等叙事节拍。
5. 对冲突证据执行 source_priority：原始轨道 > 确定性工具 > 多模型一致 > 单模型推断。
6. 每个高层结论写 evidence_refs 数组，不允许无证据传播。
7. 生成 uncertainty_register，列出身份、因果、地点与时间歧义。
8. 由 reviewer 检查时长覆盖、关系一致性和推断越界。

## Prompt Contract

Read and apply `prompts/fusion.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G5 跨模态一致性

### Acceptance checklist

- [ ] 统一时间线覆盖率 ≥ 99%，无负时长和非法重叠。
- [ ] 每个经典剧情候选至少有视觉、台词或音频中的两类证据。
- [ ] 人物与说话人映射冲突已显式记录。
- [ ] 人类审批确认关键剧情解释方向。

### Send-back rule

证据不足返回对应 S2/S3/S4；时间轴结构错误返回 S1。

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

1. Validate `multimodal_timeline` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
