from typing import Dict, List

from contracts.inference_contracts.agent_state_delta import ElementDelta, DeltaAction
from contracts.inference_contracts.agent_state_extended import ExtendedAgentStateItem, ExtendedAgentState
from contracts.inference_contracts.agent_state import Artifact, CompletedStep, Observation, Understanding, Hypothesis

def create_mock_item(contains, deltas: List[ElementDelta], item_id: str) -> ExtendedAgentStateItem:
    """Helper to create a mock ExtendedAgentStateItem."""
    return ExtendedAgentStateItem(
        deltas=deltas,
        id=item_id,
        contains=contains
    )

from agent.state_projection.Artifact import project_for_worker as proj_worker_artifact, project_for_delta as proj_delta_artifact

def test_artifact_projection():
    """Test worker and delta projections for Artifact."""
    # Setup mock types
    mock_artifact = Artifact(type = "file",
                             location = "test/path",
                             value = "test content snippet")

    # Setup mock deltas
    mock_delta_no_retire = ElementDelta(action = DeltaAction.REFINE,
                                        confidence = 0.9,
                                        prior_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                        latest_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                        text = "required",)

    mock_delta_retire = ElementDelta(action = DeltaAction.RETIRE,
                                     confidence = 0.9,
                                     prior_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                     latest_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                     text = "required",)

    # Test case 1: No RETIRE -> Should return markdown
    item_safe = create_mock_item(mock_artifact, [mock_delta_no_retire], "0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_artifact_1")
    worker_output_safe = proj_worker_artifact(item_safe)
    assert worker_output_safe is not None
    assert "Artifact ID: 0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_artifact_1" in worker_output_safe

    # Test case 2: Contains RETIRE -> Should return None
    item_retired = create_mock_item(mock_artifact, [mock_delta_retire], "0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_artifact_2")
    worker_output_retired = proj_worker_artifact(item_retired)
    assert worker_output_retired is None

    # Test delta projection (scaffolding)
    delta_output = proj_delta_artifact(item_safe)
    assert isinstance(delta_output, dict)

from agent.state_projection.CompletedStep import project_for_worker as proj_worker_completed, project_for_delta as proj_delta_completed

def test_completed_step_projection():
    """Test worker and delta projections for CompletedStep."""
    # Setup mock types
    mock_step = CompletedStep(step = "test step",
                              result = "test result snippet",
                              confidence = 0.95)

    # Setup mock deltas
    mock_delta_no_retire =ElementDelta(action = DeltaAction.REFINE,
                                       confidence = 0.9,
                                       prior_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                       latest_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                       text = "required",)

    mock_delta_retire =  ElementDelta(action = DeltaAction.RETIRE,
                                      confidence = 0.9,
                                      prior_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                      latest_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                      text = "required",)

    # Test case 1: No RETIRE -> Should return markdown
    item_safe = create_mock_item(mock_step, [mock_delta_no_retire], "0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_completedstep_1")
    worker_output_safe = proj_worker_completed(item_safe)
    assert worker_output_safe is not None
    assert "Completed Step ID: 0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_completedstep_1" in worker_output_safe

    # Test case 2: Contains RETIRE -> Should return None
    item_retired = create_mock_item(mock_step, [mock_delta_retire], "0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_completedstep_2")
    worker_output_retired = proj_worker_completed(item_retired)
    assert worker_output_retired is None

    # Test delta projection (scaffolding)
    delta_output = proj_delta_completed(item_safe)
    assert isinstance(delta_output, dict)

from agent.state_projection.Understanding import project_for_worker as proj_worker_understanding, project_for_delta as proj_delta_understanding

def test_understanding_projection():
    """Test worker and delta projections for Understanding."""
    # Setup mock types
    mock_understanding = Understanding(concept = "test concept",
                                       detail = "test detail snippet",
                                       confidence = 0.95)

    # Setup mock deltas
    mock_delta_no_retire = ElementDelta(action = DeltaAction.REFINE,
                                        confidence = 0.9,
                                        prior_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                        latest_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                        text = "required",)

    mock_delta_retire = ElementDelta(action = DeltaAction.RETIRE,
                                     confidence = 0.9,
                                     prior_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                     latest_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                     text = "required",)

    # Test case 1: No RETIRE -> Should return markdown
    item_safe = create_mock_item(mock_understanding, [mock_delta_no_retire], "0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_understanding_1")
    worker_output_safe = proj_worker_understanding(item_safe)
    assert worker_output_safe is not None
    assert "- Understanding (ID: 0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_understanding_1): 'test concept'" in worker_output_safe
    assert "- Action: REFINE, Latest ID: 0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1, Text: required..." in worker_output_safe

    # Test case 2: Contains RETIRE -> Should return None
    item_retired = create_mock_item(mock_understanding, [mock_delta_retire], "0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_understanding_2")
    worker_output_retired = proj_worker_understanding(item_retired)
    assert worker_output_retired is None

    # Test delta projection (scaffolding)
    delta_output = proj_delta_understanding(item_safe)
    assert isinstance(delta_output, dict)


from agent.state_projection.Hypothesis import project_for_worker as proj_worker_hypothesis, project_for_delta as proj_delta_hypothesis

def test_hypothesis_projection():
    """Test worker and delta projections for Hypothesis."""
    # Setup mock types
    mock_hypothesis = Hypothesis(hypothesis = "test hypothesis",
                                  source = "test source",
                                  status = "pending",
                                  confidence = 0.9)

    # Setup mock deltas
    mock_delta_no_retire = ElementDelta(action = DeltaAction.REFINE,
                                        confidence = 0.9,
                                        prior_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                        latest_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                        text = "required",)

    mock_delta_retire = ElementDelta(action = DeltaAction.RETIRE,
                                     confidence = 0.9,
                                     prior_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                     latest_id = "0f2daae0-d8a7-4734-8766-d086baaaef18_required_1_required_1",
                                     text = "required",)

    # Test case 1: No RETIRE -> Should return markdown
    item_safe = create_mock_item(mock_hypothesis, [mock_delta_no_retire], "0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_hypothesis_1")
    worker_output_safe = proj_worker_hypothesis(item_safe)
    assert worker_output_safe is not None
    assert "- Hypothesis (ID: 0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_hypothesis_1): 'test hypothesis'" in worker_output_safe

    # Test case 2: Contains RETIRE -> Should return None
    item_retired = create_mock_item(mock_hypothesis, [mock_delta_retire], "0f2daae0-d8a7-4734-8766-d086baaaef18_state_1_hypothesis_2")
    worker_output_retired = proj_worker_hypothesis(item_retired)
    assert worker_output_retired is None

    # Test delta projection (scaffolding)
    delta_output = proj_delta_hypothesis(item_safe)
    assert isinstance(delta_output, dict)
    
