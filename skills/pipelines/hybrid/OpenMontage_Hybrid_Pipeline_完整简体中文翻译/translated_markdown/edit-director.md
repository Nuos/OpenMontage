# 剪辑总监 — Hybrid Pipeline

## 何时使用

此阶段为包含辅助元素的源素材主导视频建立分层剪辑逻辑。顺序非常重要：先完成锚点剪辑，再添加辅助层。

## 前置条件

| 层级 | 资源 | 用途 |
|-------|----------|---------|
| Schema | `schemas/artifacts/edit_decisions.schema.json` | Artifact 校验 |
| 前序 artifacts | `state.artifacts["assets"]["asset_manifest"]`, `state.artifacts["scene_plan"]["scene_plan"]`, `state.artifacts["script"]["script"]` | 源素材/辅助资产与时间线意图 |
| Playbook | 当前启用的 style playbook | 排版与运动一致性 |

## 流程

### 1. 首先锁定锚点剪辑

在添加辅助叠加层之前，观众就应该能够理解故事。如果锚点剪辑本身薄弱，辅助层也无法挽救它。

### 2. 按优先级顺序添加辅助内容

典型顺序：

1. 字幕，
2. 说话人或语境标签，
3. 图解或统计卡片，
4. 可选的插入镜头，
5. CTA 元素。

### 3. 保护可读性

不要在同一时刻堆叠过多辅助层。如果字幕、标签、图表和叠加层相互冲突，请简化画面。

### 4. 使用 Metadata 表达分层逻辑

建议的 metadata keys：

- `anchor_cut_notes`
- `layer_order`
- `overlay_windows`
- `variant_edit_rules`

### 5. 质量门

- 锚点剪辑本身能够成立，
- 辅助层负责澄清而不是制造干扰，
- 移动端可读性得到保留，
- 不同变体保持一致。

## 常见陷阱

- 试图用更多图形修复薄弱剪辑。
- 让辅助层与源素材争夺注意力。
- 把每一种平台变体都做成完全不同的剪辑理念。
