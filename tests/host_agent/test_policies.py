"""Immutable policy tests: clip-review policy loads with the exact protocol
values, missing policies fail, and an override-declaring policy is rejected.
"""

import pytest

from lib.host_agent.policies import (
    PolicyViolation,
    clip_review_policy,
    list_policies,
    load_policy,
)


def test_clip_review_policy_loads_with_protocol_values():
    policy = clip_review_policy()
    assert policy["policy_id"] == "clip-review-v1"
    assert policy["mode"] == "generate-review-revise-regenerate"
    assert policy["scope"] == "per_shot"
    assert policy["max_prompt_revision_cycles_per_shot"] == 4
    assert policy["max_total_generation_attempts_per_shot"] == 5
    assert policy["alignment_threshold"] == 0.86
    assert policy["review_model"] == "ollama:minicpm-v4.6"
    assert policy["agent_overrides_allowed"] is False
    assert policy["on_limit_exhausted"] == "blocked_requires_human"


def test_policy_listing_contains_clip_review():
    assert "clip-review" in list_policies()


def test_missing_policy_raises():
    with pytest.raises(FileNotFoundError):
        load_policy("no-such-policy")


def test_policy_requiring_override_is_rejected(tmp_path):
    """A policy that declares agent_overrides_allowed=true is structurally
    invalid for the immutable policy store."""
    import yaml

    bad = tmp_path / "bad.yaml"
    bad.write_text(
        yaml.safe_dump(
            {
                "policy_id": "bad",
                "protocol_version": "1.0",
                "agent_overrides_allowed": True,
            }
        )
    )
    with pytest.raises(PolicyViolation):
        load_policy("bad", tmp_path)


def test_policy_missing_required_key_rejected(tmp_path):
    import yaml

    incomplete = tmp_path / "incomplete.yaml"
    incomplete.write_text(yaml.safe_dump({"policy_id": "x", "protocol_version": "1.0"}))
    with pytest.raises(ValueError, match="agent_overrides_allowed"):
        load_policy("incomplete", tmp_path)
