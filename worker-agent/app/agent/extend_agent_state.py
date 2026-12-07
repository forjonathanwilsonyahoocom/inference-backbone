from contracts.inference_contracts.agent_state_extended import (
    ExtendedAgentState,
    ExtendedAgentStateItem,
)
from observability.metrics import MetricsWrapper
from typing import Any
from contracts.inference_contracts.artifact_identifier import camelcase, ArtifactId
from contracts.inference_contracts.agent_state import AgentState
from contracts.inference_contracts.worker_agent_request import AgentRequest

def extend_item(execution_id: str,
                iteration_id: int, 
                item_id: int,
                name: str,
                state_part: Any) -> ExtendedAgentStateItem:
    t = type(state_part)
    return ExtendedAgentStateItem[t](
        id=ArtifactId(f"{execution_id.lower()}_state_{iteration_id}_{camelcase(name)}_{item_id}"),
        contains=state_part,
    )


def extend_state(config: AgentRequest, 
                 metrics: MetricsWrapper, 
                 iteration_id: int, 
                 agent_state: AgentState) -> ExtendedAgentState:
    extended = ExtendedAgentState()
    for name, value in agent_state:
        extended.state_parts[name] = []
        for i, item in enumerate(value):
            metrics.emit(metrics.get_counter_message(f"distillation_{name}", f"{name} state observed"))
            extended.state_parts[name].append(extend_item(config.execution_id, iteration_id, i, name, item))

    return extended



