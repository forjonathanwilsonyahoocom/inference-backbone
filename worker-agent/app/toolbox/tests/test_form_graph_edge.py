"""Unit tests for the form_graph_edge tool and its internal helper.

The tool enforces two visibility rules before creating a knowledge-graph edge:

1. ``source_info_id`` must begin with uuid matching the edge_source_execution_id
   (``limiter.edge_source_execution_id``).
2. ``target_info_id`` must belong to an execution listed in the limiter
   ``whitelist``.

These rules are unit-testable by stubbing ``requests.post`` so no live
backbone-api is required.
"""

from typing import List

import pytest
import requests

from agent.models import materialize_agent_request
from contracts.inference_contracts.worker_agent_request import (
    AgentRequest,
    AgentRequestInfoLimiter,
)
from contracts.inference_contracts.info import EdgeType, InfoEdge
from contracts.inference_contracts.artifact_identifier import ArtifactId, VALIDATION_ERROR_MESSAGE

from toolbox.form_graph_edge import (
    FormGraphEdgeWrapper,
    form_graph_edge_function,
    compress_form_graph_edge,
)

# A valid uuid7 with a single component: <uuid7>_<type>_<number>
SAMPLE_ID_FROM_A = "01a242d6-d651-71e5-926b-b48655ae1e26_state_23"
SAMPLE_ID_FROM_A_OBS = "01a242d6-d651-71e5-926b-b48655ae1e26_state_23_observation_30"
TARGET_ID = "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_02"



SAMPLE_ID_FROM_B = "01a242d6-d651-71e5-926b-b48655ae1e27_state_23"

EXECUTION_A = "01a242d6-d651-71e5-926b-b48655ae1e26"
EXECUTION_B = "01a242d6-d651-71e5-926b-b48655ae1e27"


def _make_config(execution_id: str = EXECUTION_A) -> AgentRequest:
    return materialize_agent_request(
        AgentRequest(
            request="test",
            base_url="http://localhost:8000",
            mode="adjudicator_tools",
            execution_id=execution_id,
            worker_model="test-model",
        )
    )


def _make_limiter(execution_id: str = EXECUTION_A, whitelist: dict = None) -> AgentRequestInfoLimiter:
    if whitelist is None:
        whitelist = {EXECUTION_B: {"Evidence": ["observation", "claim"]}}
    return AgentRequestInfoLimiter(whitelist=whitelist, 
                                  edge_source_execution_id=execution_id)


def _make_wrapper(execution_id: str = EXECUTION_A, whitelist: dict = None):
    config = _make_config(execution_id)
    limiter = _make_limiter(execution_id, whitelist)
    return FormGraphEdgeWrapper(limiter, config)


# ---------------------------------------------------------------------------
# Whitelist / provenance enforcement
# ---------------------------------------------------------------------------

def test_source_from_current_execution_succeeds(monkeypatch, capsys):
    wrapper = _make_wrapper(execution_id=EXECUTION_B)
    monkeypatch.setattr(requests, "post", _fake_post_success)

    tool = wrapper.get_form_graph_edge()
    result = tool.invoke({
        "about" :"test",
        "weight" : 0.8,
        "confidence" : 0.9,
        "source_info_id" : SAMPLE_ID_FROM_B,
        "relationship_type" : "supports",
        "target_info_id" : SAMPLE_ID_FROM_B,
        })

    # payload is JSON text with the source/target ids preserved
    assert 'source_id' in result
    assert SAMPLE_ID_FROM_B == result["source_id"]


def test_target_not_whitelisted_execution_is_forbidden(monkeypatch):
    wrapper = _make_wrapper(whitelist={EXECUTION_B: {"Evidence": ["observation"]}})
    monkeypatch.setattr(requests, "post", _fake_post_error)

    tool = wrapper.get_form_graph_edge()

    with pytest.raises(ValueError, match="target_info_id must be from a whitelisted execution"):
        print(tool.invoke({
            "about" :"test",
            "weight" : 0.8,
            "confidence" : 0.9,
            "source_info_id" : SAMPLE_ID_FROM_A,
            "relationship_type" : "supports",
            "target_info_id" : f"{EXECUTION_A}_state_1",  # wrong execution
            }
        ))


