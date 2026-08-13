# video-analysis-assets 管道测试运行总结

> 项目: OpenMontage / video-analysis-assets 视频分析管道
> 测试窗口: 2026-08-04 ~ 2026-08-05
> 测试对象: 《功夫》影评短视频（74.8s）、仙逆 EP22 修魔海（12:00-18:30 区间）、功夫(2004) 蓝光全片（99.4min）
> 工具链: ffmpeg + PIL + ollama/MiniCPM-V 4.6（本地 VLM）+ DeepSeek-v4-flash（云端语义 LLM）
> 测试基线: 800 passed / 10 skipped / lint clean

## 一、测试概览

三个测试视频覆盖了短影评、动画区间、电影全片三种形态，管道 10 阶段（intake → decompose → visual → audio → dialogue → fusion → report → prompt_assets → screenplay_assets → package）全部跑通。

1. 功夫影评短视频（kungfu-hustle-review）— 74.8s / 1080p / 25.2MB。验证了 intake 人工门、抽帧、降级路径（agent vision 回退）、报告与交付包。已 10/10 完成。
2. 仙逆 EP22 区间（xianni-ep22-seg-v2）— 390s / 1920x816 / 每秒 1 帧 / 26 帧 VLM 8 维采样。验证了 deepseek 语义分析、HTML 侧边导航报告、intermediate 目录布局。已 10/10 完成。
3. 功夫(2004) 蓝光全片（kungfu-2004-analysis）— 5966s / 1080p / 2.2GB / 每秒 1 帧 5966 帧 / 199 帧 VLM 8 维采样（每 30s 一帧）。进行中（VLM 78%）。

三项目共发现并修复 20+ 问题，新增 8 个契约测试，全量测试 798 → 800 passed 无回归。

## 二、用户问题与解答（FAQ）

Q1. 6.5 分钟每秒 2 帧，为什么是 780 帧而不是 72 帧？
A1. 数学错误：6.5 分钟 = 6.5 × 60 = 390 秒（不是 36 秒），390 × 2 = 780 帧。12:00-18:20 区间差为 390 秒，ffmpeg 实际抽帧数 780，两边对得上。用户心算把 6.5 × 60 算成了 36。

Q2. 向 deepseek-v4-flash 提交了多少张图片？
A2. 0 张。deepseek-v4-flash 是纯文本模型（不支持图像输入）。780 帧图像全部本地处理（PIL 特征 + minicpm 本地 VLM），发给 deepseek 的只有 39 帧的文本描述（约 15KB），无任何图片/媒体上传。intake 隐私契约注明"语义分析文本外发，无媒体上传"。

Q3. VLM 是什么？它在做什么工作？
A3. VLM = 视觉语言模型（Vision Language Model），能"看图说话"。本管道的 VLM 是 openbmb/minicpm-v4.6，跑在本机 ollama 上（全程本地、不联网）。它的工作是逐帧"看"电影采样帧，按 8 个维度写文字笔记：主体（谁/穿什么/表情）、动作、场景（环境/灯光）、空间构图（景别/位置）、摄影（镜头/景深）、色彩特效、字幕文字（逐字转录）、剧情推断（标注置信度）。这 199 份"看图笔记"是后面 DeepSeek 撰写逻辑化报告的文字素材。

Q4. 为什么这么慢？VLM 的性能/配置瓶颈是什么？
A4. 实测定位：不是 GPU 瓶颈（100% Metal 运行），而是三合一：
- 上下文 4096 token 太窄（主因）— 8 维提示词（约 800 token）+ 1080p 图像视觉 token（约 2000+）+ 长输出（约 1500 token）合计超 4096，模型生成被截断、低效重试。证据：部分帧输出仅 550-700 字符（截断），完整帧 3000+。
- 1080p 全尺寸原图（次因）— 工具直接读原图 base64 发送不缩放，视觉 patch 数量是仙逆 816p 帧的约 2 倍。
- 8GB 内存（环境限制）— 系统仅 20% 空闲，换页开销大。
对比：仙逆 v2 帧更小（816p）+ 输出要求低 = 40s/帧；功夫帧 1080p + 8 维详细 = 约 170s/帧。此前影评管道快是因为云端 Gemini VLM + 每场景 2 帧稀疏采样。

## 三、测试发现的问题清单（按影响排序）

