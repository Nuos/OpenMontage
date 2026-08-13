# 发布总监 — Hybrid Pipeline

## 何时使用

整理混合项目的输出，使 hero cut 及其派生版本保持有序，并且源素材/辅助内容的混合关系始终清晰。

## 前置条件

| 层级 | 资源 | 用途 |
|-------|----------|---------|
| Schema | `schemas/artifacts/publish_log.schema.json` | Artifact 校验 |
| 前序 artifacts | `state.artifacts["compose"]["render_report"]`, `state.artifacts["idea"]["brief"]`, `state.artifacts["script"]["script"]` | 最终输出与混合项目定位 |
| Playbook | 当前启用的 style playbook | 语气一致性 |

## 流程

### 1. 区分主版本与变体

按以下类别组织输出：

- master cut，
- short-form derivatives，
- format variants，
- chaptered or contextual variants。

### 2. 在打包中保留源素材事实

如果项目以访谈素材、屏幕录制或产品实拍作为锚点，metadata 应反映这一事实，而不是把它包装成纯生成作品。

### 3. 保存跨输出说明

建议的 metadata keys：

- `master_output`
- `derivative_outputs`
- `source_mix_notes`
- `platform_copy_map`

### 4. 质量门

- 主版本与变体都有清晰标注，
- metadata 与真实的源素材混合方式一致，
- 导出文件夹按用途组织，
- 交付包无需人工清理即可直接使用。

## 常见陷阱

- 没有清楚标示哪个输出是 hero cut。
- 把源素材主导项目包装成通用生成资产。
- 在不同变体之间丢失平台专用文案和标注。

---

## 质量门提醒（强制约束）

此阶段需要人工审批（`human_approval_default: true`）。Reviewer 通过之后：
使用 `status="awaiting_human"` 写入 checkpoint，展示摘要（Backlot board 会渲染
该 artifact），然后**结束当前回合**。不得在同一条回复中开始下一个阶段。
审批按质量门分别进行——此前的“继续”并不自动覆盖当前质量门。
