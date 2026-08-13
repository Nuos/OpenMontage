# 素材总监 — Hybrid Pipeline

## 何时使用

此阶段围绕锚点剪辑准备辅助工具包：字幕、图解、生成式插入镜头、旁白、音乐和可复用叠加系统。

## 前置条件

| 层级 | 资源 | 用途 |
|-------|----------|---------|
| Schema | `schemas/artifacts/asset_manifest.schema.json` | Artifact 校验 |
| 前序 artifacts | `state.artifacts["scene_plan"]["scene_plan"]`, `state.artifacts["script"]["script"]`, `state.artifacts["idea"]["brief"]` | 辅助需求与变体方案 |
| Tools | `subtitle_gen`, `tts_selector`, `image_selector`, `video_selector`, `diagram_gen`, `code_snippet`, `music_gen`, `audio_enhance`——selectors 会从 registry 中自动发现所有可用供应商 | 可选的辅助资产生产 |
| Playbook | 当前启用的 style playbook | 一致性规则 |

## 流程

### 1. 优先构建共享辅助资产

首先建立可复用系统：

- 字幕处理方案，
- lower-third 或标签系统，
- 统计卡片系统，
- CTA 容器，
- 图解风格。

### 1b. 样例预览（防止浪费预算）

在批量生成辅助资产之前，针对每一种昂贵的生成类型制作一个样例并展示给用户：

1. **TTS 样例**（如果需要旁白）：生成其中一个段落。在批量生成前确认声音与语气。
2. **图片/视频样例**（如果要生成插入镜头）：生成一个代表性视觉。批量生成前确认其风格与源视频匹配。

如果用户拒绝样例，调整参数并重试（最多 3 次迭代）。在获得批准前不得开始批量生成。

### 2. 只生成实际需要的辅助资产

辅助资产应填补脚本和 scene plan 中已经识别出的需要，而不是为推测性的可能情况提前生产。

### 3. 保持锚点事实清晰

在 metadata 中清楚标明哪些资产属于：

- 从源素材派生，
- 用户提供，
- 实际录制，
- 生成获得。

### 4. 使用 Metadata 表达辅助内容地图

建议的 metadata keys：

- `shared_support_assets`
- `scene_asset_index`
- `source_vs_generated_map`
- `variant_assets`

### 5. 质量门

- 辅助资产对应真实叙事需求，
- 已建立可复用工具包，
- 源素材资产和生成资产被清晰区分，
- 每一个被引用的文件都真实存在。

### 制作过程中的事实核验

如果在素材生成过程中遇到不确定内容：
- 使用 `web_search` 核验主体的视觉准确性（例如：这座建筑实际长什么样？）
- 在生成插图之前，使用 `web_search` 查找参考图片
- 在 decision log 中记录核验：`category="visual_accuracy_check"`

视觉准确性很重要。如果脚本提到一个具体地点、人物或物体，
请在生成图像前核验其真实外观。不要依赖 AI 模型的训练数据——
训练数据可能错误或已经过时。

## 常见陷阱

- 在证明锚点剪辑有效之前，过度构建辅助资产。
- 无法追踪哪些资产是生成的，哪些资产是用户提供的。
- 在同一个项目中创建不一致的叠加系统。

## 当你不知道如何处理时

如果遇到自己不熟悉的生成技术、供应商行为或提示模式：

1. **搜索 Web** 以获取当前最佳实践——模型与 API 变化频繁，Agent 的训练数据可能已经过时
2. **检查 `.agents/skills/`** 中是否已经存在 Layer 3 知识（供应商专用提示指南、API 模式）
3. **如果两者都不能解决问题**，在 `projects/<project-name>/skills/<name>.md` 编写项目范围 skill，记录学到的内容
4. **在 skill 中引用来源 URL**，使知识可以追溯
5. **记录到 decision log**：`category: "capability_extension"`, `subject: "learned technique: <name>"`

这对以下内容尤其重要：
- **视频生成提示**——模型对特定词汇体系的反应会随版本变化
- **图像模型参数**——FLUX、GPT Image、Imagen 的最佳设置各不相同，并且持续演变
- **音频供应商特性**——声音克隆、音乐生成和 TTS 都具有模型专用的最佳实践
- **Remotion 组件模式**——随着框架演进，会不断出现新的合成技术

不要依赖陈旧知识。存在疑问时，先进行搜索。

---

## 质量门提醒（强制约束）

此阶段需要人工审批（`human_approval_default: true`）。Reviewer 通过之后：
使用 `status="awaiting_human"` 写入 checkpoint，展示摘要（Backlot board 会渲染
该 artifact），然后**结束当前回合**。不得在同一条回复中开始下一个阶段。
审批按质量门分别进行——此前的“继续”并不自动覆盖当前质量门。
