"""Shared fixtures for text-analysis tests.

Mirrors the conventions used across the repo (see
``worker-agent/app/agent/tests``): pytest fixtures plus a temp working
directory populated with representative artifact fixtures.
"""

import json
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# Path / filesystem helpers
# ---------------------------------------------------------------------------

@pytest.fixture
def workdir(tmp_path: Path) -> Path:
    """A throw‑away working directory for end‑to‑end style tests."""
    workdir = tmp_path / "corpus"
    workdir.mkdir(parents=True, exist_ok=True)
    return workdir


@pytest.fixture
def write_text(workdir: Path) -> Path:
    """Context manager that writes a text file inside the workdir."""
    def _write(name: str, content: str = "hello world\n") -> Path:
        path = workdir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path
    return _write


# ---------------------------------------------------------------------------
# Representative artifact fixtures (match the ``file`` prefixes the
# extractors dispatch on)
# ---------------------------------------------------------------------------

def _evidence_record(**overrides) -> dict:
    return {
        "evidence_type": "read_file",
        "source_type": "tool_call_result",
        "content": "some file content",
        "evidence_id": "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_0",
        "iteration": 0,
        "metadata": {"args": {"about": "read", "path": "/etc/hosts"}},
        **overrides,
    }


def _claim_record(**overrides) -> dict:
    return {
        "content": "The model supports test coverage.",
        "claim_id": "01a242d6-d651-71e5-926b-b48655ae1e26_claim_0",
        "importance": 0.9,
        **overrides,
    }


def _edge_record(**overrides) -> dict:
    return {
        "target_id": "01a242d6-d651-71e5-926b-b48655ae1e26_claim_0",
        "source_id": "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_0",
        "weight": 0.7,
        **overrides,
    }


def _agent_state_record(**overrides) -> dict:
    return {
        "understandings": ["we use pytest"],
        "hypotheses": [],
        **overrides,
    }


def _agent_state_delta_record(**overrides) -> dict:
    return {
        "info": {"instance_number_end": 1},
        "contains": {
            "understandings": [["new", "we also test"], ["prev", "we use pytest"]],
        },
        **overrides,
    }


def _task_record(**overrides) -> dict:
    return {"content": "Investigate the analyzer module", **overrides}


def _final_answer_record(**overrides) -> dict:
    return {"content": "Yes, coverage is planned.", **overrides}


@pytest.fixture
def evidence_json(workdir: Path) -> Path:
    (workdir / "evidence.json").write_text(
        json.dumps(_evidence_record()), encoding="utf-8"
    )
    return workdir / "evidence.json"


@pytest.fixture
def claim_json(workdir: Path) -> Path:
    (workdir / "claim.json").write_text(
        json.dumps(_claim_record()), encoding="utf-8"
    )
    return workdir / "claim.json"


@pytest.fixture
def edge_json(workdir: Path) -> Path:
    (workdir / "edge_evidence.json").write_text(
        json.dumps(_edge_record()), encoding="utf-8"
    )
    return workdir / "edge_evidence.json"


@pytest.fixture
def agent_state_json(workdir: Path) -> Path:
    (workdir / "agent_state.json").write_text(
        json.dumps(_agent_state_record()), encoding="utf-8"
    )
    return workdir / "agent_state.json"


@pytest.fixture
def agent_state_delta_json(workdir: Path) -> Path:
    (workdir / "agent_state_delta.json").write_text(
        json.dumps(_agent_state_delta_record()), encoding="utf-8"
    )
    return workdir / "agent_state_delta.json"


@pytest.fixture
def task_json(workdir: Path) -> Path:
    (workdir / "task.json").write_text(json.dumps(_task_record()), encoding="utf-8")
    return workdir / "task.json"


@pytest.fixture
def final_answer_json(workdir: Path) -> Path:
    (workdir / "final_answer.json").write_text(
        json.dumps(_final_answer_record()), encoding="utf-8"
    )
    return workdir / "final_answer.json"
