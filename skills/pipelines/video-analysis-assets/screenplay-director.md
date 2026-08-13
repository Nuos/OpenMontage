# Screenplay Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `screenplay_assets` of `video-analysis-assets`.
Its purpose is: 把经典剧情与人物/场景资产转化为可拍摄或可生成的脚本、分场和镜头清单。

## Prerequisites

| Resource | Requirement |
|---|---|
| `film_critique_report` | Must exist or be explicitly marked unavailable |
| `prompt_asset_manifest` | Must exist or be explicitly marked unavailable |
| `multimodal_timeline` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/screenplay.prompt.md` |

## Inputs

film_critique_report、prompt_asset_manifest、multimodal_timeline

## Produces

`screenplay_package`

## Tools

| Tool | Role |
|---|---|
| None | Agent reasoning only |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Layer 3 Skills

- `video-to-screenplay` (两阶段剧本工作流，ClawHub @hyldmh)：transcript → story DNA（themes/characters/conflicts/motifs）→ screenplay(.md + .fountain) 的参考流程；`--target-minutes`/`--genre` 对应 brief 时长与类型约束。注意该技能产出"原创剧本"——本管道还支持 analysis_reconstruction / condensed_adaptation 模式，引用原台词必须保持标注。脚本仅作参考，产物以 `screenplay_package` 契约为准。

## Process

1. 确定模式：忠实分析脚本、摘要重构或原创变体；在元数据中锁定。
2. 生成 logline、主题、人物目标、冲突、转折、高潮与结局。
3. 按场次写 INT/EXT、地点、时间、出场人物、动作、台词和声音。
4. 生成 shot_list：镜号、景别、机位、运动、时长、动作、台词、音频、资产引用。
5. 每个镜头引用 character_asset_id、scene_asset_id 和 evidence/creative_source。
6. 执行空间连续性、视线、轴线、时间、服装和道具连续性检查。
7. 经典台词引用与新写台词明确区分。
8. 输出 screenplay.md、scene_breakdown.json、shot_list.json、continuity.md。

## Prompt Contract

Read and apply `prompts/screenplay.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G8 剧情与镜头可执行性

### Acceptance checklist

- [ ] 剧情、场景、镜头三层互相可追踪。
- [ ] 镜头总时长与目标时长误差在阈值内。
- [ ] 角色、场景和道具均引用已批准资产。
- [ ] 人类审批锁定可执行版本。

### Send-back rule

资产不全返回 S7；剧情逻辑断裂返回 S6；镜头技术问题本阶段修订。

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

1. Validate `screenplay_package` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
