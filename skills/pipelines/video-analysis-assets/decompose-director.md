# Decompose Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `decompose` of `video-analysis-assets`.
Its purpose is: 复用 OpenMontage 的 VideoAnalyzer 和原子分析工具，生成帧、镜头、音轨、字幕和元数据清单。

## Prerequisites

| Resource | Requirement |
|---|---|
| `source_intake` | Must exist or be explicitly marked unavailable |
| `schemas/artifacts/media_inventory.schema.json` | Must exist or be explicitly marked unavailable |
| `tools/analysis/video_analyzer.py` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/decompose.prompt.md` |

## Inputs

source_intake

## Produces

`media_inventory`

## Tools

| Tool | Role |
|---|---|
| `video_analyzer` | required/planned |
| `scene_detect` | optional/fallback |
| `frame_sampler` | optional/fallback |
| `transcriber` | optional/fallback |
| `transcript_fetcher` | optional/fallback |
| `audio_probe` | optional/fallback |
| `audio_energy` | optional/fallback |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Process

1. 用 ffprobe 记录容器、编码、分辨率、帧率、时长、音轨、字幕轨。
2. URL 输入由 video_downloader/yt-dlp 下载或提取元数据；本地输入只建立受控引用。
3. 运行 video_analyzer(deep)，取得 scenes、keyframes、transcript、audio_energy。
4. 运行 scene_detect；对快速剪辑视频调高采样密度并记录阈值。
5. 按镜头边界、中点和运动峰值抽取关键帧；保留 timestamp 与 scene_id。
6. 抽取原始音频 WAV；若存在多音轨，分别编号并保留语言/声道信息。
7. 优先抓取原字幕；缺失时执行本地 ASR；保留 SRT/VTT/JSON 三种结构化结果。
8. 计算 SHA-256、文件大小与 provenance；禁止覆盖原始输入。
9. 写 media_inventory.json 与 extraction_log.json。

## Prompt Contract

Read and apply `prompts/decompose.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G1 拆解完整性

### Acceptance checklist

- [ ] 视频时长与各分析结果最大时间戳误差 ≤ 0.5 秒。
- [ ] 每个 scene 至少有一个代表帧；快速场景有额外采样。
- [ ] 音轨和字幕来源、语言、生成方式可追踪。
- [ ] 所有产物存在、非空、哈希可复验。

### Send-back rule

帧、音频或字幕任一关键模态缺失时 REVISE；无法恢复则标记 degraded_mode 并要求审批。

## Self-Evaluation

| Dimension | 1 | 3 | 5 |
|---|---|---|---|
| Evidence | Missing/untraceable | Partial references | Every conclusion traceable |
| Schema | Invalid | Valid with weak optional fields | Valid and complete |
| Coverage | Major gaps | Core content covered | Full declared scope covered |
| Uncertainty | Hidden guesses | Some labels | All uncertainty explicit |
| Reproducibility | No versions/params | Partial log | Full versions, params, hashes |

A stage may request PASS only when no dimension scores below 4 and all hard acceptance
criteria are satisfied.

## Submit

1. Validate `media_inventory` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
