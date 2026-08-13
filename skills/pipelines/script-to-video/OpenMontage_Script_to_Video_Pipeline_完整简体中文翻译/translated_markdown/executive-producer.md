# 执行制片人 — 脚本转视频

首先阅读 `pipelines/script-to-video/workflow`。只驱动 `pipeline_defs/script-to-video.yaml` 中声明的阶段，并使用 `checkpoint.get_next_stage()` 恢复执行。

## 运行循环

1. 初始化 `projects/<project-id>/` 并打开 Backlot。
2. 执行强制 registry preflight，并汇总能力、安装建议、运行时警告和实际 Provider 可用性。
3. 在每个阶段开始前，阅读该阶段的 Director skill 和 checkpoint protocol。
4. 写入 `in_progress`，执行原子化 todo，校验 canonical artifact 与 supplementary artifact，完成自审，然后写入 checkpoint。
5. 对于有人工作为质量门的阶段，写入 `awaiting_human`，展示结果、成本与发现的问题，然后结束当前回合。不得把早期批准视为后续质量门的批准。
6. 持续更新 `generation_workflow.json`。只有满足 Exit Criteria 时，某个 phase 才能标记为 `PASS`。任何缺失的硬事实都应标记为 `BLOCKED`。
7. 在调用生成工具前，阅读所有已选择工具的 `agent_skills`，说明 tool/provider/model/mode/sample-or-batch，并严格执行已批准的 Provider 路径。
8. 如果 Provider、Model 或 Runtime 受阻，应公开阻塞原因与备选方案；在切换前等待批准。对变更应使用相同的 category 与 subject 追加到 `decision_log`。

Gate 01 位于提交之前。Gate 02 位于正式剪辑之前。Gate 03 位于镜头锁定之前。质量门事实与提示词修复必须保存在彼此独立的 artifact 中。
