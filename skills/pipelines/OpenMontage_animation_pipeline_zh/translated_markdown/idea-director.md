# 创意总监——动画流水线

## 何时使用

当视频应主要通过经过设计的动态表现来构建时，使用此流水线：动态图形、动态排版、以图解为主的解释型视频、数学可视化，或插画动画。

当项目本质上由实拍素材主导、只叠加少量图层时，不要使用此流水线。那类项目应归入 `hybrid`。

## 参考输入

- `docs/animation-best-practices.md`
- `skills/creative/animation-pipeline.md`
- `skills/creative/storytelling.md`
- `skills/creative/ink-theater.md` ——用于手绘的**墨水“涂鸦”**需求：一个会自我绘制并进行表演的角色，或一种冷面机械装置解释视频（Ink Theater 引擎 + Ink Puppet 动作捕捉；命令 `/ink-art`）。会行走或跳舞的火柴人/铅笔角色应归入 `character-animation` 流水线。

## 流程

### 1. 对动画模式进行分类

选择主要模式：

- `diagrammatic`
- `motion_graphics`
- `kinetic_type`
- `math_animation`
- `illustrative`
- `mixed_animation`

### 2. 尽早确定视觉实现路径

明确由哪些工具承担实际工作：

- `diagram_gen`
- `math_animate`
- `code_snippet`
- `image_selector`
- `video_selector` 或某个具体视频供应商工具
- 用户提供的原始美术素材

如果所请求的模式依赖当前不可用的工具，必须立即在 brief 元数据中明确说明。

### 3. 选择复用策略

如果每个场景都完全独立制作，动画成本会迅速上升。需要定义：

- 重复出现的视觉母题，
- 布局系统，
- 转场家族，
- 字体层级。

### 4. 构建 Brief

建议使用的元数据键：

- `animation_mode`
- `visual_path`
- `narration_strategy`
- `reuse_strategy`
- `timing_style`
- `blocked_capabilities`

### 5. 质量门

- 动画模式已被明确指定；
- 视觉实现路径切实可行；
- 项目已经围绕复用进行设计；
- brief 对缺失工具进行了如实说明。

## 常见问题

- 把所有动画都视为同一个笼统类别。
- 为每一个场景都规划完全定制的视觉内容。
- 一直到素材阶段才披露工具路径缺失的问题。

---

## 质量门提醒（具有约束力）

此阶段设置人工审批门（`human_approval_default: true`）。审查通过后：
以 `status="awaiting_human"` 写入 checkpoint，向用户呈现摘要（Backlot 看板会渲染该产物），然后**结束本轮回复**。不要在同一回复中开始下一阶段。
审批只对当前质量门有效——此前用户说过的“继续”并不自动覆盖此质量门。
