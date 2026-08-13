"""context_handoff durable-facts tests: preferences, locked decisions, and
durable facts persist across "stages" (separate reads), and None removes.
"""

from lib.host_agent.context_handoff import (
    lock_decision,
    read_context_handoff,
    set_preference,
    write_context_handoff,
)


def test_handoff_roundtrip(tmp_path):
    project_dir = tmp_path / "proj"
    project_dir.mkdir(exist_ok=True)

    write_context_handoff(
        project_dir,
        user_preferences={"language": "zh"},
        durable_facts={"chosen_voice": "kokoro-zf-xiaoxiao"},
    )
    lock_decision(project_dir, "voice_selection", "Narration TTS provider", "kokoro")

    data = read_context_handoff(project_dir)
    assert data["user_preferences"]["language"] == "zh"
    assert data["durable_facts"]["chosen_voice"] == "kokoro-zf-xiaoxiao"
    assert data["locked_decisions"]["voice_selection:Narration TTS provider"] == "kokoro"
    assert data["updated_at"] is not None


def test_handoff_none_removes_key(tmp_path):
    project_dir = tmp_path / "proj"
    project_dir.mkdir(exist_ok=True)

    set_preference(project_dir, "voice", "onyx")
    set_preference(project_dir, "voice", None)

    data = read_context_handoff(project_dir)
    assert "voice" not in data["user_preferences"]


def test_handoff_empty_by_default(tmp_path):
    project_dir = tmp_path / "proj"
    project_dir.mkdir(exist_ok=True)
    data = read_context_handoff(project_dir)
    assert data["user_preferences"] == {}
    assert data["locked_decisions"] == {}
    assert data["durable_facts"] == {}


def test_handoff_unknown_section_rejected(tmp_path):
    project_dir = tmp_path / "proj"
    project_dir.mkdir(exist_ok=True)
    try:
        write_context_handoff(project_dir, bogus_section={"x": 1})
        assert False, "should have raised"
    except ValueError:
        pass