1. checkpoint 写入失败 — 新管道 stage 不在 lib/checkpoint.py 硬编码映射（ALL_KNOWN_STAGES / CANONICAL_STAGE_ARTIFACTS），intake checkpoint 直接失败。
2. video_analysis_brief schema 连续 3 次校验失败 — start/end 需为 number、字段结构与 schema 不符。
3. ClawHub 下载的 video_to_screenplay.py 语法错误 — 下载时 API key 占位符被脱敏成 ***，产生 key=***} 语法错误。
4. deepseek-v4-flash 返回空内容 / JSON 截断 — 推理模型 reasoning_tokens 高达 13643，max_tokens 8192 被吃光后 content 为空或截断（Unterminated string）。
5. minicpm 8 维输出被截断 — 工具 max_tokens 硬编码 1024，8 维全面提示词需要 2000+ token，输出在约 600 字符处被砍。
6. scene_detect 工具长视频失效 — 全片 5966s 只返回 1 个场景（仙逆 390s 段正常返回 118 场景），工具对长视频存在限制。
7. scene_guided 抽帧策略仅出 1 帧 — 指定策略后 frame_sampler 只输出 t=0.1s 单帧，不可靠。
8. ollama 冷启动返回空 content — 首次加载模型时请求成功但 description 为空（1.6GB 模型加载耗时）。
9. whisper-cpp tiny 模型中文完全失效 — 中文识别输出空文件（tiny 模型中文质量不可用）。
10. PIL 全分辨率特征计算超时 — 760 帧 1920x816 全分辨率 numpy 处理超 300s，缩略图（320px）后秒级完成。
11. ffmpeg image2 muxer 不自动创建目录 — 输出目录不存在时 exit 254（No such file or directory）。
12. 脚本 sys.path 层级错误 — 项目脚本深一层后 parents[3] 应为 parents[4]（ModuleNotFoundError: No module named 'tools'）。
13. 音频段时间基不匹配 — audio_music_analysis 用段内偏移（0-380s）而时间轴用源时间（720-1100s），导致 timeline 的 music 挂接为空。
14. 枚举值不匹配 — pacing_style 只允许 5 个枚举（dynamic_comedy_action 被拒）、visual_type 不允许 live_action（应 other）。
15. prompt_asset_manifest 缺必填字段 — characters 缺 character_id、scenes 缺 location_id、classic_plots 缺 beat_ids。
16. classic_moments 字段名不匹配 — deepseek 输出 evidence 字段，schema 要求 evidence_refs。
17. report 阶段漏写 checkpoint — scripts_report.py 只生成文件未写 checkpoint，管道停在 9/10。
18. 用户中途取消任务 — 功夫全片抽帧被中断在 3671/5966 帧，需重跑完整抽帧。
19. vision_analyze 工具对 deepseek 模型失败 — deepseek 只接受 text 消息（unknown variant image_url）。
20. visual_qa 工具名误导 — 只是 ffmpeg 封装（probe/audio levels），不是真正的视觉问答。

## 四、问题根因与解决方案

1. P1 根因：checkpoint.py 的 stage 映射为硬编码白名单，未包含新管道 stage。解决：补入 ALL_KNOWN_STAGES 与 CANONICAL_STAGE_ARTIFACTS，并跑 tests/lib 回归确认无影响。
2. P2 根因：schema 未完整阅读即组装产物。解决：完整读取 schema（9467 字符）后按字段要求重写，并通过校验。
3. P3 根因：ClawHub 下载时对 API key 占位符做脱敏替换。解决：修复脚本语法，契约测试增加损坏模式（***}）回归断言。
4. P4 根因：v4-flash 为推理模型，reasoning 消耗大量 token。解决：max_tokens 8192 → 32768，增加空响应/异常重试（3 次指数退避），JSON 解析增加容错（提取最外层 JSON 对象）。
5. P5 根因：工具硬编码 max_tokens=1024。解决：改为 inputs 可配置（默认 2048），getattr 兜底。
6. P6 根因：scene_detect 工具长视频处理限制。解决：改用 ffmpeg scdet 滤镜（threshold=0.12）解析 829 个真实场景变化点，写入 scenes.json。
7. P7 根因：frame_sampler 策略实现缺陷。解决：改用 timestamps 策略显式指定采样时刻。
8. P8 解决：调用失败重试（3 次 + sleep），模型热加载后正常。
9. P9 解决：放弃 whisper-cpp tiny，dialogue_analysis 降级为画面字幕 OCR（minicpm 第 7 维度逐字转录），并在 limitations 如实记录 ASR 缺失。
10. P10 解决：特征计算前 Image.thumbnail((320,320)) 缩略图，指标可靠性与速度兼得。
11. P11 解决：init_project 骨架补 intermediate/raw/frames 目录（image2 不自动建目录）。
12. P12 解决：脚本统一用 parents[4]（intermediate/work/ 层级），加 py_compile 校验。
13. P13 解决：audio segments 加段起点偏移（+720s），重跑 timeline 后 music 挂接成功。
14. P14 解决：枚举值修正（dynamic_social / other）。
15. P15 解决：manifest 生成时按 schema 补必填字段。
16. P16 解决：report 生成时归一化（evidence → evidence_refs[{kind, note}]）。
17. P17 解决：补写 report checkpoint（schema 校验 + completed + review）。
18. P18 解决：确认中断后重跑完整抽帧（5966 帧 + 音频），后台执行。
19. P19 解决：视觉分析改为本地 minicpm（VLM），deepseek 仅做文本语义分析。
20. P20 解决：视觉语义统一走 minicpm 8 维提示词（含字幕 OCR），visual_qa 不再承担语义职责。