def test_source_from_wrong_execution_is_forbidden(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_error)

    tool = wrapper.get_form_graph_edge()

    with pytest.raises(ValueError, match="source_info_id must be from execution"):
        tool.invoke({
            "about": "test",
            "weight": 0.8,
            "confidence": 0.9,
            "source_info_id": f"{EXECUTION_B}_state_1",  # not the current execution
            "relationship_type": "supports",
            "target_info_id": SAMPLE_ID_FROM_A,
        })


def test_invalid_relationship_type_is_rejected(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_error)

    tool = wrapper.get_form_graph_edge()

    with pytest.raises(ValueError, match="relationship_type must be one of"):
        tool.invoke({
            "about": "test",
            "weight": 0.8,
            "confidence": 0.9,
            "source_info_id": SAMPLE_ID_FROM_A,
            "relationship_type": "nonsense_type",
            "target_info_id": SAMPLE_ID_FROM_A,
        })


def test_whitespace_in_ids_is_stripped(monkeypatch):
    """Stray whitespace around the id must not raise VALIDATION_ERROR."""
    wrapper = _make_wrapper(whitelist={EXECUTION_A: {"Evidence": ["observation"]}})
    monkeypatch.setattr(requests, "post", _fake_post_success)

    tool = wrapper.get_form_graph_edge()

    # padded with spaces on both ends
    result = tool.invoke({
            "about": "test",
            "weight": 0.8,
            "confidence": 0.9,
            "source_info_id": " "+SAMPLE_ID_FROM_A+" ",
            "relationship_type": "supports",
            "target_info_id": SAMPLE_ID_FROM_A,
        })
    assert SAMPLE_ID_FROM_A == result["source_id"]


def test_invalid_id_raises_validation_error(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_error)

    tool = wrapper.get_form_graph_edge()

    with pytest.raises(ValueError, match="Expected UUID7"):
        tool.invoke({
            "about": "test",
            "weight": 0.8,
            "confidence": 0.9,
            "source_info_id": SAMPLE_ID_FROM_A,
            "relationship_type": "supports",
            "target_info_id": "not-a-valid-id",
        })


def test_ingest_failure_wraps_in_value_error(monkeypatch):
    wrapper = _make_wrapper(whitelist={EXECUTION_A: {"Evidence": ["observation"]}})
    monkeypatch.setattr(requests, "post", _fake_post_http_error)

    tool = wrapper.get_form_graph_edge()

    with pytest.raises(ValueError, match="ingest edge failed"):
        tool.invoke({
            "about": "test",
            "weight": 0.8,
            "confidence": 0.9,
            "source_info_id": SAMPLE_ID_FROM_A,
            "relationship_type": "supports",
            "target_info_id": SAMPLE_ID_FROM_A,
        })

# ---------------------------------------------------------------------------
# Type derivation
# ---------------------------------------------------------------------------

def test_source_type_derivation_drops_number(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_success)

    # capture the posted payload
    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success(url, **kwargs)

    monkeypatch.setattr(requests, "post", capture_post)

    tool = wrapper.get_form_graph_edge()

    tool.invoke({
        "about": "test",
        "weight": 0.8,
        "confidence": 0.9,
        "source_info_id": SAMPLE_ID_FROM_A_OBS,
        "relationship_type": "supports",
        "target_info_id": SAMPLE_ID_FROM_B,
    })

    payload = captured["payload"]
    assert payload["source_type"] == "state_observation"
    assert payload["target_type"] == "state"


