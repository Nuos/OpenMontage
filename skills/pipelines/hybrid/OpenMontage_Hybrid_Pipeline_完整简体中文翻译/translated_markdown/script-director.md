# 脚本总监 — Hybrid Pipeline

## 何时使用

此阶段把故事映射为源素材主导节拍与辅助内容主导节拍。你需要决定哪些位置由源素材承载信息，哪些位置由辅助资产进行澄清。

## 前置条件

| 层级 | 资源 | 用途 |
|-------|----------|---------|
| Schema | `schemas/artifacts/script.schema.json` | Artifact 校验 |
| 前序 artifact | `state.artifacts["idea"]["brief"]` | 锚点媒介与交付版本组合 |
| Tools | `transcriber`, `scene_detect`, `audio_enhance` | 可选的源素材分析 |

## 流程

### 1. 标记源素材主导节拍与辅助内容主导节拍

针对每一个段落，说明它是由以下哪一种方式承载：

- 源素材中的对白或画面，
- 旁白，
- 图解或叠加层，
- 纯文字。

### 2. 当源素材中的讲话优于重写文本时，保留源素材讲话

如果所提供的素材已经包含有力的表达，使用 `transcriber` 并保留其真实性。不要用没有必要的旁白替换优质源素材。

### 3. 辅助内容只用于澄清

辅助内容主导的节拍应回答：

- 哪些内容在画面中不可见，
- 哪些内容需要归纳，
- 哪些内容需要强调，
- 针对不同平台需要改变什么。

### 4. 使用 Metadata 表达结构

建议的 metadata keys：

- `anchor_sections`
- `support_sections`
- `narration_sections`
- `required_support_assets`

### 5. 质量门

- 源素材主导节拍已被清楚标记，
- 辅助内容主导节拍具有充分理由，
- 脚本不会在不加说明的情况下依赖虚假或不可获得的资产，
- 该结构能够生成预期的交付版本。

### 制作过程中的事实核验

如果在撰写脚本时遇到不确定内容：
- 在把事实性主张写入脚本前，使用 `web_search` 进行核验
- 使用 `web_search` 查找参考图像，以确保视觉准确性
- 在 decision log 中记录核验：`category="visual_accuracy_check"`

脚本中的每一个事实性主张都应能够追溯到 `research_brief`。
如果你提出了 research 中不存在的主张，请补充研究并添加来源。
不得编造统计数字、日期或归属信息。

## 常见陷阱

- 把有力的源素材对白重写成更弱的旁白。
- 在原始画面已经能够解释问题时，仍然添加图解或卡片。
- 把缺少支持条件的需求隐藏到素材生成阶段才暴露。

---

## 质量门提醒（强制约束）

此阶段需要人工审批（`human_approval_default: true`）。Reviewer 通过之后：
使用 `status="awaiting_human"` 写入 checkpoint，展示摘要（Backlot board 会渲染
该 artifact），然后**结束当前回合**。不得在同一条回复中开始下一个阶段。
审批按质量门分别进行——此前的“继续”并不自动覆盖当前质量门。
