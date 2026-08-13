# 剪辑总监——动画流水线

## 何时使用

此阶段把场景计划转换为达到动态分镜（animatic）质量的剪辑计划。时间设计本身就是产品。

## 前置条件

| 层级 | 资源 | 用途 |
|------|------|------|
| Schema | `schemas/artifacts/edit_decisions.schema.json` | 产物校验 |
| 前序产物 | `state.artifacts["assets"]["asset_manifest"]`、`state.artifacts["scene_plan"]["scene_plan"]`、`state.artifacts["script"]["script"]` | 素材、时间规划和节拍 |
| Playbook | 当前启用的风格 playbook | 动效与字体规则 |

## 流程

### 1. 保护停留时间

在关键揭示之后，要留出足够时间让观众理解画面。不要让每个场景首尾相接地持续运动，毫无停顿。

### 2. 错开次要元素

先出现主要元素，再出现辅助元素。剪辑决策应强化信息层级。

### 3. 让运动具有明确含义

运动应当表达：

- 强调，
- 转场，
- 变换，
- 对比。

### 4. 使用元数据记录时间细节

建议使用的元数据键：

- `hold_windows`
- `stagger_rules`
- `transition_map`
- `scene_timing_notes`

### 5. 质量门

- 关键信息具有足够的画面停留时间；
- 运动能够阐明层级；
- 转场保持一致；
- 剪辑结果在目标平台上仍然清晰可读。

## 常见问题

- 用持续不断的运动把时间线塞得过满。
- 所有元素同时出现。
- 让风格化运动损害可读性。
