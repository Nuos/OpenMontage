# 场景总监 — Hybrid Pipeline

## 何时使用

你正在把混合结构转换为一套视觉系统；该系统必须让源素材保持可见，同时把辅助层控制在合理范围内。

## 前置条件

| 层级 | 资源 | 用途 |
|-------|----------|---------|
| Schema | `schemas/artifacts/scene_plan.schema.json` | Artifact 校验 |
| 前序 artifacts | `state.artifacts["script"]["script"]`, `state.artifacts["idea"]["brief"]` | 混合结构与源素材事实 |
| Tools | `frame_sampler`, `scene_detect` | 可选的源素材检查 |
| Playbook | 当前启用的 style playbook | 布局一致性 |

## 流程

### 1. 保持锚点媒介可见

如果作品由源素材主导，源素材在 scene plan 中必须保持视觉主体地位。不要用持续不断的叠加层遮住锚点。

### 2. 只为明确任务预留辅助内容

辅助场景可用于：

- 章节转场，
- 澄清性图解，
- 统计强调，
- CTA 或总结时刻，
- 填补空缺的插入镜头。

### 3. 规划变体安全性

如果项目需要多种宽高比，请定义：

- 字幕所在位置，
- 说话人标签所在位置，
- 图表或代码的安全区域，
- 对裁切敏感的源素材在哪些位置会变得不安全。

### 4. 使用 Metadata 表达平衡规则

建议的 metadata keys：

- `anchor_rules`
- `support_rules`
- `safe_zones`
- `variant_rules`
- `overlay_density_limits`

### 5. 质量门

- 锚点媒介在预期位置保持主体地位，
- 辅助层数量受限且用途明确，
- 宽高比规划已经明确，
- 没有任何场景依赖不可见的“未来魔法”。

## 常见陷阱

- 把源素材主导场景变成叠加层堆积。
- 直到 compose 阶段才考虑变体安全区域。
- 每次转场都使用生成式插入镜头。

---

## 质量门提醒（强制约束）

此阶段需要人工审批（`human_approval_default: true`）。Reviewer 通过之后：
使用 `status="awaiting_human"` 写入 checkpoint，展示摘要（Backlot board 会渲染
该 artifact），然后**结束当前回合**。不得在同一条回复中开始下一个阶段。
审批按质量门分别进行——此前的“继续”并不自动覆盖当前质量门。
