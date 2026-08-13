# 脚本转视频工作流契约

该 Pipeline 将用户提供的基础脚本编译为完整的短视频，同时保留脚本中受保护的含义，并执行确定性的制作质量门。

## 具有约束力的阶段映射

| 指南阶段 | OpenMontage 阶段 | 必需结果 |
|---|---|---|
| 00 | idea | 当前 Provider 文档快照及差异记录 |
| 01 | idea | 完整 brief、交付契约、风险与预算限制 |
| 02 | script | L0 主题、L1 母题、L2 场景功能、受保护语义 |
| 03-07 | scene_plan | 镜头契约、参考资料角色、语义就绪状态、逐镜头 Provider 路由、已编译提示词 |
| 08-10 | assets | 需要时生成 K1/K2/K3、Gate 01 PASS、payload 哈希、异步任务历史、已下载资产 |
| 11-14 | edit | Gate 02 与 Gate 03 报告、最小补丁、缺陷回归与语义回归 |
| 15 | compose/publish | 只使用通过质量门的版本、最终审查、渲染结果与可追溯归档 |

## 不可协商的规则

1. Todo 被勾选并不等于通过。每个阶段都必须满足其 Exit Criteria。
2. 状态值为 `NOT_STARTED`、`IN_PROGRESS`、`BLOCKED`、`READY`、`PASS`、`FAIL` 和 `WAIVED`。只有 P2 可以由人工明确豁免。
3. 质量门只有在 `P0=0`、`P1=0` 且 `P2<=2` 时才通过。P2 不得位于面部、手部、核心道具、字幕区域或叙事焦点上。
4. 语义锚定属于生成前预防。质量门审查属于生成后验证。提示词优化以质量门报告为输入；三者彼此不能替代。
5. 缺失任何硬事实都会产生 `BLOCKED`；Agent 不得自行编造。
6. 每个镜头只能有一个主要动作、一个主要摄影机运动，以及最多两个次要环境运动。负载过高的镜头必须拆分。
7. 每个参考资料都必须声明角色、优先级和继承边界。不得混用未声明角色的参考资料。
8. Gate 01 必须在视频提交前通过。Gate 02 必须在正式剪辑前通过。Gate 03 必须在锁定相邻镜头前通过。
9. 质量门审查者只报告可见事实，不得降低阈值。优化者只发布最小差异补丁，不得改变 L0-L2 受保护语义。
10. 所有输出都必须可追溯到 Provider、Model、提示词版本/哈希、参考资料、payload/哈希、seed、task/video IDs、质量门报告、补丁与回归结果。

## Provider 策略

- 使用 `video_selector`，使任何已配置且已注册的视频 Provider 都可以参与。
- 当 `agnes-ai` 等用户偏好的 Provider 可用且适合当前任务时，该偏好具有约束力。在切换任何 Provider 或 Model family 前，必须先说明并获得批准。
- 任意 API key 只有在 OpenMontage 已为其 API 契约注册 Provider tool 时才可使用。不得假装某个 Provider 的 payload 可以直接移植到无关 API。
- 对于 Agnes，应在使用前立即阅读 `.agents/skills/agnes-ai-stable-i2v/SKILL.md`，并在 Phase 00 核验官方文档。
- Secret 只能存在于环境变量或已忽略的 secret store 中。不得把 key 写入 artifact、prompt、log、HTML 或导出包。

## 必需的运行文件

将以下文件存储在 `projects/<project-id>/` 下：

```text
artifacts/generation_workflow.json
artifacts/semantic_readiness_report.json
artifacts/shot_contracts.json
artifacts/gate_review.json
artifacts/prompt_patch.json
prompts/
payloads/
assets/images/
assets/video/
assets/audio/
renders/final.mp4
generation_manifest.json
```

每个阶段 Director 都要把自己的阶段结果添加到 `generation_workflow.phases`；此前阶段的条目构成只追加、不覆盖的审计历史。
