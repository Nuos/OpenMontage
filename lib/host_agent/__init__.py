"""Host-Agent protocol layer for OpenMontage.

Implements the Host-Agent-first execution protocol (from the AIMontage
Host-Agent-first design): a deterministic kernel (state machine + revision
checkpoints + validators + approval) that a host user agent drives through
a stable CLI — host-preflight, next-stage, prepare-stage, tool-menu,
invoke-tool, submit-stage, approve-stage, project-status.

Boundary: the host agent decides HOW to complete a stage; the kernel decides
whether a transition is legal and whether a submitted result is valid. The
protocol layer is additive — it does not mutate the legacy checkpoint
system (lib/checkpoint.py) that the Backlot board reads.

NOTE: the CLI module is intentionally NOT imported here — `python -m
lib.host_agent.cli` must execute it fresh (importing it in __init__ triggers
a runpy re-execution warning).
"""

from lib.host_agent import (
    context_handoff,
    policies,
    stage_result,
    state_machine,
    task_envelope,
    tool_menu,
)

__all__ = [
    "context_handoff",
    "policies",
    "stage_result",
    "state_machine",
    "task_envelope",
    "tool_menu",
]
