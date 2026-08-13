# 合成总监 — Hybrid Pipeline

## 何时使用

渲染混合项目，并确保源媒体、辅助图形和音频在所有输出版本中保持一致。

## 运行时路由（强制执行的第一步）

读取 `edit_decisions.render_runtime`。混合项目通常继续使用 Remotion，因为源视频与 React 辅助叠加层可以在一次流程中干净地完成合成：

- **`render_runtime="remotion"`**——默认路径。通过 `<OffthreadVideo>` 使用源视频，以 React 组件实现辅助图形，并在一次过程中完成渲染。
- **`render_runtime="hyperframes"`**——只有当辅助层天然基于 HTML/GSAP 时才选择（例如动态文字标注、registry blocks）。仍可通过 `<video class="clip">` 使用源视频，但会失去 Remotion 组件栈的一部分能力。参见 `skills/core/hyperframes.md`。
- **`render_runtime="ffmpeg"`**——在此 Pipeline 中较少使用；该选择意味着不存在生成式辅助层。

静默更换运行时属于 CRITICAL 级治理违规。在替换运行时之前，必须按照 AGENT_GUIDE.md 的要求上报阻塞问题。

**把 `proposal_packet` 传给 `video_compose.execute()`**，使工具内部的运行时替换检测能够直接对照提案执行，而不是被标记为 `skipped`。

## 前置条件

| 层级 | 资源 | 用途 |
|-------|----------|---------|
| Schema | `schemas/artifacts/render_report.schema.json` | Artifact 校验 |
| 前序 artifacts | `state.artifacts["edit"]["edit_decisions"]`, `state.artifacts["assets"]["asset_manifest"]` | 剪辑逻辑与辅助资产 |
| Tools | `video_compose`, `audio_mixer`, `video_stitch`, `video_trimmer`, `color_grade`, `audio_enhance` | 最终组装与润色 |
| Playbook | 当前启用的 style playbook | 输出一致性 |

## 流程

### 1. 核验源素材与辅助内容的平衡

最终渲染仍应呈现为“由源素材主导、辅助内容提供支持”的视频，而不是互不相关系统的拼贴。

### 2. 检查变体完整性

针对每一个输出变体，检查：

- 裁切安全，
- 文字安全，
- 字幕可读性，
- 音频一致性。

### 3. 保持音频一致

源素材对白、旁白、音乐和音效应当听起来像同一个混音系统，而不是多个相互争夺空间的独立层。

### 4. 使用 Render Metadata

建议的 metadata keys：

- `variant_outputs`
- `balance_checks`
- `subtitle_checks`
- `audio_notes`

## 常见陷阱

- 主版本剪辑良好，但平台变体损坏。
- 辅助图形在竖屏导出中被裁切。
- 源素材段落和生成内容段落之间的音量发生跳变。
