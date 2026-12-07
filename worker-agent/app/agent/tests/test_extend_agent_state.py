from contracts.inference_contracts.agent_state import AgentState
from contracts.inference_contracts.worker_agent_request import AgentRequest
from agent.extend_agent_state import extend_state
from observability.metrics import MetricsWrapper
from agent.models import materialize_agent_request
import pytest

@pytest.fixture
def metrics():
    return MetricsWrapper("test", is_mock=True)


@pytest.fixture
def config():
    # Set distill_at high to avoid actual LLM calls
    return materialize_agent_request(AgentRequest(request="test",
                                                  base_url="somewhere",
                                                  mode="worker_tools",
                                                  distill_at=10000))


def get_state_1():
    return AgentState(
        observations=[],
        artifacts=[
            {"location": "some/path/to_file.py", "type": "file", "value": "some text"}
        ],
        understandings=[],
        hypotheses=[],
        completed_steps=[],
    )


def test_extend_state(metrics, config):
    extended = extend_state(config, metrics, 1, get_state_1())

    assert "state_1_artifacts_0" in extended.state_parts["artifacts"][0].id
    assert 0 == len(extended.state_parts["understandings"])