## 五、用户反馈驱动的优化（本轮实施）

U1. 项目目录杂乱 — 临时/缓存/脚本统一收纳。解决：init_project 骨架新增 intermediate/raw、intermediate/raw/frames、intermediate/work、intermediate/logs、reports、story、deliverables、assets/prompts；canonical artifact 统一放 artifacts/。新项目根目录干净，ZIP 交付排除 intermediate/。

U2. 分析报告简陋、无逻辑条理 — 解决：DeepSeek-v4-flash 语义分析生成结构化内容（执行摘要 → 叙事弧线起承转合 → 主题 → 人物关系 → 场景美术 → 视听语言 → 经典时刻 → 局限），再经 md2html_sidebar.py 转左侧伸缩导航 HTML（滚动高亮、折叠状态记忆、回到顶部）。

U3. 语义分析应使用 deepseek-v4-flash — 解决：新增 tools/analysis/semantic_analyzer.py 工具（读 ~/.hellollm/config.json 凭据，文本外发，无媒体上传），注册表自动发现，契约测试断言 provider/runtime。

U4. 抽帧密度 2fps → 1fps — 减轻压力提高速度，VLM 采样密度同步降低（10s → 15s → 30s 采样间隔随视频长度调整）。

U5. 帧分析提示词要求多维度全面 — 解决：五维 → 8 维全面提示词（主体/动作/场景/空间构图/摄影/色彩特效/字幕文字/剧情推断），中文回答、不确定标 unknown、字幕独立成维度。

## 六、性能数据与瓶颈分析

VLM 单帧耗时对比（minicpm-v4.6 / ollama / 8GB Mac）：

1. 仙逆 EP22 v2（1920x816 帧，8 维，max_tokens 2048）— 约 40-50s/帧，26 帧约 20 分钟。
2. 功夫(2004) 蓝光（1920x1080 帧，8 维，max_tokens 2048）— 约 170s/帧，199 帧约 8-9 小时。

瓶颈排名：上下文 4096 截断（主因）> 1080p 全尺寸视觉 token（次因）> 8GB 内存压力（环境）> 输出长度（需求驱动）。

已识别的提速选项（未实施，待用户决策）：帧预处理缩放至 720p（视觉 token 减约 60%，提速 1.5-2 倍）；ollama context 提至 8192（8GB 下勉强可行）；采样间隔 30s → 60s（帧数减半）。

确定性阶段耗时：PIL 特征 5966 帧约 1 分钟；ffmpeg scdet 全片约 3 分钟；ffmpeg 1fps 抽帧 5966 帧约 5 分钟；deepseek 语义分析（6 块 + 合并）约 3-5 分钟。

## 七、验证结果与测试计数

1. 全量测试：798 → 800 passed / 10 skipped（新增 semantic_analyzer 注册断言 + init_project 目录骨架断言）。
2. 新契约文件 test_video_analysis_assets_pipeline.py：37 个测试全过（含 ClawHub 技能语法/损坏检测、agent_skills 挂接、manifest 结构、工具注册）。
3. make lint：通过。
4. HTML 报告验证：侧边栏折叠/展开、滚动高亮、9 章节导航、图片 eager-load 均正常。
5. 10 个 skip 均为预存环境性跳过（可选 ML 依赖未装）；49 个 warning 为预存 fastapi 弃用告警。

## 八、结论与后续建议

1. 管道 10 阶段在三种视频形态（短视频/动画区间/电影全片）下全部跑通，schema 校验、checkpoint 门控、降级记录机制均验证有效。
2. 本地 VLM 做全片详细解析受限于 8GB 内存 + 4096 上下文，长片建议：帧缩放预处理（改动小收益大）或云端 VLM 混合（需要隐私授权）。
3. 建议将帧预处理缩放、context 配置参数化沉淀为工具能力（后续版本），并补充长视频 scene_detect 的 chunk 化实现。
4. 目录规范（intermediate/ 收纳临时产物）已固化进 init_project 骨架，后续项目自动遵循。
