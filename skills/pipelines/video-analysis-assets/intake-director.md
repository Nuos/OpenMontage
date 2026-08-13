# Intake Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `intake` of `video-analysis-assets`.
Its purpose is: 把链接与本地文件统一为可追踪的 Source Contract，锁定分析深度、版权/权限声明、预算与隐私策略。

## Prerequisites

| Resource | Requirement |
|---|---|
| `schemas/artifacts/source_intake.schema.json` | Must exist or be explicitly marked unavailable |
| `tools/analysis/video_downloader.py` | Must exist or be explicitly marked unavailable |
| `tools/analysis/video_analyzer.py` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/intake.prompt.md` |

## Inputs

用户请求、URL 或本地视频路径、分析范围、输出语言

## Produces

`source_intake`

## Tools

| Tool | Role |
|---|---|
| `video_downloader` | required/planned |
| `video_analyzer` | optional/fallback |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Process

1. 识别 source_type：youtube/shorts/instagram/tiktok/other_url/local_file。
2. 记录原始 URL 或本地绝对路径；生成 project_id 与输入指纹。
3. 确认用户要做的是“分析并抽取资产”，不是剪辑、翻译或仿制生产。
4. 锁定 analysis_depth：standard 或 deep；长视频默认先做抽样预检。
5. 记录输出语言、是否保留原台词、是否需要说话人分离。
6. 记录本地优先策略、是否允许云端上传、预算上限与敏感内容处理。
7. 执行依赖预检：FFmpeg/ffprobe、yt-dlp、Python 包、磁盘空间。
8. 创建 projects/<project_id>/ 目录与 pipeline 初始 checkpoint。

## Prompt Contract

Read and apply `prompts/intake.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G0 输入可执行性

### Acceptance checklist

- [ ] source_intake 通过 JSON Schema。
- [ ] 来源可访问或本地文件存在。
- [ ] 云端上传权限明确；未明确时保持 local_only。
- [ ] 项目目录、输入指纹和检查点已创建。

### Send-back rule

输入不可访问、权限不明、格式不支持时 BLOCK；返回用户补充来源或切换本地分析。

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

1. Validate `source_intake` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
