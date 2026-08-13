"""Tool menu and invoke-tool for the Host-Agent protocol.

``tool-menu --stage <stage>`` returns the compact, host-readable contract for
every tool a stage may use: name, capability, provider, runtime, status, and
availability — derived live from the registry, never hardcoded.

``invoke-tool`` executes one registered OpenMontage tool through the registry
and persists a provenance record (tool_run_id + provider/model + cost + error)
in the project's tool-run ledger, which submit-stage later verifies against
the StageResult's tool_run_ids.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from tools.tool_registry import registry

PROTOCOL_SCHEMA_DIR = Path(__file__).resolve().parent.parent.parent / "schemas" / "protocols"


def _load_protocol_schema(name: str) -> dict[str, Any]:
    with open(PROTOCOL_SCHEMA_DIR / f"{name}.schema.json") as f:
        return json.load(f)


def load_result_schema() -> dict[str, Any]:
    return _load_protocol_schema("host_stage_result")


def tool_menu_for_stage(manifest: dict[str, Any], stage: str) -> dict[str, Any]:
    """Return the allowed tool contracts for a stage, from the manifest.

    Combines required_tools, optional_tools, and tools_available declared in
    the stage definition, then annotates each from the live registry.
    """
    stage_cfg = next((s for s in manifest.get("stages", []) if s.get("name") == stage), None)
    if stage_cfg is None:
        raise ValueError(f"Stage {stage!r} not declared in pipeline manifest")

    declared: list[str] = []
    for key in ("required_tools", "optional_tools", "tools_available"):
        declared.extend(stage_cfg.get(key, []) or [])
    declared = list(dict.fromkeys(declared))

    registry.discover()
    tools: list[dict[str, Any]] = []
    unavailable: list[str] = []
    for name in declared:
        tool = registry.get(name)
        if tool is None:
            unavailable.append(name)
            tools.append(
                {
                    "name": name,
                    "status": "unregistered",
                    "available": False,
                    "reason": "not found in tool registry",
                }
            )
            continue
        info = tool.get_info() if hasattr(tool, "get_info") else {}
        try:
            tool_status = tool.get_status().value
        except Exception:
            tool_status = "unknown"
        tools.append(
            {
                "name": name,
                "capability": info.get("capability", getattr(tool, "capability", "")),
                "provider": info.get("provider", getattr(tool, "provider", "")),
                "runtime": info.get("runtime", getattr(tool, "runtime", "")),
                "status": tool_status,
                "available": tool_status == "available",
                "best_for": info.get("best_for", ""),
            }
        )

    return {
        "stage": stage,
        "tools_declared": declared,
        "tools": tools,
        "unavailable": unavailable,
        "count": {"total": len(tools), "available": sum(1 for t in tools if t.get("available"))},
    }


def invoke_tool(
    project_dir: Path,
    tool_name: str,
    params: dict[str, Any],
    *,
    tool_run_id: Optional[str] = None,
) -> dict[str, Any]:
    """Invoke one registered OpenMontage tool and persist provenance.

    Returns {tool_run_id, tool, ok, result_summary, error, provider, model, cost}.
    The tool_run_id is written to ``projects/<id>/tool_runs/<run_id>.json`` —
    the ledger submit-stage verifies against.
    """
    registry.discover()
    tool = registry.get(tool_name)
    if tool is None:
        raise ValueError(
            f"Tool {tool_name!r} is not registered. Run tool-menu to see what the "
            "stage allows, then check the registry."
        )

    run_id = tool_run_id or f"tr-{uuid.uuid4().hex[:12]}"
    started = datetime.now(timezone.utc).isoformat()
    error: Optional[str] = None
    result_summary: Any = None
    try:
        result = tool.execute(params)
        if result.success:
            data = result.data
            if isinstance(data, dict):
                result_summary = {
                    k: v for k, v in list(data.items())[:8]
                }
            else:
                result_summary = str(data)[:500]
        else:
            error = result.error or "tool returned success=False with no error detail"
    except Exception as exc:  # tool-level failure must not crash the ledger write
        error = f"{type(exc).__name__}: {exc}"

    info = tool.get_info() if hasattr(tool, "get_info") else {}
    record = {
        "tool_run_id": run_id,
        "tool": tool_name,
        "provider": info.get("provider", ""),
        "model": info.get("model", ""),
        "capability": info.get("capability", ""),
        "ok": error is None,
        "error": error,
        "result_summary": result_summary,
        "params_sanitized": {k: ("<redacted>" if any(s in k.lower() for s in ("key", "token", "secret", "password")) else v) for k, v in params.items()},
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    ledger_dir = project_dir / "tool_runs"
    ledger_dir.mkdir(parents=True, exist_ok=True)
    with open(ledger_dir / f"{run_id}.json", "w") as f:
        json.dump(record, f, indent=2)

    return {
        "tool_run_id": run_id,
        "tool": tool_name,
        "ok": error is None,
        "result_summary": result_summary,
        "error": error,
        "provider": info.get("provider", ""),
        "model": info.get("model", ""),
    }
