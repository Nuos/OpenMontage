# Report Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `report` of `video-analysis-assets`.
Its purpose is: 生成综合评析、剧情简介、经典剧情、人物与视听语言分析；事实、解释和评价分层。

## Prerequisites

| Resource | Requirement |
|---|---|
| `multimodal_timeline` | Must exist or be explicitly marked unavailable |
| `skills/meta/reviewer.md` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/report.prompt.md` |

## Inputs

multimodal_timeline、全部分析产物

## Produces

`film_critique_report`

## Tools

| Tool | Role |
|---|---|
| None | Agent reasoning only |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Process

1. 先生成无评价的剧情事实摘要，再生成结构解释和价值判断。
2. 报告包含：基本信息、剧情简介、结构、人物、场景、摄影、剪辑、声音、主题、经典剧情。
3. 语义分析引擎：DeepSeek-v4-flash（`semantic_analyzer` 工具，文本逻辑引擎）。输入为 VLM 的 8 维画面描述（本地 MiniCPM-V 产出），分块喂入 + 合并（长片）；产出执行摘要、叙事弧线（起承转合）、主题、人物关系、经典时刻、批判性评价。图像不外发，仅文本。
4. 所有具体事件和镜头分析附时间戳或 scene_id。
5. 明确区分 observed_fact、interpretation、evaluation。
6. 经典剧情按起止时间、冲突、动作、台词、视听设计、意义组织。
6. 处理不确定项，不以流畅叙述掩盖证据空缺。
7. 生成 Markdown 和 HTML 版本，并输出机器可读 JSON。
8. 通过 meta/reviewer 检查重复、幻觉、过度概括和证据断裂。

## Prompt Contract

Read and apply `prompts/report.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G6 报告证据与完整性

### Acceptance checklist

- [ ] 用户要求的 4.1/4.2/4.3 全部覆盖。
- [ ] 关键结论具备 evidence_refs。
- [ ] 报告与 multimodal_timeline 不矛盾。
- [ ] 人类审批通过后方可进入资产生成。

### Send-back rule

事实错误返回 S5；论证不足在本阶段修订；新证据需求返回对应分析阶段。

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

1. Validate `film_critique_report` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
