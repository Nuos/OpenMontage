# 剪辑总监 — 脚本转视频

负责指南中的 Phase 11-14。质量门审查与修复属于不同操作，也必须使用不同 artifact。

## Phase 11 — Gate 02

检查技术有效性、正常速度播放、计划中的抽帧样本、随时间变化的身份一致性、动作轨迹、摄影机轨迹、场景锚点、闪烁/变形和开始/结束状态。对于约 6 秒视频，应检查开始帧、结束帧，并至少每 0.5 秒采样一次；在动作、遮挡、摄影机转向和异常附近提高采样密度。在 24 fps 下，最终状态通常至少保持 12 帧。除非契约另有规定，固定摄影机的背景锚点移动不得超过画面宽度的 3%。

## Phase 12 — Gate 03

把每个转场声明为 continuous action、reaction/viewpoint、establishing-to-detail，或明确的 time/place jump。如果没有声明，则使用严格的 continuous-action 规则。比较身份、服装、姿势、视线、道具、拓扑、光线、轴线、屏幕方向、动作阶段、情绪、对白和声音。未经声明的变化视为失败。

## Phase 13 — 最小修复

针对每个失败项记录 evidence、expected/observed、severity、root-cause layer 和 confidence。应用最小有效的 `ADD`、`DELETE`、`REPLACE`、`QUANTIFY`、`REORDER`、`LOCK`、`RELAX` 或 `SPLIT` 补丁。优先顺序为：局部 prompt、timing/amplitude、parameters、单个 keyframe、单个 shot、split，最后才是 scene return。不得修改 L0-L2，也不得添加用户未要求的事件。

## Phase 14 — 回归

如果 Provider/Model 选择发生变化，应在批准后只重新生成受影响的内容。重新执行 original-defect、new-defect、semantic 和 continuity 检查。退出条件为：原始缺陷已解决、新 P0=0、新 P1=0、无语义回归且 continuity 为 PASS。

只有通过质量门的版本才能进入 `edit_decisions`。
