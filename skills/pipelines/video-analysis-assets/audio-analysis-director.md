# Audio Analysis Director — Video Analysis Assets Pipeline

## When to Use

Use this skill only for stage `audio_music_analysis` of `video-analysis-assets`.
Its purpose is: 将语音、音乐、环境声和音效分层，分析节拍、配器、情绪弧线及其叙事功能。

## Prerequisites

| Resource | Requirement |
|---|---|
| `media_inventory` | Must exist or be explicitly marked unavailable |
| `audio_probe` | Must exist or be explicitly marked unavailable |
| `audio_energy` | Must exist or be explicitly marked unavailable |
| Gateway | Read `skills/meta/video-analysis-gateway.md` |
| Prompt | Read `prompts/audio-analysis.prompt.md` |

## Inputs

media_inventory

## Produces

`audio_music_analysis`

## Tools

| Tool | Role |
|---|---|
| `audio_probe` | required/planned |
| `audio_energy` | optional/fallback |
| `audio_source_separator` | optional/fallback |
| `music_analyzer` | optional/fallback |

Do not call adapter classes directly when a selector or aggregate OpenMontage tool exists.

## Process

1. 运行 audio_probe 获取采样率、声道、响度、峰值、静音区与削波。
2. 用 Demucs 类 source separator 分离 speech/music/effects；保留原轨与分轨映射。
3. 计算 BPM、节拍点、调性候选、段落边界、能量包络和动态范围。
4. 按时间段识别配器、风格、情绪、速度、密度与音色。
5. 识别转场音、冲击音、环境声、拟音和静音的叙事作用。
6. 将音乐变化点与 scene_id 对齐，标记 build/drop/resolve/hold。
7. 不得仅凭听感断言曲名或版权状态；只记录可验证元数据和相似风格。
8. 低信噪比或语音串音时记录 separation_quality 并降级置信度。

## Prompt Contract

Read and apply `prompts/audio-analysis.prompt.md`. The prompt is a schema-production contract,
not optional inspiration. Store the rendered prompt, model/backend, parameter values,
input evidence IDs and output hash in the decision log.

## Gateway — G3 音频分析可信度

### Acceptance checklist

- [ ] 音频分段覆盖完整时长且无重叠/缺口异常。
- [ ] 节拍、能量峰值与听感抽检基本一致。
- [ ] 音乐/语音/音效来源及算法参数可追踪。
- [ ] 所有音乐语义结论附时间区间与置信度。

### Send-back rule

分轨质量差时更换模型/参数；关键音乐信息不可判定时保留 unknown，不得编造。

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

1. Validate `audio_music_analysis` against its artifact schema.
2. Run `meta/video-analysis-gateway`.
3. Write checkpoint with artifact, review, cost snapshot and decision log.
4. Stop at the human gate when `human_approval_default` is true.

## Common Pitfalls

- Replacing deterministic measurements with LLM estimates.
- Writing fluent conclusions without evidence references.
- Silently choosing a cloud backend despite local-only mode.
- Repairing upstream defects inside the current stage instead of sending back.
- Losing raw/normalized variants or overwriting source material.