def test_type_2_present_for_source(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success(url, **kwargs)

    monkeypatch.setattr(requests, "post", capture_post)

    tool = wrapper.get_form_graph_edge()

    tool.invoke({
        "about": "test",
        "weight": 0.8,
        "confidence": 0.9,
        "source_info_id": SAMPLE_ID_FROM_A_OBS,
        "relationship_type": "supports",
        "target_info_id": f"{EXECUTION_B}_evidence_2",
    })

    payload = captured["payload"]
    # target has no type_2 -> type_1 only
    assert payload["target_type"] == "evidence"


# ---------------------------------------------------------------------------
# Payload shape
# ---------------------------------------------------------------------------

def test_payload_shape(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success(url, **kwargs)

    monkeypatch.setattr(requests, "post", capture_post)

    tool = wrapper.get_form_graph_edge()

    tool.invoke({
        "about": "test",
        "weight": 0.8,
        "confidence": 0.9,
        "source_info_id": SAMPLE_ID_FROM_A,
        "relationship_type": "supports",
        "target_info_id": SAMPLE_ID_FROM_B,
    })

    payload = captured["payload"]
    assert set(payload.keys()) == {
        "id", "source_id", "source_type", "target_id", "target_type",
        "type", "context", "weight", "confidence", "execution_id",
        "model_name", "observed_at", "retrieved_at",
    }
    assert payload["type"] == "supports"
    assert payload["context"] == "adjudicator run"
    assert payload["weight"] == 0.8
    assert payload["confidence"] == 0.9
    assert payload["execution_id"] == EXECUTION_A
    assert payload["model_name"] == "test-model"
    assert isinstance(payload["observed_at"], str)
    assert payload["id"] != "01a242d6-d651-71e5-926b-b48655ae1e26"  # fresh uuid7


def test_payload_is_valid_info_edge(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success(url, **kwargs)

    monkeypatch.setattr(requests, "post", capture_post)

    tool = wrapper.get_form_graph_edge()

    tool.invoke({
        "about": "test",
        "weight": 0.8,
        "confidence": 0.9,
        "source_info_id": SAMPLE_ID_FROM_A,
        "relationship_type": "supports",
        "target_info_id": SAMPLE_ID_FROM_B,
    })
    

    # must round-trip through the shared contract model
    InfoEdge.model_validate(captured["payload"])


# ---------------------------------------------------------------------------
# Compressor
# ---------------------------------------------------------------------------

def test_compress_form_graph_edge_is_identity():
    edge_json = '{"id": "abc", "source_id": "x", "type": "supports"}'
    out = compress_form_graph_edge(edge_json, limit=10)
    assert out == edge_json


# ---------------------------------------------------------------------------
# Direct helper-level tests (bypass the @tool wrapper for speed/clarity)
# ---------------------------------------------------------------------------

def test_helper_enforces_whitelist_directly(monkeypatch):
    config = _make_config(EXECUTION_A)
    limiter = _make_limiter(execution_id=EXECUTION_A, whitelist={EXECUTION_B: {"Evidence": ["observation"]}})

    monkeypatch.setattr(requests, "post", _fake_post_error)

    with pytest.raises(ValueError, match="target_info_id must be from a whitelisted execution"):
        form_graph_edge_function(
            config, limiter, "about", 0.8, 0.9,
            source_info_id=SAMPLE_ID_FROM_A,
            relationship_type="supports",
            target_info_id=f"{EXECUTION_A}_state_1",
        )


def test_helper_all_edges_require_current_source(monkeypatch):
    """Regardless of the edge type, the source must come from the current exec."""
    config = _make_config(EXECUTION_A)
    limiter = _make_limiter(execution_id=EXECUTION_A, whitelist={EXECUTION_B: {"Evidence": ["observation"]}})

    monkeypatch.setattr(requests, "post", _fake_post_error)

    with pytest.raises(ValueError, match="source_info_id must be from execution"):
        form_graph_edge_function(
            config, limiter, "about", 0.8, 0.9,
            source_info_id=f"{EXECUTION_B}_state_1",
            relationship_type="contradicts",
            target_info_id=SAMPLE_ID_FROM_A,
        )


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

class _FakeResponse:
    def __init__(self, json_data, status_code=200):
        self._json = json_data
        self.status_code = status_code

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            class _Err:
                def __init__(self):
                    self.response = None
            raise _Err()


def _fake_post_success(url, **kwargs):
    """Return a success response and record the payload."""
    _fake_post_success.last_payload = kwargs.get("json")
    return _FakeResponse({"status": "ok"})


def _fake_post_error(url, **kwargs):
    """Return a 4xx response so raise_for_status() raises."""
    return _FakeResponse({"error": "nope"}, status_code=400)


def _fake_post_http_error(url, **kwargs):
    """Raise a transport-style exception before building a response."""
    raise requests.exceptions.ConnectionError("backend down")
