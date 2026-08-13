# 场景总监 — 脚本转视频

负责指南中的 Phase 03-07。生成 `scene_plan`、`shot_contracts`、prompts、reference manifest、semantic readiness 和逐镜头 routing。

## Phase 03 — 场景与镜头

分配稳定的 Episode/Scene/Shot/Keyframe ID。每个镜头只能包含一个主要动作、一个主要摄影机运动、最多两个环境运动，以及开始/动作/结束状态、固定/允许/禁止变量和前后接口。任何出现两个或更多过载信号的镜头都必须拆分。

## Phase 04 — 资产与参考资料

为每个角色、场景、道具和参考资料分配唯一 ID。每个参考资料都要声明 role（`identity`、`style`、`scene_appearance`、`topology`、`composition`、`start`、`end`、`keyframe`、`audio` 或 `video`）、priority、scope 和 inheritance boundary。检测并报告冲突。

## Phase 05 — 语义就绪状态

检查主题/母题/功能一致性、ID、参考资料角色、状态、锁定项、接口、Model 能力和文件可用性。只有当所有硬字段完整且无冲突时才可 `PASS`。缺失事实应标记为 `BLOCKED`；不兼容输入应标记为 `FAIL`。在通过前不得编译自由形式 prompt。

## Phase 06 — 逐镜头路由

使用实时 registry 信息，为每个镜头选择 T2V、I2V、keyframes、multimodal 或 post-production。遵守已批准的 Provider/Model。fallback 只能作为提案；切换需要用户批准并修订 decision log。

## Phase 07 — 提示词编译

按以下顺序编译原子化、可见、可测量的指令：function、references、subject、scene、start、action、end、environment、camera、fixed、allowed、forbidden、interfaces、acceptance。每条硬指令都必须映射到一个质量门检查项。保存 prompt 版本和哈希。

只有当 Phase 03-07 全部通过时才能退出。本阶段需要人工批准；将 checkpoint 写为 `awaiting_human` 并结束当前回合。
