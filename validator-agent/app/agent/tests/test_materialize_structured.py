import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pydantic import BaseModel
from agent.materialize_structured import extract_structured
from main import MaterializeStructured
from contracts.inference_contracts.episode import Episode
from observability.metrics import MetricsWrapper

test_episode = Episode(
    mission="Complete the data analysis task.",
    outcome="success",
    significant_events=[
        "Data was collected successfully.",
        "Analysis was performed without errors."
    ],
    findings=[
        "Data shows a positive trend.",
        "No anomalies were detected."
    ],
    lessons=[
        "Ensure data sources are verified before analysis."
    ],
    unresolved_questions=[
        "Why was there a delay in data collection?"
    ],
    evidence_refs=[
        "event_001",
        "event_002"
    ]
)

@pytest.mark.asyncio
@patch("agent.materialize_structured.ChatOllama")
async def test_extract_structured_success(mock_chat_ollama):
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_llm
    mock_llm.ainvoke = AsyncMock(return_value=test_episode)
    mock_chat_ollama.return_value = mock_llm

    mock_metrics = MetricsWrapper("test", is_mock=True)

    req = MaterializeStructured(
        model="gpt-oss:20b",
        temp=0.8,
        num_ctx=40960,
        num_predict=10000,
        prompt="Episode Prompt Text",
        type_name="episode",
        text="Sample report text",
    )

    result = await extract_structured(mock_metrics, req)

    assert isinstance(result, Episode)
    mock_llm.ainvoke.assert_awaited_once()


@pytest.mark.asyncio
@patch('agent.materialize_structured.ChatOllama')
async def test_extract_structured_failure(mock_chat_ollama):
    # Mock the ChatOllama client to raise an exception
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_llm
    mock_llm.ainvoke.side_effect = Exception("LLM Error")
    mock_chat_ollama.return_value = mock_llm

    # Create a mock MetricsWrapper
    mock_metrics = MetricsWrapper("test", is_mock=True)

    # Create a MaterializeStructured request
    req = MaterializeStructured(
        model="gpt-oss:20b",
        temp=0.8,
        num_ctx=40960,
        num_predict=10000,
        prompt="Episode Prompt Text",
        type_name="episode",
        text="Sample report text"
    )

    # Call the function
    result = await extract_structured(mock_metrics, req)

    # Assertions
    assert result is None
    assert mock_llm.ainvoke.call_count == 3  # Should attempt 3 times
