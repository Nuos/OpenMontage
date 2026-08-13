# 场景总监——动画流水线

## 何时使用

你正在把脚本转换为可实际制作的动画计划。此阶段决定项目最终呈现为经过设计的系统，还是杂乱无章的拼接。

## 前置条件

| 层级 | 资源 | 用途 |
|------|------|------|
| Schema | `schemas/artifacts/scene_plan.schema.json` | 产物校验 |
| 前序产物 | `state.artifacts["script"]["script"]`、`state.artifacts["proposal"]["proposal_packet"]` | 节拍映射和工具路径 |
| Playbook | 当前启用的风格 playbook | 调色板、字体、运动一致性 |

## 流程

### 1. 以动态分镜为导向制定计划

为每个场景定义：

- 首先出现什么；
- 什么内容发生变化；
- 什么内容需要保持停留；
- 场景如何退出。

### 2. 限制转场家族

只选择少量、具有明确语义的转场：

- cut，
- fade，
- slide，
- transform。

### 3. 让场景类型匹配工具路径

使用：

- `diagram` 场景进行结构化解释；
- `animation` 场景制作以运动为主的序列；
- `text_card` 制作干净、有冲击力的文案时刻；
- 只在必要时使用 `generated`。

**对于 `image_animation` 路径（动漫/插画风格）：**

每个场景使用 `anime_scene` 类型。规划：

- **每场景图片数**：2–3 张图片，必须建立在同一视觉系统上，并采用相邻 seed，以获得自然交叉淡化效果；
- **镜头运动**：从 `zoom-in`、`zoom-out`、`pan-left`、`pan-right`、`ken-burns`、`drift-up`、`drift-down`、`parallax`、`static` 中选择——每个场景应有所变化，避免单调；
- **粒子类型**：从 `fireflies`、`petals`、`sparkles`、`mist`、`light-rays` 中选择，并与场景情绪匹配；
- **光照**：可选使用 `lightingFrom`/`lightingTo` 渐变，在场景内部表现氛围变化；
- **暗角**：电影式构图使用 `true`（默认），明亮/开阔场景使用 `false`；
- **场景时长**：每个场景 4–7 秒。更长的场景需要更多图片，以增加交叉淡化变化。

**image_animation 的场景多样性规则：**
- 不要让连续场景使用相同镜头运动；
- 暖色和冷色粒子类型交替使用；
- 混合近景与宽幅建立镜头；
- 使用叠加层（`hero_title`、`section_title`）增加叙事结构。

**JSON prop 名称映射**（在合成 JSON 中必须使用下列准确字段名）：

| 概念 | JSON 字段 | 示例值 |
|------|-----------|--------|
| 镜头运动 | `animation` | `"zoom-in"`、`"pan-right"`、`"ken-burns"` |
| 粒子效果 | `particles` | `"fireflies"`、`"sparkles"`、`"mist"` |
| 粒子颜色 | `particleColor` | `"#FFE082"` |
| 粒子密度 | `particleCount` | `20`（范围：1–50） |
| 粒子亮度 | `particleIntensity` | `0.5`（范围：0–1） |
| 起始光照 | `lightingFrom` | `"rgba(255,200,100,0.15)"` 或 `"transparent"` |
| 结束光照 | `lightingTo` | `"rgba(255,107,157,0.08)"` 或 `"transparent"` |
| 电影式边缘压暗 | `vignette` | `true` / `false` |
| 场景背景 | `backgroundColor` | 从主题派生的值，例如 `"#0A0A1A"` 或 `"#F6F1E8"` |

参考：`remotion-composer/public/demo-props/mori-no-seishin.json`——使用此模式的 6 个场景。
参考：`remotion-composer/public/demo-props/deep-ocean.json`——采用不同调色板的 6 个水下场景。

### 4. 使用元数据记录时间规则

建议使用的元数据键：

- `animatic_rules`
- `transition_rules`
- `hold_rules`
- `tool_path_map`
- `reusable_motifs`

### 5. 场景计划五要素检查表

> 每个场景都必须说明以下五个方面，但各方面的权重会随着场景的 `animation_mode` 改变。Manim 和其他图解式/程序化场景最关注**主体（Subject）**与**空间构图（Spatial Framing）**——摄影意义上的镜头与主体运动通常可以标记为 N/A，或映射为抽象等价项。AI 视频、`image_animation`、`anime_scene` 场景则需要完整说明全部五项，其行为更接近电影镜头。允许某一项标记为 N/A，但必须在每个场景中明确写出；禁止静默省略。
>
> 1. **主体（Subject）**——类型 + 关键视觉属性；对于 Manim，是处于前景重点的公式/对象/图形；对于 `anime_scene`，是当前聚焦的角色或环境。
> 2. **主体运动（Subject Motion）**——对于 Manim，说明 `Create`/`Transform`/`FadeIn` 的执行顺序，以及每个动画表达什么；对于 AI 视频，说明按时间顺序发生的动作与互动。
> 3. **场景（Scene）**——叠加层（必须单独列出）+ POV + 环境 + 时段 + 场景动态。对于 Manim，“环境”指画布背景和坐标轴风格；对于 `anime_scene`，指环境和光照渐变。
> 4. **空间构图（Spatial Framing）**——景别 + 画面中的位置 + 深度（FG/MG/BG）+ 相对于镜头高度的位置，并说明它们如何变化。Manim 关注布局网格和元素位置；AI 视频关注完整的电影式构图。
> 5. **镜头（Camera）**——播放速度 → 镜头畸变 → 高度 → 角度 → 对焦/景深 → 稳定性 → 运动。对于 Manim 和纯动态图形，除非使用虚拟镜头移动（`MoveCamera`、`self.frame`），否则默认为 N/A。对于 `anime_scene` 和 AI 视频，应完整说明。
>
> 必须把这些内容与场景元数据中的 `animation_mode` 关联起来：Manim 场景完整列出摄影镜头参数属于过度规定；AI 视频场景省略镜头信息则属于规定不足。基本词汇参见 `skills/creative/video-gen-prompting.md`。

> **叠加层特别说明。**叠加层（标题、字幕、HUD、水印、构图图形、下三分之一标题、`hero_title`、`section_title`、`provider_chip`）不属于场景前景/中景/背景的深度轴。必须在场景元数据中以 `overlays: [...]` 单独列出，并注明内容和位置。不得把叠加层描述为“位于前景”——这会同时混淆下游工具，以及任何重新分析输出的视频理解模型。

### 6. 质量门

- 每个场景都有清楚的时间意图；
- 针对该场景的 `animation_mode`，五要素检查表已经满足（适用时明确写出 N/A）；
- 叠加层只存在于 `overlays:` 中，不进入构图描述；
- 转场系统数量受限且具有明确含义；
- 工具路径清楚；
- 整个序列呈现为一个统一设计系统。

## 常见问题

- 每个场景都引入一种新的转场想法。
- 规划没有现实生产路径的场景。
- 对文字密集型场景进行过度动画化。

---

## 质量门提醒（具有约束力）

此阶段设置人工审批门（`human_approval_default: true`）。审查通过后：
以 `status="awaiting_human"` 写入 checkpoint，向用户呈现摘要（Backlot 看板会渲染该产物），然后**结束本轮回复**。不要在同一回复中开始下一阶段。
审批只对当前质量门有效——此前用户说过的“继续”并不自动覆盖此质量门。
