# Package Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `package` of `video-analysis-assets`.
Its purpose is: 建立索引、校验清单、复现参数和最终状态，形成完整可迁移的分析资产包。

## Prerequisites

| Resource | Requirement |
|---|---|
| `all approved artifacts` | Must exist or be explicitly marked unavailable |
| `checkpoint history` | Must exist or be explicitly marked unavailable |
| `review records` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/package.prompt.md` |

## Inputs

全部产物

## Produces

`analysis_delivery_report`

## Tools

| Tool | Role |
|---|---|
| None | Agent reasoning only |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Process

1. 生成 deliverables/index.html 与 README.md。
2. 校验每个 artifact 的 JSON Schema、文件存在性和哈希。
3. 检查所有 Markdown 链接、媒体相对路径和命名规则。
4. 汇总模型、版本、参数、耗时、成本、失败与降级记录。
5. 生成 evidence coverage、unknowns、open issues 和 rerun instructions。
6. 保留 pipeline/checkpoint、review、decision_log、cost_log。
7. 创建 ZIP；原始大视频默认不进入 ZIP，仅保留受控引用和哈希。
8. 输出 analysis_delivery_report.json 并标记 release_status。

## Prompt Contract

Read and apply `prompts/package.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G9 最终交付

### Acceptance checklist

- [ ] 所有必需产物存在且 Schema-valid。
- [ ] 最终索引可离线打开，链接无断裂。
- [ ] 交付包不泄露 API key、绝对隐私路径或临时凭证。
- [ ] release_status 为 pass 或 pass_with_known_limits。

### Send-back rule

缺文件返回产出阶段；Schema 错误原地修复；敏感信息泄漏立即 BLOCK。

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

1. Validate `analysis_delivery_report` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
