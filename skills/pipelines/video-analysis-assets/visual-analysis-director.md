# Visual Analysis Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `visual_analysis` of `video-analysis-assets`.
Its purpose is: 本地 MiniCPM 优先，按镜头生成五维视觉描述、人物聚类、场景资产候选和摄影语言分析。
输出的画面描述是**文本素材**，供 DeepSeek-v4-flash（semantic_analyzer）做逻辑整合（叙事/主题/评价）——
图像语义引擎（本地 VLM）与文本逻辑引擎（deepseek）分工协作，图像不上传云端。

## Prerequisites

| Resource | Requirement |
|---|---|
| `media_inventory` | Must exist or be explicitly marked unavailable |
| `video_analysis_brief` | Must exist or be explicitly marked unavailable |
| `skills/meta/video-reference-analyst.md` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/visual-analysis.prompt.md` |

## Inputs

media_inventory、video_analysis_brief

## Produces

`visual_analysis`

## Tools

| Tool | Role |
|---|---|
| `video_understand_selector` | required/planned |
| `minicpm_video_understand` | optional/fallback |
| `gemini_video_understand` | optional/fallback |
| `qwen_video_understand` | optional/fallback |
| `face_tracker` | optional/fallback |
| `visual_qa` | optional/fallback |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Layer 3 Skills

- `video-understanding` (Gemini 后端知识，ClawHub @bill492)：路由到 `gemini_video_understand` 前必读——File API 上传/过期语义、结构化 JSON 输出形状（transcript [MM:SS]/description/summary/speakers）、CachedContent 复用。云端门控：仅当 intake 隐私契约允许 cloud upload。
- `video-understand` (本地 transformers 后端知识)：路由到 `video_understand` / agent vision 时参考。

## Process

1. 先用 video_understand_selector 读取可用后端；用户明确 provider 时尊重选择。
2. 默认路由 MiniCPM-V 本地后端；不可用时回退到 Agent Vision，再按许可使用 Gemini/Qwen。
3. 按 OpenMontage 五维规范逐镜头分析：Subject、Subject Motion、Scene、Spatial Framing、Camera。
4. 单独识别 overlay：字幕、角标、水印、片名、UI，不与真实场景混写。
5. 执行 face_tracker 形成 character_cluster_id；禁止仅凭相似服装合并人物。
6. 描述人物外观、服饰、姿态、表情、动作、关系；区分事实与推断。
7. 提取场景空间结构、时间、天气、光线、道具、色彩、材质和镜头尺度。
8. 检测镜头运动、景深、焦点变化、剪辑节奏和视觉连续性。
9. 所有结论附 scene_id、frame_id、timestamp 和 evidence_confidence。
10. 对低置信结果进行二次采样或第二模型交叉核验。

## Prompt Contract

Read and apply `prompts/visual-analysis.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G2 视觉证据覆盖

### Acceptance checklist

- [ ] 100% 镜头具备五维字段；不适用项明确写 N/A。
- [ ] 关键人物跨镜头 identity_consistency ≥ 0.85 或列出歧义。
- [ ] 所有角色/场景结论可回溯到帧和时间戳。
- [ ] 模型推断与画面事实分栏保存。

### Send-back rule

人物混淆、场景遗漏、快速动作证据不足时返回 S1 增采样；模型冲突则进入双模型复核。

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

1. Validate `visual_analysis` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
