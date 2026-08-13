# Video Analysis Gateway — Meta Skill

## When to Use

Run after every stage in `video-analysis-assets`, before writing a completed checkpoint
or asking for human approval.

## Dual-Engine Division of Labor（双引擎分工 — 架构原则）

图像语义理解与文本逻辑处理由两个引擎分工协作，效率更高、更准确：

1. **图像语义引擎（本地）**：`minicpm_video_understand`（ollama + openbmb/minicpm-v4.6，127.0.0.1:11434，全程本地不上传）。
   职责：逐帧 8 维画面描述（主体/动作/场景/构图/摄影/色彩特效/字幕转录/剧情推断），输出结构化文本笔记。
   优先级：本地 MiniCPM-V > Agent Vision（回退）> 云端 Gemini/Qwen（需显式授权）。
2. **文本逻辑引擎（云端）**：`semantic_analyzer`（DeepSeek-v4-flash，读 ~/.hellollm/config.json，仅文本外发）。
   职责：把 VLM 文本笔记做逻辑整合——叙事弧线起承转合、主题归纳、人物关系、经典时刻、批判性评价、报告正文。
3. **数据流**：图像 →（本地 VLM 8 维描述）→ 文本证据 →（deepseek 逻辑分析）→ 结构化语义分析 → 报告/资产。
   图像绝不外发；文本可外发（intake 隐私契约明示）。
4. **长视频分块**：VLM 描述总量超单次上下文时，按时间分块喂给 deepseek，再合并（scripts_semantic.py 模式）。

## Inputs

- Pipeline manifest stage definition
- Current artifact
- Required upstream artifacts
- ToolResult records
- Decision and cost logs
- `review_focus` and `success_criteria`

## Decision Model

| Decision | Meaning |
|---|---|
| PASS | Schema-valid, evidence-complete, no critical defect |
| REVISE | Owning stage can correct the artifact without new user input |
| BLOCK | Missing source, permission, dependency, budget or irrecoverable evidence |

## Review Sequence

1. Validate JSON Schema and required files.
2. Verify timestamps, IDs, hashes and provenance.
3. Test stage-specific hard criteria.
4. Sample evidence directly; do not trust summaries alone.
5. Search for hidden assumptions and unlabeled uncertainty.
6. Check cross-artifact consistency.
7. Assign defects to the earliest owning stage.
8. Produce a structured review artifact using `prompts/gateway.prompt.md`.
9. Write checkpoint status: completed, awaiting_human or failed.

## Severity

- Critical: wrong source, fabricated evidence, identity merge, timebase corruption,
  secret exposure, missing mandatory modality, invalid schema.
- Major: significant coverage gap, unsupported narrative claim, poor transcript,
  broken asset consistency.
- Minor: wording, formatting, optional metadata or non-blocking organization.

## Common Pitfalls

- Passing a polished report whose evidence links are missing.
- Using human approval to waive a technical integrity defect.
- Fixing the artifact during review and losing traceability.
- Sending back to the immediately previous stage rather than the owning stage.
