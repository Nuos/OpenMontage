# 素材总监——动画流水线

## 何时使用

此阶段准备真正用于动画制作的素材要素：旁白、图解、数学渲染、动态背景、代码视觉，以及可复用的字体或布局系统。

## 动画创作——选择哪种运行时

在编写动态图形组件之前，先阅读 **`skills/meta/animation-runtime-selector.md`**，了解运行时路由。动画流水线最有可能合理使用 GSAP 插件——例如 Logo 形变、曲线镜头路径、动态排版和 FLIP 转场。

常见动画需求的快速路由：

| 运动类型 | 建议路径 |
|----------|----------|
| 两个 SVG 形状之间的 Logo 形变 | GSAP MorphSVG——阅读 `.agents/skills/gsap-plugins/SKILL.md` |
| SVG 线条绘制/描边揭示 | GSAP DrawSVG——阅读 `.agents/skills/gsap-plugins/SKILL.md` |
| 对象沿曲线路径运动 | GSAP MotionPath——阅读 `.agents/skills/gsap-plugins/SKILL.md` |
| 按字符/按词揭示标题 | GSAP SplitText——阅读 `.agents/skills/gsap-plugins/SKILL.md` |
| 自定义贝塞尔或弹性缓动 | GSAP CustomEase——阅读 `.agents/skills/gsap-plugins/SKILL.md` |
| 元素从一种布局飞行到另一种布局（FLIP） | GSAP Flip——阅读 `.agents/skills/gsap-plugins/SKILL.md` |
| 多个元素构成的多步骤序列 | GSAP timeline——阅读 `.agents/skills/gsap-timeline/SKILL.md` |
| 粒子叠加层/背景运动 | Remotion `ParticleOverlay` 组件（已经存在） |
| 数学动画（图形、方程） | Manim——阅读 `.agents/skills/manim-composer`、`.agents/skills/manimce-best-practices` |
| 吉卜力/动漫风格、由静态图像驱动的场景 | Remotion `AnimeScene` 组件 + FLUX 图片生成 |

**Remotion 确定性规则：**Remotion 组件内部的每一次 GSAP 使用，都必须通过 `useCurrentFrame()` 驱动 timeline 进度——绝不能使用 `requestAnimationFrame`。模式示例参见 `.agents/skills/gsap-react/SKILL.md`。

## 前置条件

| 层级 | 资源 | 用途 |
|------|------|------|
| Schema | `schemas/artifacts/asset_manifest.schema.json` | 产物校验 |
| 前序产物 | `state.artifacts["scene_plan"]["scene_plan"]`、`state.artifacts["script"]["script"]`、`state.artifacts["proposal"]["proposal_packet"]` | 工具路径和节拍映射 |
| 工具 | `tts_selector`、`image_selector`、`video_selector`、`math_animate`、`diagram_gen`、`code_snippet`、`music_gen`——selector 会从 registry 自动发现所有可用供应商 | 素材生产选项 |
| Playbook | 当前启用的风格 playbook | 视觉一致性 |

## 流程

### 1. 从确定性素材开始

优先选择方差最低、但足以满足目标的路径：

- 对于结构化图解，优先使用 `diagram_gen`，而不是通用图片生成；
- 代码场景使用 `code_snippet`；
- 真实数学运动使用 `math_animate`；
- 优先使用用户已经提供的美术素材，而不是重新生成。

### 1b. 样片预览（避免浪费费用）

在批量生成素材之前，为每一种昂贵素材生成一个样片，并向用户展示：

1. **TTS 样片**（如果以旁白为主）：如果存在 `script.voice_performance.sample_section_id`，就生成该段；否则选择情绪或节奏变化最明显的段落。批量生成之前，确认声音、语速、停顿、强调和语气。
2. **视觉样片**：生成一个具有代表性的场景视觉（图解、插画或动态背景）。批量生成其他素材之前，先确认风格与质量。

如果样片被拒绝，调整参数并重试（最多 3 次）。获得批准之前不得批量生成。

### 1c. 基于图片的动画所需多图生成（路径 A）

当 `animation_mode == "image_animation"` 时，每个场景需要 **2–3 张图片**进行交叉淡化动画。这正是让静态画面产生运动感的关键。

**图片生成工作流：**

1. **定义视觉系统（VISUAL SYSTEM）**——在整个项目的所有图片中反复使用的一组锚点。它保证视觉连贯，同时避免把每个镜头压扁成完全相同的提示词。将其保存为可复用元数据。
   ```
   示例：“手绘自然幻想风格，温暖的苔绿色与琥珀色调色板，
   柔和漫射光，绘画式叶片纹理，温柔的惊奇感。”
   ```
   然后针对每个场景进行调整：
   - 场景 1：宽幅森林山谷建立镜头、薄雾、日出；
   - 场景 2：角色近景节拍、灯笼光、漂浮孢子；
   - 场景 3：抽象魔法能量揭示、更明亮的重点色对比。

2. **管理 seed**——每个场景的 A/B 变体使用相邻 seed 值（例如 seed 100 和 101）。相同提示词 + 不同 seed = 构图接近但细节略有差异 = 自然的交叉淡化运动。

