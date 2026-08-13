"""Immutable policy loading for the Host-Agent protocol.

Policies (config/policies/*.yaml) are the Kernel's fixed rules — review
thresholds, revision limits, generation caps. They are loaded read-only and
validated for structural integrity; nothing in the host path may mutate or
override them (each policy declares ``agent_overrides_allowed``, which the
kernel refuses to honor if ever set true at runtime).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

POLICY_DIR = Path(__file__).resolve().parent.parent.parent / "config" / "policies"

#: Required keys for any policy file to be loadable as an immutable policy.
_REQUIRED_KEYS = ("policy_id", "protocol_version", "agent_overrides_allowed")


class PolicyViolation(PermissionError):
    """Raised when the host attempts to override or mutate an immutable policy."""


@lru_cache(maxsize=32)
def load_policy(policy_id: str, policy_dir: Path = POLICY_DIR) -> dict[str, Any]:
    """Load and structurally validate an immutable policy."""
    path = policy_dir / f"{policy_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Policy not found: {path}")
    with open(path) as f:
        policy = yaml.safe_load(f) or {}
    for key in _REQUIRED_KEYS:
        if key not in policy:
            raise ValueError(f"Policy {policy_id!r} is missing required key {key!r}")
    if policy["agent_overrides_allowed"]:
        raise PolicyViolation(
            f"Policy {policy_id!r} declares agent_overrides_allowed=true — "
            "immutable policies may never be overridden at runtime"
        )
    return policy


def list_policies(policy_dir: Path = POLICY_DIR) -> list[str]:
    if not policy_dir.exists():
        return []
    return sorted(p.stem for p in policy_dir.glob("*.yaml"))


def clip_review_policy(policy_dir: Path = POLICY_DIR) -> dict[str, Any]:
    """Convenience accessor for the clip review policy."""
    return load_policy("clip-review", policy_dir)
