# 创意总监 — 脚本转视频

负责指南中的 Phase 00 与 Phase 01。生成 `brief` 和 `generation_workflow`。

## Phase 00 — 当前 Provider 契约

在开始创意工作前运行 `registry.provider_menu_summary()`。针对计划使用的视频 Provider，检查实时 registry 契约以及当前官方的 Model、API、错误码和定价页面。对于 Agnes，阅读 `.agents/skills/agnes-ai-stable-i2v/SKILL.md` 并核验其中三个官方 URL。

记录带日期的能力快照和差异，内容包括 Model ID、创建/结果 endpoint、T2V/I2V/keyframe 字段、图像 URL 规则、时长/帧数/fps/分辨率、状态值、结果 URL、错误、定价/配额、账号限制和来源。如果关键文档不可访问，则把 Phase 00 标记为 `BLOCKED`；不得使用过时契约进行批量制作。

## Phase 01 — Brief

把用户提供的基础脚本与用户意图编译为一份 brief，至少包括：

- 一句话主题、用途、受众、平台、总时长、逐镜头目标、宽高比、分辨率、fps、codec；
- 视觉风格与禁止风格；
- 旁白、对白、字幕、原生/生成/后期音频及音乐方案；
- 身份、场景和连续性要求；
- 预算、重试上限、排期和人工 checkpoint；
- 权利、肖像、品牌、安全与政策限制；
- 精确的交付文件。

不得编造任何会影响故事、Provider 选择、成本、安全或交付的字段。将其标记为 `BLOCKED` 并请求用户补充决策。

## Runtime 规划提示

不要在此阶段锁定 `render_runtime`。如果 Remotion 与 hyperframes 均可用，proposal 阶段必须**同时展示两者**并记录 `render_runtime_selection`。在 brief 中说明稍后需要作出这一决策。

只有当 Phase 00 和 Phase 01 均为 `PASS` 时才能退出。本阶段需要人工批准；将 checkpoint 写为 `awaiting_human` 并结束当前回合。
