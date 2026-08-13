# 发布总监——动画流水线

## 何时使用

对动画成品进行打包，使元数据、缩略图概念和平台包装方式真实反映项目最终采用的视觉系统。

## 前置条件

| 层级 | 资源 | 用途 |
|------|------|------|
| Schema | `schemas/artifacts/publish_log.schema.json` | 产物校验 |
| 前序产物 | `state.artifacts["compose"]["render_report"]`、`state.artifacts["proposal"]["proposal_packet"]`、`state.artifacts["research"]["research_brief"]`、`state.artifacts["script"]["script"]` | 最终输出和主题框架 |
| Playbook | 当前启用的风格 playbook | 视觉命名一致性 |

## 流程

### 1. 让包装方式匹配动画模式

例如：

- 以图解为主的视频应呈现出结构清晰、易于辨认的包装；
- 动态排版作品应围绕强有力的文案进行包装；
- 插画动画应围绕主视觉图像进行包装。

### 2. 保持对视觉系统的真实描述

在 `publish_log.metadata` 中存储：

- `animation_mode`
- `hero_frame_notes`
- `thumbnail_concept`
- `platform_notes`

### 3. 质量门

- 元数据符合实际采用的动画模式；
- 缩略图概念与最终视觉系统一致；
- 导出文件按用途和平台清楚标记；
- 交付包无需额外人工整理即可使用。

## 常见问题

- 编写忽略动画风格的通用元数据。
- 创建与最终画面无关的缩略图概念。
- 混合多个平台版本，却没有清楚标注。

---

## 质量门提醒（具有约束力）

此阶段设置人工审批门（`human_approval_default: true`）。审查通过后：
以 `status="awaiting_human"` 写入 checkpoint，向用户呈现摘要（Backlot 看板会渲染该产物），然后**结束本轮回复**。不要在同一回复中开始下一阶段。
审批只对当前质量门有效——此前用户说过的“继续”并不自动覆盖此质量门。
