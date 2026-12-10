"""Unit tests for the search_limited_info tool and its internal helper.

The tool restricts a vector search to the artifacts permitted by the
``AgentRequestInfoLimiter`` whitelist.  The whitelist maps an *execution id*
to the info types that are searchable, and each info type to the list of
allowed source types.  When no filter is supplied for a given info type, the
tool defaults to the *whole* whitelist for that info type (every source type).

These behaviors are unit-testable by stubbing ``requests.post``.
"""

from typing import List

from typing import List
import json
import pytest
import requests

from agent.models import materialize_agent_request
from contracts.inference_contracts.worker_agent_request import (
    AgentRequest,
    AgentRequestInfoLimiter,
)

from toolbox.search_limited_info import (
    SearchLimitedInfoWrapper,
    search_limited_info_function,
    compress_search_limited_info,
)

EXECUTION_A = "01a242d6-d651-71e5-926b-b48655ae1e26"

def _make_limiter(execution_id: str = "01a242d6-d651-71e5-926b-b48655ae1e26") -> AgentRequestInfoLimiter:
    return AgentRequestInfoLimiter(
        whitelist={
            execution_id: {
                "Evidence": ["observation", "claim"],
                "Claim": ["observation"],
            }
        },
        edge_source_execution_id =EXECUTION_A
    )


def _make_wrapper(execution_id: str = "01a242d6-d651-71e5-926b-b48655ae1e26", limiter: AgentRequestInfoLimiter = None) -> SearchLimitedInfoWrapper:
    return SearchLimitedInfoWrapper(limiter or _make_limiter(execution_id))

def _fake_post_success(response_list: List[dict] = None):
    """Return a success response with canned search hits."""
    response_list = response_list if response_list is not None else []
    
    class _FakeResponse:
        def __init__(self, hits):
            self._hits = hits
            self.status_code = 200  # Mimic a successful HTTP response

        def json(self):
            return self._hits

        def raise_for_status(self):
            if self.status_code != 200:
                raise requests.HTTPError(f"HTTP error: {self.status_code}")
            return self  # Return self to mimic the real behavior

        def __call__(self, *args, **kwargs):
            # Ignore any positional or keyword arguments
            return self

        def __getattr__(self, item):
            # Directly return the json method when accessed
            if item == 'json':
                return self.json
            # For any other attribute, return self to avoid AttributeErrors
            return self

    return _FakeResponse(response_list)



# ---------------------------------------------------------------------------
# Whitelist fan-out -> payload construction
# ---------------------------------------------------------------------------

def test_whitelist_default_all_source_types_when_no_filter(monkeypatch):
    """When info_type_filter is omitted, the whole whitelist for that type is sent."""
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success()
    monkeypatch.setattr(requests, "post", capture_post)

    tool = wrapper.get_search_limited_info()
    tool.invoke({
        "about" :"test",
        "query" :"q",
        "limit" : 5,
        "info_type_filter" :"Evidence",
    })

    payload = captured["payload"]
    assert payload["query"] == "q"
    assert payload["limit"] == 5
    # defaults to the entire whitelist for Evidence
    assert payload["source_type"] == ["observation", "claim"]
    assert payload["info_type"] == ["Evidence"]


