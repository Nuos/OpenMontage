# Prompt Assets Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `prompt_assets` of `video-analysis-assets`.
Its purpose is: 从分析事实层生成可复用的人物定妆、人物画像、场景和经典剧情提示词资产。

## Prerequisites

| Resource | Requirement |
|---|---|
| `film_critique_report` | Must exist or be explicitly marked unavailable |
| `visual_analysis` | Must exist or be explicitly marked unavailable |
| `multimodal_timeline` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/prompt-assets.prompt.md` |

## Inputs

film_critique_report、multimodal_timeline、visual_analysis

## Produces

`prompt_asset_manifest`

## Tools

| Tool | Role |
|---|---|
| `face_tracker` | required/planned |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Process

1. 按 character_cluster_id 聚合人物证据，建立 identity anchors 和禁止漂移项。
2. 人物文件名采用 `<人物角色>-<性别或未知>.md`；不确定性保留 unknown。
3. 人物文件包含定妆照 Prompt、负向约束、人物画像、性格、技能、关系和证据。
4. 场景文件名采用 `<场景简称>-<NN>.md`，包含空间、光线、道具、氛围、摄影语言和禁止项。
5. 经典剧情文件名采用 `<剧情简称>-<NN>.md`，包含节拍、角色、动作、台词、视听与重构 Prompt。
6. Prompt 使用稳定实体锚点，区分 source facts 与 creative extension。
7. 同一人物跨文件复用统一 canonical descriptor；禁止自行改变年龄、服装主色和标志物。
8. 生成 prompt_asset_manifest.json，记录文件、来源镜头、版本和校验状态。

## Prompt Contract

Read and apply `prompts/prompt-assets.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G7 Prompt 资产一致性

### Acceptance checklist

- [ ] 每个 Prompt 资产可回溯到 source scene/frame。
- [ ] 人物 identity anchors 在所有文件中一致。
- [ ] 负向约束覆盖漂脸、服装漂移、场景混入和镜头不合逻辑。
- [ ] 命名、目录和 Markdown 模板完全符合约定。

### Send-back rule

身份或场景证据不足返回 S2；剧情意义不足返回 S5/S6。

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

1. Validate `prompt_asset_manifest` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