3. **先生成一张测试图**——先渲染一个场景，确认视觉系统在 1920×1080 下能够产生良好结果，再批量生成全部图片。

4. **批量生成**——生成所有场景图片。磁盘上已经存在的文件应跳过，以保证幂等性。

5. **合成 JSON**——每个场景采用 `type: "anime_scene"`，并设置 `images: ["path/a.png", "path/b.png"]`，同时加入镜头运动、粒子类型和光照配置。

**成本估算：**每个场景 2–3 张图片 × 每张 $0.03–0.13，具体取决于供应商。

**参考：**经过验证的批量生成模式参见 `projects/mori-no-seishin/generate_images.py`。

6. **复制到 Remotion public 目录**——所有图片生成完成后，把它们复制到 `remotion-composer/public/<project-name>/`，使 Remotion 能够通过 `staticFile()` 访问。合成 JSON 中的图片路径相对于此目录：
   ```
   remotion-composer/public/<project-name>/scene1-a.png   ← Remotion 从这里读取
   remotion-composer/public/<project-name>/ambient-music.mp3  ← 音乐同样如此
   ```
   **如果跳过此步骤，渲染会因文件缺失而失败。**这是新项目渲染失败的首要原因。

### 2. 构建可复用系统

一次性创建：

- 字体处理方案；
- 下三分之一标题或标签样式；
- 重复出现的母题素材；
- 背景容器。

### 3. 旁白可以省略，但必须明确说明方案

如果项目以旁白为主，应生成或获取旁白。先阅读 `skills/meta/voice-performance-director.md`，然后在构造 TTS 请求时应用 `script.voice_performance` 和各段的 `delivery_cues`。存在 `provider_text` 时使用它，把提示映射到供应商控制参数，并在每个旁白素材中记录实际应用的设置。如果作品以文字或音乐为主，也必须在元数据中明确说明。

### 4. 使用元数据如实记录可行性

建议使用的元数据键：

- `tool_path_map`
- `reusable_assets`
- `narration_assets`
- `voice_performance`：样片审批路径、供应商设置，以及是否应用 delivery cues
- `scene_asset_index`
- `blocked_assets`

### 5. 质量门

- 每个场景的素材路径都清楚明确；
- 可复用素材确实被复用；
- 缺失能力被如实披露；
- 每个被引用的文件都实际存在；
- 以旁白为主的素材应用了已批准的 voice-performance 设置。

### 制作过程中的事实核验

如果在生成素材时遇到不确定内容：
- 使用 `web_search` 核验对象的视觉准确性（例如，某栋建筑真实是什么样）；
- 生成插画之前，使用 `web_search` 查找参考图片；
- 在 decision log 中记录核验：`category="visual_accuracy_check"`。

视觉准确性非常重要。如果脚本提到特定地点、人物或物体，必须先核验其真实外观，再生成图片。不要只依赖 AI 模型的训练数据——它可能错误或已经过时。

## 常见问题

- 明明确定性素材效果更好，却选择高方差生成路径。
- 反复重建相同的标题或标签系统。
- 隐瞒失败的素材路径，而不是报告问题。
- 把 TTS 当作简单的文字转音频。以旁白为主的动画，需要把脚本中的停顿、强调和语速提示传递到生成音频中。
- 把“一致性”误解为“每次都用同一个提示词”。优秀动画要保持可识别的世界，同时允许每个节拍具有新鲜感。

## 当你不知道如何处理时

如果遇到不熟悉的生成技术、供应商行为或提示模式：

1. **搜索网络**，查找当前最佳实践——模型和 API 经常变化，Agent 的训练数据可能已经过时；
2. **检查 `.agents/skills/`** 中是否已有 Layer 3 知识（供应商专用提示指南、API 模式）；
3. **如果两者都无帮助**，在 `projects/<project-name>/skills/<name>.md` 创建项目范围的 skill，记录学到的内容；
4. 在 skill 中**引用来源 URL**，使知识可以追溯；
5. 在 decision log 中记录：`category: "capability_extension"`、`subject: "learned technique: <name>"`。

以下场景尤其重要：
- **视频生成提示**——模型对特定词汇体系敏感，而这些词汇会随版本变化；
- **图片模型参数**——FLUX、GPT Image、Imagen 的最佳设置不同，而且持续演进；
- **音频供应商特性**——声音克隆、音乐生成和 TTS 都具有模型专用的最佳实践；
- **Remotion 组件模式**——随着框架演进，会不断出现新的合成技术。

不要依赖陈旧知识。有疑问时，先搜索。

---

## 质量门提醒（具有约束力）

此阶段设置人工审批门（`human_approval_default: true`）。审查通过后：
以 `status="awaiting_human"` 写入 checkpoint，向用户呈现摘要（Backlot 看板会渲染该产物），然后**结束本轮回复**。不要在同一回复中开始下一阶段。
审批只对当前质量门有效——此前用户说过的“继续”并不自动覆盖此质量门。
