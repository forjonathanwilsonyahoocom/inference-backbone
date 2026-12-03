"""Direct unit tests for each extractor function.

These tests exercise the pure ``*_extractor`` functions (the unit of the ID
refactor) so that a regression in any single extractor is caught in isolation.
"""

from analyzer import (
    agent_state_extractor,
    agent_state_delta_extractor,
    claim_extractor,
    evidence_claim_edge_extractor,
    final_answer_extractor,
    task_extractor,
)


def test_agent_state_extractor_records_keys_and_summary():
    state = {
        "contains": {
            "state_parts": {
                "observations": [],
                "understandings": [{"concept": "a", "detail": "b", "confidence": 0.5}],
                "hypotheses": [],
            }
        },
        "info": {"instance_number_start": 1, "instance_number_end": 2},
    }
    keys, summary = agent_state_extractor(set(), {}, state)

    assert keys == {"concept", "detail", "confidence"}
    assert "## formed ideas on this range:" in summary["summary"]
    assert "we learned nothing" in summary["summary"]
    assert summary["from"] == 1
    assert summary["to"] == 2


def test_agent_state_delta_extractor_builds_summary():
    delta = {
        "info": {"instance_number_end": 1},
        "contains": {
            "understandings": [["new", "we also test"], ["prev", "we use pytest"]],
        },
    }
    keys, summary = agent_state_delta_extractor(set(), {}, delta)

    assert keys == {"new", "prev"}
    assert summary["to"] == 1
    assert "we also test" in summary["summary"]
    assert "we use pytest" in summary["summary"]


def test_claim_extractor_preserves_importance():
    v = {"content": "claim text", "claim_id": "c1", "importance": 0.5}
    keys, summary = claim_extractor(set(), {}, v)

    assert keys == {"content", "claim_id", "importance"}
    assert summary["claim_id"] == "c1"
    assert summary["importance"] == 0.5
    assert summary["summary"] == "claim text"


def test_edge_extractor_records_claim_and_evidence_ids():
    v = {"target_id": "claim-1", "source_id": "evidence-1", "weight": 0.9}
    keys, summary = evidence_claim_edge_extractor(set(), {}, v)

    assert keys == {"target_id", "source_id", "weight"}
    assert summary["claim_id"] == "claim-1"
    assert summary["evidence_id"] == "evidence-1"
    assert summary["support"] == 0.9


def test_task_extractor_sets_clean():
    v = {"content": "do a task"}
    keys, summary = task_extractor(set(), {}, v)

    assert keys == {"content"}
    assert summary["clean"] == "do a task"


def test_final_answer_extractor_sets_clean():
    v = {"content": "the answer"}
    keys, summary = final_answer_extractor(set(), {}, v)

    assert keys == {"content"}
    assert summary["clean"] == "the answer"
