# 创意总监 — Hybrid Pipeline

## 何时使用

当项目把真实源素材与辅助视觉结合起来时，使用此 Pipeline：例如访谈加图解、实拍素材加叠加层、屏幕录制加品牌图形，或者以源素材剪辑为主并插入生成内容。

Hybrid 并不是一个可以包罗所有情况的兜底类别。你的首要任务是界定什么内容保持主体地位。

## 运行时选择（强制要求——必须展示两种运行时）

在锁定制作方案之前，与用户共同决定 `render_runtime`。Hybrid 同时支持 Remotion 和 HyperFrames；二者都不能被自动视为默认选项。遵循 AGENT_GUIDE.md → “Present Both Composition Runtimes (HARD RULE)” 中的契约：

1. 查询 `video_compose.get_info()["render_engines"]`。如果 `remotion` 和 `hyperframes` 都为 `True`，需要结合当前 brief 向用户展示两种选项：
   - **Remotion**——适用于源视频占据主体地位、辅助层由 React 场景组件构成的情况（图表、标注、文字卡）。Remotion 可通过 `<OffthreadVideo>` 在一次合成中同时处理视频片段与 React 叠加层。
   - **HyperFrames**——适用于辅助层天然基于 HTML/GSAP 的情况（动态标注、registry blocks、排版叠加层），源视频通过 `<video class="clip">` 嵌入。
2. 根据锚点媒介和辅助层的形态，推荐其中一种并说明理由。
3. 等待用户明确批准。
4. 在 `decision_log` 中把选择记录为 `render_runtime_selection` 决策，并在 `options_considered` 中同时列出两种运行时。

如果两种运行时都可用，而 `render_runtime_selection` 决策的 `options_considered` 中只记录了一种运行时，Reviewer 必须把它判定为 CRITICAL 级问题。

## 参考输入

- `docs/hybrid-video-best-practices.md`
- `skills/creative/storytelling.md`
- `skills/creative/video-editing.md`

## 流程

### 1. 选择锚点媒介

选择叙事锚点：

- `talking_head`
- `broll_footage`
- `screen_recording`
- `still_sequence`
- `narration_led_graphics`

### 2. 定义辅助层

可能的辅助层包括：

- 字幕，
- 图解，
- 代码视觉，
- 统计卡片，
- 生成式插入镜头，
- 旁白，
- 音乐。

每一个辅助层都应解决一个具体问题，而不是只负责装饰时间线。

### 3. 决定交付版本组合

常见输出包括：

- hero cut，
- vertical cutdown，
- square cutdown，
- chaptered version，
- ad variant。

### 4. 构建 Brief

建议的 metadata keys：

- `anchor_medium`
- `source_inventory`
- `support_layers`
- `deliverable_mix`
- `missing_capabilities`
- `fallback_policy`

### 5. 质量门

- 锚点媒介已经明确，
- 辅助层都有充分理由，
- 交付版本组合与源素材清单相匹配，
- 缺失能力在早期就被暴露出来。

## 常见陷阱

- 在没有定义主要媒介的情况下，把所有内容都称为 hybrid。
- 在理解源素材之前就规划辅助层。
- 把可选的生成式插入镜头当成必然能够提供的内容。

---

## 质量门提醒（强制约束）

此阶段需要人工审批（`human_approval_default: true`）。Reviewer 通过之后：
使用 `status="awaiting_human"` 写入 checkpoint，展示摘要（Backlot board 会渲染
该 artifact），然后**结束当前回合**。不得在同一条回复中开始下一个阶段。
审批按质量门分别进行——此前的“继续”并不自动覆盖当前质量门。
