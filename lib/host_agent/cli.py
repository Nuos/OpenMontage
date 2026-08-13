"""Host-Agent protocol CLI for OpenMontage.

Implements the command map from the Host-Agent-first protocol design:

    host-preflight     Report pipeline/skills/tools/provider/schema health
    next-stage         Return the next legal stage from durable state
    prepare-stage      Claim a stage and build its Task Envelope
    tool-menu          Compact allowed tool contracts for a stage
    invoke-tool        Invoke one registered tool, persist provenance
    submit-stage       Submit a StageResult; kernel validates and decides
    approve-stage      Record explicit human approval (awaiting_human only)
    project-status     Current state, blockers, artifacts, next action

Usage: python -m lib.host_agent.cli <command> [options]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Optional

from lib.paths import PROJECTS_DIR
from lib.pipeline_loader import load_pipeline_readonly, list_pipelines

# Project marker + canonical artifact dir (mirrors lib/checkpoint.py).
PROJECT_MARKER_FILENAME = "project.json"


def _project_dir(project_id: str) -> Path:
    # Resolve the projects root at call time so tests/staging can override
    # via OPENMONTAGE_PROJECTS_DIR without re-importing modules.
    root = Path(os.environ.get("OPENMONTAGE_PROJECTS_DIR") or PROJECTS_DIR)
    return root / project_id


def _project_meta(project_dir: Path) -> dict[str, Any]:
    marker = project_dir / PROJECT_MARKER_FILENAME
    if not marker.exists():
        raise SystemExit(
            f"Project {project_dir.name!r} not initialized (missing {PROJECT_MARKER_FILENAME}). "
            "Initialize it first (python -c \"from lib.checkpoint import init_project; ...\")."
        )
    with open(marker) as f:
        return json.load(f)


def _resolve_project(
    project_id: Optional[str], args: argparse.Namespace
) -> tuple[Path, dict[str, Any]]:
    pid = project_id or getattr(args, "project_id", None)
    if not pid:
        raise SystemExit("Missing project id (--project <id> or positional)")
    return _project_dir(pid), _project_meta(_project_dir(pid))


def _pipeline_from_meta(meta: dict[str, Any]) -> str:
    return meta.get("pipeline_type") or meta.get("pipeline") or "script-to-video"


def _manifest_and_order(meta: dict[str, Any], pipeline: Optional[str] = None):
    from lib.pipeline_loader import get_stage_order

    pipeline = pipeline or _pipeline_from_meta(meta)
    manifest = load_pipeline_readonly(pipeline)
    return manifest, get_stage_order(manifest)


def _out(data: Any) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_host_preflight(args: argparse.Namespace) -> None:
    """Report pipeline, skills, tools, providers, and schema health."""
    from tools.tool_registry import registry

    pipelines = sorted(list_pipelines())
    registry.discover()
    summary = registry.provider_menu_summary() if hasattr(registry, "provider_menu_summary") else {}
    try:
        summary = registry.provider_menu_summary()
    except Exception as exc:
        summary = {"error": str(exc)}

    skills_ok = True
    skills_error: Optional[str] = None
    try:
        from lib.pipeline_loader import load_pipeline_readonly

        for name in pipelines[:5]:  # probe a representative sample
            m = load_pipeline_readonly(name)
            for s in m.get("stages", []):
                if not s.get("skill"):
                    continue
    except Exception as exc:
        skills_ok = False
        skills_error = str(exc)

    report = {
        "protocol_version": "1.0",
        "pipelines": {
            "total": len(pipelines),
            "names": pipelines,
        },
        "registry": summary,
        "skills": {"probe_ok": skills_ok},
        "check": "preflight",
        "healthy": bool(summary) and skills_ok,
    }
    if not skills_ok:
        report["skills"]["error"] = skills_error
    _out(report)


def cmd_next_stage(args: argparse.Namespace) -> None:
    """Return the next legal stage from durable protocol state."""
    from lib.host_agent.state_machine import get_next_stage, project_status

    project_dir, meta = _resolve_project(args.project_id, args)
    _, stage_order = _manifest_and_order(meta, args.pipeline)
    nxt = get_next_stage(project_dir, stage_order)
    status = project_status(project_dir, stage_order)
    _out(
        {
            "project_id": meta["project_id"],
            "pipeline": _pipeline_from_meta(meta),
            "next_stage": nxt,
            "stage_rail": stage_order,
            "per_stage": status["stages"],
        }
    )


def cmd_prepare_stage(args: argparse.Namespace) -> None:
    """Claim a stage and build its Task Envelope."""
    from lib.host_agent.task_envelope import build_stage_envelope

    project_dir, meta = _resolve_project(args.project_id, args)
    if not args.stage:
        raise SystemExit("prepare-stage requires --stage <name>")
    manifest, _ = _manifest_and_order(meta, args.pipeline)
    envelope = build_stage_envelope(
        project_dir,
        manifest,
        args.stage,
        pipeline=_pipeline_from_meta(meta),
        project_id=meta["project_id"],
        lease_owner=args.lease_owner or "host-agent",
    )
    _out(envelope)


def cmd_tool_menu(args: argparse.Namespace) -> None:
    """Return compact allowed tool contracts for a stage."""
    from lib.host_agent.tool_menu import tool_menu_for_stage

    project_dir, meta = _resolve_project(args.project_id, args)
    if not args.stage:
        raise SystemExit("tool-menu requires --stage <name>")
    manifest, _ = _manifest_and_order(meta, args.pipeline)
    _out(tool_menu_for_stage(manifest, args.stage))


def cmd_invoke_tool(args: argparse.Namespace) -> None:
    """Invoke one registered tool and persist provenance."""
    from lib.host_agent.tool_menu import invoke_tool

    project_dir, meta = _resolve_project(args.project_id, args)
    if not args.tool:
        raise SystemExit("invoke-tool requires --tool <name>")
    params: dict[str, Any] = {}
    if args.params_json:
        try:
            params = json.loads(args.params_json)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"--params-json is not valid JSON: {exc}")
    if not isinstance(params, dict):
        raise SystemExit("--params-json must decode to a JSON object")
    result = invoke_tool(project_dir, args.tool, params)
    if not result["ok"]:
        sys.exit(f"tool failed: {result['error']}")
    _out(result)


def cmd_submit_stage(args: argparse.Namespace) -> None:
    """Submit a StageResult; the kernel validates facts and decides outcome."""
    from lib.host_agent.stage_result import submit_stage

    project_dir, meta = _resolve_project(args.project_id, args)
    if not args.result_file:
        raise SystemExit("submit-stage requires --result <path-to-stage-result.json>")
    result_path = Path(args.result_file)
    if not result_path.exists():
        raise SystemExit(f"StageResult file not found: {result_path}")
    with open(result_path) as f:
        result = json.load(f)
    manifest, stage_order = _manifest_and_order(meta, args.pipeline)
    try:
        report = submit_stage(
            project_dir,
            result,
            project_id=meta["project_id"],
            pipeline=_pipeline_from_meta(meta),
            manifest=manifest,
            stage_order=stage_order,
        )
    except Exception as exc:
        raise SystemExit(f"submit-stage rejected: {exc}")
    _out(report)


def cmd_approve_stage(args: argparse.Namespace) -> None:
    """Record explicit human approval (awaiting_human -> completed)."""
    from lib.host_agent.state_machine import approve_stage

    project_dir, meta = _resolve_project(args.project_id, args)
    if not args.stage:
        raise SystemExit("approve-stage requires --stage <name>")
    state = approve_stage(
        project_dir,
        args.stage,
        approver=args.approver or "human",
        comment=args.comment,
    )
    _out({"stage": args.stage, "approved": True, "state": state})


def cmd_project_status(args: argparse.Namespace) -> None:
    """Return current state, blockers, artifacts, and next action."""
    from lib.host_agent.state_machine import project_status

    project_dir, meta = _resolve_project(args.project_id, args)
    manifest, stage_order = _manifest_and_order(meta, args.pipeline)
    status = project_status(project_dir, stage_order)
    artifacts = []
    artifacts_dir = project_dir / "artifacts"
    if artifacts_dir.exists():
        artifacts = sorted(p.name for p in artifacts_dir.glob("*.json"))
    _out(
        {
            "project_id": meta["project_id"],
            "pipeline": _pipeline_from_meta(meta),
            "next_stage": status["next_stage"],
            "per_stage": status["stages"],
            "blocked_stages": status["blocked_stages"],
            "artifacts": artifacts,
        }
    )


# ---------------------------------------------------------------------------
# Argument plumbing
# ---------------------------------------------------------------------------

COMMANDS = {
    "host-preflight": cmd_host_preflight,
    "next-stage": cmd_next_stage,
    "prepare-stage": cmd_prepare_stage,
    "tool-menu": cmd_tool_menu,
    "invoke-tool": cmd_invoke_tool,
    "submit-stage": cmd_submit_stage,
    "approve-stage": cmd_approve_stage,
    "project-status": cmd_project_status,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="openmontage-host",
        description="OpenMontage Host-Agent protocol CLI",
    )
    parser.add_argument("command", choices=sorted(COMMANDS), help="Host-Agent protocol command")
    parser.add_argument("--project", dest="project_id", help="Project id (projects/<id>)")
    parser.add_argument("--pipeline", help="Pipeline manifest name (defaults to project marker)")
    parser.add_argument("--stage", help="Stage name (prepare-stage / tool-menu / approve-stage)")
    parser.add_argument("--tool", help="Tool name (invoke-tool)")
    parser.add_argument("--params-json", help="JSON params for invoke-tool")
    parser.add_argument("--result", dest="result_file", help="StageResult JSON file (submit-stage)")
    parser.add_argument("--approver", help="Approver identity (approve-stage)")
    parser.add_argument("--comment", help="Approval comment (approve-stage)")
    parser.add_argument("--lease-owner", help="Lease owner label (prepare-stage)")
    return parser


def main(argv: Optional[list[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        COMMANDS[args.command](args)
    except SystemExit:
        raise
    except Exception as exc:
        print(f"ERROR [{args.command}]: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
