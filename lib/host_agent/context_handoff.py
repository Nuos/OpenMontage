"""Durable context handoff across stages (context_handoff.json).

Host agents are stateless across stage runs: the only things that persist
between stages are artifacts, checkpoints, the decision log, and this file.
User preferences, locked decisions, and cross-stage durable facts go here so
the next stage (possibly a different host agent) can resume without
re-asking the user. The host's private message history is never written to
the project.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def context_handoff_path(project_dir: Path) -> Path:
    return project_dir / "context_handoff.json"


def read_context_handoff(project_dir: Path) -> dict[str, Any]:
    """Read the durable context handoff. Returns an empty envelope if absent."""
    path = context_handoff_path(project_dir)
    if not path.exists():
        return {
            "version": "1.0",
            "user_preferences": {},
            "locked_decisions": {},
            "durable_facts": {},
            "updated_at": None,
        }
    try:
        with open(path) as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {
            "version": "1.0",
            "user_preferences": {},
            "locked_decisions": {},
            "durable_facts": {},
            "updated_at": None,
        }
    data.setdefault("version", "1.0")
    data.setdefault("user_preferences", {})
    data.setdefault("locked_decisions", {})
    data.setdefault("durable_facts", {})
    return data


def write_context_handoff(project_dir: Path, **updates: Any) -> dict[str, Any]:
    """Merge updates into the handoff and persist.

    Accepts the top-level sections as keyword sections:
    user_preferences=dict, locked_decisions=dict, durable_facts=dict.
    Values merge per-key; a None value removes the key.
    """
    data = read_context_handoff(project_dir)
    for section, payload in updates.items():
        if section not in {"user_preferences", "locked_decisions", "durable_facts"}:
            raise ValueError(f"Unknown handoff section {section!r}")
        if not isinstance(payload, dict):
            raise ValueError(f"Section {section!r} must be a dict")
        target = data.setdefault(section, {})
        for key, value in payload.items():
            if value is None:
                target.pop(key, None)
            else:
                target[key] = value
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    path = context_handoff_path(project_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return data


def set_preference(project_dir: Path, key: str, value: Any) -> dict[str, Any]:
    """Record a user preference in the handoff."""
    return write_context_handoff(project_dir, user_preferences={key: value})


def lock_decision(project_dir: Path, category: str, subject: str, decision: Any) -> dict[str, Any]:
    """Lock a decision under its (category, subject) pair — same key the
    decision_log uses, so the handoff and the log stay aligned."""
    return write_context_handoff(
        project_dir, locked_decisions={f"{category}:{subject}": decision}
    )
