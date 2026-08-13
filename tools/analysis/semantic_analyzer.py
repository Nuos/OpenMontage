"""Semantic analysis via DeepSeek LLM (deepseek-v4-flash).

Turns raw evidence (VLM frame descriptions, burned-in subtitles, deterministic
visual features) into a structured, logically-ordered semantic analysis:
executive summary, narrative arc, themes, character relations, classic
moments, and critique sections — the input for the report stage.

Cloud backend: text-only payloads are sent to the DeepSeek API. No media
files are uploaded. Credentials are read from ~/.hellollm/config.json
({api_key, api_base, model}) — never from env vars, never persisted.
"""
import json
import urllib.request
from pathlib import Path

from tools.base_tool import BaseTool, ToolResult, ToolRuntime, ToolTier

DEFAULT_PROMPT = """你是资深影视/动画内容分析师。基于以下证据（VLM 逐帧描述、烧录字幕、确定性视觉特征），
产出一份结构化语义分析 JSON。要求：
1. 内容总结概括、有逻辑条理性：从事实→解读→评价分层；
2. 叙事弧线按时间顺序（起承转合）；
3. 主题/人物关系/经典时刻都要有证据引用（帧号或时间戳），不确定处明确标注 unknown；
4. 只输出合法 JSON（无 markdown 代码块包裹），结构如下：
{
  "executive_summary": "3-5句总览",
  "narrative_arc": [{"phase": "起/承/转/合", "interval": "720-780s", "key_events": [...], "evidence": [...]}],
  "themes": [{"theme": "...", "evidence": [...], "confidence": 0-1}],
  "character_relations": [{"relation": "...", "characters": [...], "evidence": [...], "confidence": 0-1}],
  "classic_moments": [{"title": "...", "start": 秒, "end": 秒, "summary": "...", "why_classic": "...", "evidence": [...]}],
  "critique_sections": [{"title": "...", "observed_facts": [...], "interpretation": "...", "evaluation": "..."}],
  "limitations": [...]
}

证据：
"""


class SemanticAnalyzer(BaseTool):
    name = "semantic_analyzer"
    description = "DeepSeek-v4-flash 语义分析：将 VLM 帧描述+字幕+视觉特征整合为结构化叙事/主题/人物/经典时刻分析"
    capability = "analysis"
    provider = "deepseek"
    runtime = ToolRuntime.API
    tier = ToolTier.ANALYZE
    dependencies: list[str] = []
    install_instructions = (
        "No install needed (stdlib urllib). Configure ~/.hellollm/config.json "
        "with {api_key, api_base, model}. Text-only payloads go to DeepSeek API."
    )

    def _load_credentials(self) -> dict:
        cfg = Path.home() / ".hellollm" / "config.json"
        if not cfg.exists():
            raise FileNotFoundError(f"credentials file missing: {cfg}")
        data = json.loads(cfg.read_text(encoding="utf-8"))
        api_key = data.get("api_key") or data.get("key")
        api_base = data.get("api_base", "https://api.deepseek.com").rstrip("/")
        model = data.get("model", "deepseek-v4-flash")
        if not api_key:
            raise RuntimeError("api_key not found in ~/.hellollm/config.json")
        return {"api_key": api_key, "api_base": api_base, "model": model}

    def _call_llm(self, prompt: str, creds: dict, temperature: float = 0.3, max_tokens: int = 32768) -> str:
        """Call DeepSeek chat completions with retry on empty/truncated output.

        v4-flash is a reasoning model: reasoning tokens can consume 10k+ of
        max_tokens, so 32768 is the safe ceiling for structured long output.
        Empty content or parse-failure signals are retried up to 3 times.
        """
        last_err = None
        for attempt in range(3):
            body = json.dumps({
                "model": creds["model"],
                "messages": [{"role": "user", "content": prompt}],
                "temperature": temperature,
                "max_tokens": max_tokens,
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{creds['api_base']}/chat/completions",
                data=body,
                headers={"Content-Type": "application/json",
                         "Authorization": f"Bearer {creds['api_key']}"},
            )
            try:
                with urllib.request.urlopen(req, timeout=600) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
            except Exception as exc:  # noqa: BLE001 - network/HTTP retried below
                last_err = exc
                import time
                time.sleep(3 * (attempt + 1))
                continue
            content = payload["choices"][0]["message"].get("content") or ""
            if content.strip():
                return content
            last_err = RuntimeError("empty content from deepseek (reasoning consumed max_tokens?)")
            import time
            time.sleep(3 * (attempt + 1))
        raise RuntimeError(f"deepseek returned no content after 3 attempts: {last_err}")

    def execute(self, inputs: dict) -> ToolResult:
        try:
            evidence_path = inputs.get("evidence_path")
            if evidence_path:
                evidence = Path(evidence_path).read_text(encoding="utf-8")
            else:
                evidence = inputs.get("evidence", "")
            if not evidence.strip():
                return ToolResult(False, error="no evidence provided")

            prompt = inputs.get("prompt_template") or DEFAULT_PROMPT
            temperature = float(inputs.get("temperature", 0.3))
            creds = self._load_credentials()
            raw = self._call_llm(prompt + evidence, creds, temperature)
            # strip code fences if present
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.strip("`").strip()
                if raw.startswith("json"):
                    raw = raw[4:].strip()
            try:
                analysis = json.loads(raw)
            except json.JSONDecodeError:
                # tolerant extraction: first balanced {...} block
                import re
                m = re.search(r"\{.*\}", raw, re.S)
                if not m:
                    raise ValueError(f"no JSON object in deepseek output ({len(raw)} chars)")
                analysis = json.loads(m.group(0))

            output_path = inputs.get("output_path")
            if output_path:
                Path(output_path).write_text(
                    json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")
            return ToolResult(True, data={
                "analysis": analysis,
                "provider": creds["model"],
                "output_path": output_path,
                "sections": {k: len(v) if isinstance(v, list) else 1
                             for k, v in analysis.items() if k != "executive_summary"},
            })
        except Exception as exc:  # noqa: BLE001 - tool boundary reports all failures
            return ToolResult(False, error=f"semantic_analysis failed: {exc}")


# Registry auto-discovery hook (module-level instance)
tool = SemanticAnalyzer()
