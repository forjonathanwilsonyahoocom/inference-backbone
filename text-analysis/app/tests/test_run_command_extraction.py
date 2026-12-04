"""Tests for ``run_command_extraction`` inside the evidence extractor.

``run_command_extraction`` expects ``metadata.args`` (parsed fields) and
``content`` (JSON of command args).
"""

from analyzer import evidence_extractor


def test_parses_parseable_command():
    v = {
        "evidence_type": "run_command",
        "source_type": "tool_call_result",
        "content": '{"command": ["python", "-c", "print(1)"], "exit_code": 0, "logs": "1"}',
        "metadata": {"args": {"command": ["python", "-c", "print(1)"], "exit_code": 0}},
        "evidence_id": "abc",
        "iteration": 0,
    }

    observed_keys, summary = evidence_extractor(set(), {}, v)

    # run_command_extraction renders the args as `k=v` pairs.
    assert "command=['python', '-c', 'print(1)']" in summary["summary"]
    assert "exit_code=0" in summary["summary"]


def test_unparseable_command_falls_back_to_summary():
    v = {
        "evidence_type": "run_command",
        "source_type": "tool_call_result",
        "content": "not json at all",
        "metadata": {"args": {}},
        "evidence_id": "abc",
        "iteration": 0,
    }

    observed_keys, summary = evidence_extractor(set(), {}, v)

    # Unparseable content -> generic summary, no parsed command fields.
    assert "exit_code=unparsible" in summary["summary"]