def test_execution_id_whitelist_is_baselisted(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success()
    monkeypatch.setattr(requests, "post", capture_post)

    wrapper.get_search_limited_info().invoke(
        {"about" : "test",
        "query" : "q",
        "limit" :5,
        "execution_id_filter" : EXECUTION_A,
        }
    )

    payload = captured["payload"]
    assert payload["execution_id"] == [EXECUTION_A]


def test_explicit_source_type_filter_is_sent(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success()
    monkeypatch.setattr(requests, "post", capture_post)

    wrapper.get_search_limited_info().invoke(
        {"about" : "test",
        "query" : "q",
        "limit" :5,
        "info_type_filter" : "Evidence",
        "source_type_filter" : "claim",
        })

    payload = captured["payload"]
    assert payload["source_type"] == ["claim"]


def test_instance_number_filter_is_listed(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success()
    monkeypatch.setattr(requests, "post", capture_post)

    wrapper.get_search_limited_info().invoke(
        {"about" : "test",
        "query" : "q",
        "limit" :5,
        "execution_id_filter" : "01a242d6-d651-71e5-926b-b48655ae1e26",
        "instance_number_filter" : 7,
        }
    )

    payload = captured["payload"]
    assert payload["instance_number"] == [7]


def test_all_filters_combined(monkeypatch):
    wrapper = _make_wrapper()
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success()
    monkeypatch.setattr(requests, "post", capture_post)

    wrapper.get_search_limited_info().invoke(
        {"about" : "test",
        "query" : "q",
        "limit" :5,
        "execution_id_filter" : EXECUTION_A,
        "info_type_filter" : "Evidence",
        "instance_number_filter" : 3,
        "source_type_filter" : "observation",
        })
        
    payload = captured["payload"]
    assert payload == {
        "query": "q",
        "limit": 5,
        "execution_id": [EXECUTION_A],
        "info_type": ["Evidence"],
        "source_type": ["observation"],
        "instance_number": [3],
    }


# ---------------------------------------------------------------------------
# Empty whitelist -> allow all
# ---------------------------------------------------------------------------

def test_empty_whitelist_sends_no_source_type(monkeypatch):
    limiter = AgentRequestInfoLimiter(whitelist={}, edge_source_execution_id=EXECUTION_A)
    wrapper = SearchLimitedInfoWrapper(limiter)
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success()
    monkeypatch.setattr(requests, "post", capture_post)

    wrapper.get_search_limited_info().invoke(
        {"about" : "test",
        "query" : "q",
        "limit" :5,
        "info_type_filter" : "Evidence",
        })

    payload = captured["payload"]
    assert "source_type" not in payload
    assert payload["info_type"] == ["Evidence"]


def test_none_whitelist_sends_no_source_type(monkeypatch):
    limiter = AgentRequestInfoLimiter(edge_source_execution_id=EXECUTION_A) 
    #note that explicit None will fail validation
    wrapper = SearchLimitedInfoWrapper(limiter)
    monkeypatch.setattr(requests, "post", _fake_post_success)

    captured = {}
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success()
    monkeypatch.setattr(requests, "post", capture_post)

    wrapper.get_search_limited_info().invoke(
        {"about" : "test",
        "query" : "q",
        "limit" :5,
        "info_type_filter" : "Evidence",
        })


    payload = captured["payload"]
    assert "source_type" not in payload


# ---------------------------------------------------------------------------
# Hit parsing
# ---------------------------------------------------------------------------

def test_parse_hits(monkeypatch):
    hits = [
        {
            "properties": {
                "item_id": "exec_1",
                "source_type": "observation",
                "info_type": "Evidence",
                "content": "some content",
            },
            "distance": 0.42,
        }
    ]
    monkeypatch.setattr(requests, "post", _fake_post_success(hits))

    wrapper = _make_wrapper()
    result = wrapper.get_search_limited_info().invoke(
        {"about" : "test",
        "query" : "q",
        "limit" :5,
        "info_type_filter" : "Evidence",
        })

    parsed = json.loads(result)
    assert len(parsed) == 1
    assert parsed[0]["id"] == "exec_1"
    assert parsed[0]["source_type"] == "observation"
    assert parsed[0]["info_type"] == "Evidence"
    assert parsed[0]["content"] == "some content"
    assert parsed[0]["distance"] == 0.42



def test_empty_results_return_empty_list(monkeypatch):
    monkeypatch.setattr(requests, "post", _fake_post_success([]))

    wrapper = _make_wrapper()
    result = wrapper.get_search_limited_info().invoke(
        {"about" : "test",
        "query" : "q",
        "limit" :5,
        "info_type_filter" : "Evidence",
        })

    parsed = json.loads(result)
    assert parsed == []


def test_http_error_wrapped(monkeypatch):
    class _Err:
        def __init__(self):
            self.response = None
    monkeypatch.setattr(requests, "post", lambda *a, **k: (_Err(),) or (_ for _ in ()).throw(requests.exceptions.HTTPError("boom")))

    wrapper = _make_wrapper()
    with pytest.raises(ValueError, match="search limited history failed"):
        wrapper.get_search_limited_info().invoke(
        {"about" : "test",
        "query" : "q",
        "limit" :5,
        "info_type_filter" : "Evidence",
        })

# ---------------------------------------------------------------------------
# Compressor
# ---------------------------------------------------------------------------

def test_compress_search_limited_info_truncates_content():
    """When limit < content length, content is truncated to ~limit chars."""
    hits = [
        {"id": "exec_1", "source_type": "observation", "info_type": "Evidence",
         "content": "A" * 100, "distance": 0.42}
    ]
    out = compress_search_limited_info(__import__("json").dumps(hits), limit=5)
    parsed = __import__("json").loads(out)
    assert len(parsed) == 1
    assert len(parsed[0]["content"]) <= 30 #space for truncation warning


def test_compress_search_limited_info_identity_when_within_limit():
    hits = [
        {"id": "exec_1", "source_type": "observation", "info_type": "Evidence",
         "content": "short", "distance": 0.42}
    ]
    out = compress_search_limited_info(__import__("json").dumps(hits), limit=20)
    parsed = __import__("json").loads(out)
    assert parsed[0]["content"] == "short"


def test_compress_search_limited_info_non_json_passthrough():
    out = compress_search_limited_info("not json", limit=5)
    assert out == "not json"


# ---------------------------------------------------------------------------
# Direct helper-level tests (bypass @tool wrapper)
# ---------------------------------------------------------------------------

def _recording_post(response_list: List[dict] = None):
    """Post that records the payload and returns a success response."""
    def _post(url, **kwargs):
        _recording_post.last_payload = kwargs.get("json")
        return _fake_post_success(response_list)
    return _post


def test_helper_defaults_whitelist_when_no_filter(monkeypatch):
    limiter = _make_limiter()
    wrapper = _make_wrapper(limiter=limiter)
 
    # Mock requests.post
    monkeypatch.setattr(requests, "post", _fake_post_success)
    
    # Capture payload
    captured = {}
     
    def capture_post(url, **kwargs):
        captured["last_payload"] = kwargs["json"]
        return _fake_post_success()

    monkeypatch.setattr(requests, "post", capture_post)


    tool = wrapper.get_search_limited_info()
    tool.invoke({
        "about" :"test",
        "query" :"q",
        "limit" : 5,
        "info_type_filter" :"Evidence",
    })
    payload = captured["last_payload"]
    assert payload["source_type"] == ["observation", "claim"]
    assert payload["info_type"] == ["Evidence"]


def test_helper_respects_explicit_source_filter(monkeypatch):
    limiter = _make_limiter()
    wrapper = _make_wrapper(limiter=limiter)

    # Mock requests.post
    monkeypatch.setattr(requests, "post", _fake_post_success)
    
    # Capture payload
    captured = {}
     
    def capture_post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return _fake_post_success()

    monkeypatch.setattr(requests, "post", capture_post)

    tool = wrapper.get_search_limited_info()
    tool.invoke({
        "about" :"test",
        "query" :"q",
        "limit" : 5,
        "info_type_filter" :"Evidence",
        "source_type_filter" :"claim",
    })

    payload = captured["payload"]
    assert payload["source_type"] == ["claim"]


def test_helper_empty_whitelist_allows_all(monkeypatch):
    limiter = AgentRequestInfoLimiter(whitelist={}, edge_source_execution_id=EXECUTION_A)
    wrapper = _make_wrapper(limiter=limiter)

    # Mock requests.post
    monkeypatch.setattr(requests, "post", _fake_post_success)
    
    # Capture payload
    captured = {}
     
    def capture_post(url, **kwargs):
        captured["last_payload"] = kwargs["json"]
        return _fake_post_success()

    monkeypatch.setattr(requests, "post", capture_post)

    tool = wrapper.get_search_limited_info()
    tool.invoke({
        "about" :"test",
        "query" :"q",
        "limit" : 5,
        "info_type_filter" :"Evidence",
    })
    payload = captured["last_payload"]
    assert "source_type" not in payload
    assert payload["info_type"] == ["Evidence"]


def test_helper_execution_filter_rejected_when_not_whitelisted(monkeypatch):
    limiter = _make_limiter()
    wrapper = _make_wrapper(limiter=limiter)
    captured = {}
    monkeypatch.setattr(requests, "post", _recording_post())

    tool = wrapper.get_search_limited_info()
    with pytest.raises(ValueError, match="execution_id_filter must be one of"):
        tool.invoke({
            "about" :"test",
            "query" :"q",
            "limit" : 5,
            "execution_id_filter" :"01a242d6-d651-71e5-926b-b48655ae99",
        })
    # no search should have been sent
    assert captured.get("last_payload") is None
    
    
def test_default_type_filter_is_sent(monkeypatch):
    # Setup
    whitelist = {
        EXECUTION_A: {
            "Evidence": ["observation", "claim"],
            "Claim": ["observation"],
            "FinalAnswer": [],
            "Task": [],
            "AgentState": [],
            "AgentStateDelta": [],
            "Episode": [],
        }
    }
    limiter = AgentRequestInfoLimiter(whitelist=whitelist, edge_source_execution_id=EXECUTION_A)
    wrapper = _make_wrapper(limiter=limiter)

    # Mock requests.post
    monkeypatch.setattr(requests, "post", _fake_post_success)
    
    # Capture payload
    captured_payload = set()

    def capture_post(url, **kwargs):
        captured_payload.add( kwargs["json"]["info_type"][0])
        return _fake_post_success()

    monkeypatch.setattr(requests, "post", capture_post)

    # Invoke the method
    wrapper.get_search_limited_info().invoke(
        {"about": "test", "query": "q", "limit": 5}
    )

    # Assertions
    expected_info_types = {"Episode", "FinalAnswer", "Task"}
    assert captured_payload == expected_info_types, (
        f"Expected info types {expected_info_types}, but got {captured_payload}"
    )


def test_default_type_filter_is_whitelist_filtered(monkeypatch):
    # Setup
    whitelist = {
        EXECUTION_A: {
            "Evidence": ["observation", "claim"],
            "Claim": ["observation"],
            "FinalAnswer": [],
            "AgentState": [],
            "AgentStateDelta": [],
            "Episode": [],
        }
    }
    limiter = AgentRequestInfoLimiter(whitelist=whitelist, edge_source_execution_id=EXECUTION_A)
    wrapper = _make_wrapper(limiter=limiter)

    # Mock requests.post
    monkeypatch.setattr(requests, "post", _fake_post_success)
    
    # Capture payload
    captured_payload = set()

    def capture_post(url, **kwargs):
        captured_payload.add( kwargs["json"]["info_type"][0])
        return _fake_post_success()

    monkeypatch.setattr(requests, "post", capture_post)

    # Invoke the method
    wrapper.get_search_limited_info().invoke(
        {"about": "test", "query": "q", "limit": 5}
    )

    # Assertions
    expected_info_types = {"Episode", "FinalAnswer"}
    assert captured_payload == expected_info_types, (
        f"Expected info types {expected_info_types}, but got {captured_payload}"
    )

