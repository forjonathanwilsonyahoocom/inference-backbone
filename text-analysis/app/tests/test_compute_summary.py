"""Tests for the file-prefix dispatch inside ``analyzer.analyze``.

The dispatch order matters: ``evidence_claim_edge`` and ``claim`` come before
``evidence``.  Each extractor must populate the documented field on the row.
"""

import json

from analyzer import analyze


def _evidence_record() -> dict:
    return {
        "evidence_type": "read_file",
        "source_type": "tool_call_result",
        "content": "...[2186 chars omitted]...",
        "evidence_id": "e1",
        "iteration": 0,
    }


def _agent_state_delta_record() -> dict:
    return {
        "info": {"instance_number_start": 1, "instance_number_end": 5},
        "contains": {
            "understandings": [
                {"concept": "a", "detail": "b", "confidence": 0.5},
            ]
        },
    }


def _task_record() -> dict:
    return {"content": "do a task"}


def _final_answer_record() -> dict:
    return {"content": "the answer"}


def test_evidence_json_extracts_evidence_fields(workdir, write_text):
    path = workdir / "evidence.json"
    path.write_text(json.dumps(_evidence_record()), encoding="utf-8")

    report = analyze(workdir, [path])

    row = report.summary[0]

    assert row["summary"]
    assert """\"evidence_id\": \"e1\"""" in row["summary"]


def test_claim_json_extracts_claim_fields(workdir, write_text):
    claim = {
        "evidence_type": "claim",
        "source_type": "tool_call_result",
        "content": "the model is great",
        "claim_id": "c1",
        "importance": 0.8,
    }
    path = workdir / "claim.json"
    path.write_text(json.dumps(claim), encoding="utf-8")

    report = analyze(workdir, [path])
    row = report.summary[0]

    assert row["claim_id"] == "c1"
    assert row["importance"] == 0.8
    assert row["summary"] == "the model is great"


def test_evidence_claim_edge_extracts_edge_fields(workdir, write_text):
    edge = {
        "evidence_type": "evidence_claim_edge",
        "source_type": "tool_call_result",
        "content": "the model is great",
        "claim_id": "c1",
        "evidence_id": "e1",
        "support": 0.9,
    }
    path = workdir / "evidence_claim_edge.json"
    path.write_text(json.dumps(edge), encoding="utf-8")

    report = analyze(workdir, [path])
    row = report.summary[0]

    assert """\"claim_id\": \"c1\"""" in row["summary"]
    assert """\"evidence_id\": \"e1\"""" in row["summary"]
    assert """\"support\": 0.9""" in row["summary"]


def test_agent_state_extracts_state_fields(workdir, write_text):
    path = workdir / "agent_state.json"
    path.write_text(json.dumps(_agent_state_delta_record()), encoding="utf-8")

    report = analyze(workdir, [path])
    row = report.summary[0]

    # Understandings preserved.
    assert row["summary"]
    assert """\"concept\": \"a\""""  in row["summary"]



def test_task_json_extracts_clean(workdir, write_text):
    path = workdir / "task.json"
    path.write_text(json.dumps(_task_record()), encoding="utf-8")

    report = analyze(workdir, [path])
    row = report.summary[0]
    assert row["clean"]


def test_final_answer_json_extracts_clean(workdir, write_text):
    path = workdir / "final_answer.json"
    path.write_text(json.dumps(_final_answer_record()), encoding="utf-8")

    report = analyze(workdir, [path])
    row = report.summary[0]
    assert row["clean"]
