"""CLI smoke tests for the Host-Agent protocol commands.

Runs the actual argparse CLI against a real initialized project and checks
the JSON output shape. This verifies the command map end to end without
needing a live provider.
"""

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from lib.checkpoint import init_project  # noqa: E402
from lib.host_agent.cli import main  # noqa: E402
from lib.host_agent.state_machine import claim_stage  # noqa: E402
from lib.pipeline_loader import get_stage_order, load_pipeline_readonly  # noqa: E402
from tests.host_agent.conftest import (  # noqa: E402
    minimal_brief,
    minimal_generation_workflow,
    write_artifact,
)

PIPELINE = "script-to-video"


@pytest.fixture
def cli_project(tmp_path, monkeypatch):
    # Point the CLI at a temp projects root (lib/paths.py honors the env var).
    monkeypatch.setenv("OPENMONTAGE_PROJECTS_DIR", str(tmp_path))
    pid = "cli-test-project"
    project_dir = init_project(
        pid, title="CLI Test", pipeline_type=PIPELINE, pipeline_dir=tmp_path
    )
    return project_dir, pid


def _run(args):
    """Run the CLI and capture stdout JSON (prints via print())."""
    import io
    from contextlib import redirect_stdout

    buf = io.StringIO()
    with redirect_stdout(buf):
        main(args)
    return buf.getvalue()


def test_host_preflight(cli_project):
    out = _run(["host-preflight"])
    report = json.loads(out)
    assert report["protocol_version"] == "1.0"
    assert "script-to-video" in report["pipelines"]["names"]
    assert report["check"] == "preflight"


def test_next_stage_before_any_work(cli_project):
    project_dir, pid = cli_project
    out = _run(["next-stage", "--project", pid])
    report = json.loads(out)
    manifest = load_pipeline_readonly(PIPELINE)
    order = get_stage_order(manifest)
    assert report["next_stage"] == order[0]
    assert report["project_id"] == pid


def test_prepare_stage_via_cli(cli_project):
    project_dir, pid = cli_project
    out = _run(["prepare-stage", "--project", pid, "--stage", "idea"])
    envelope = json.loads(out)
    assert envelope["stage"] == "idea"
    assert envelope["stage_run_id"].startswith("run-")
    assert envelope["skills"]["director"].endswith("idea-director")
    # The claim is durable — project-status sees it.
    out2 = _run(["project-status", "--project", pid])
    status = json.loads(out2)
    idea_state = next(s for s in status["per_stage"] if s["stage"] == "idea")
    assert idea_state["status"] == "in_progress"


def test_tool_menu_via_cli(cli_project):
    project_dir, pid = cli_project
    out = _run(["tool-menu", "--project", pid, "--stage", "assets"])
    menu = json.loads(out)
    assert menu["stage"] == "assets"
    assert "video_selector" in menu["tools_declared"]
    # Registry annotates each tool; unknown tool still listed as unregistered.
    names = {t["name"] for t in menu["tools"]}
    assert "video_selector" in names


def test_invoke_tool_unknown_rejected(cli_project):
    project_dir, pid = cli_project
    with pytest.raises(SystemExit):
        _run(["invoke-tool", "--project", pid, "--tool", "no_such_tool", "--params-json", "{}"])


def test_submit_stage_requires_result_file(cli_project):
    project_dir, pid = cli_project
    with pytest.raises(SystemExit):
        _run(["submit-stage", "--project", pid])


def test_approve_stage_requires_awaiting_human(cli_project):
    project_dir, pid = cli_project
    # idea is in_progress only (never submitted) -> approve must fail.
    _run(["prepare-stage", "--project", pid, "--stage", "idea"])
    with pytest.raises(SystemExit):
        _run(["approve-stage", "--project", pid, "--stage", "idea"])


def test_unknown_command_rejected():
    with pytest.raises(SystemExit):
        _run(["frobnicate"])


def test_missing_project_rejected():
    with pytest.raises(SystemExit):
        _run(["next-stage", "--project", "does-not-exist"])
