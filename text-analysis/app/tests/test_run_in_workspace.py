"""Tests for ``run_in_workspace`` extraction inside the evidence extractor.

The extractor must summarize the observed file contents and arguments.
"""

from analyzer import evidence_extractor


def test_summarizes_workspace_contents():
    v = {
        "evidence_type": "run_in_workspace",
        "source_type": "tool_call_result",
        "content": '{"command": ["ls"], "exit_code": 0, "logs": "a.txt\\nb.txt\\nc.txt"}',
        "evidence_id": "abc",
        "iteration": 0,
    }

    observed_keys, summary = evidence_extractor(set(), {}, v)

    # broker_extractor records every key found in the JSON content.
    assert "iteration" in observed_keys
    assert "returned more than"  in summary["summary"] 
    assert  "of logs"  in summary["summary"] 
    


def test_observability_result_reported_more_than_threshold():
    logs = "x" * 10000
    v = {
        "evidence_type": "run_in_workspace",
        "source_type": "tool_call_result",
        "content": '{"command": ["python", "-c", "print(1)"], "exit_code": 0, "logs": "' + logs + '"}',
        "evidence_id": "abc",
        "iteration": 0,
    }

    observed_keys, summary = evidence_extractor(set(), {}, v)

    assert summary["summary"] == "returned more than 10.0k of logs"
