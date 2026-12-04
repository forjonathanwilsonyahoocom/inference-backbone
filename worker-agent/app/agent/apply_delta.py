from typing import Dict, List, Any, Optional
from contracts.inference_contracts.agent_state_delta import ElementDelta, DeltaAction, DistillationDelta
from contracts.inference_contracts.artifact_identifier import get_artifact_id_part, ArtifactIdPart
from observability.metrics import MetricsWrapper
from contracts.inference_contracts.agent_state_extended import (
    ExtendedAgentState,
    ExtendedAgentStateItem,
)

# Helper to find an item by ID within a specific section list
#use the item id prefix as a section name match
def _find_extended_item_by_id(aggregate: ExtendedAgentState, item_id: str) -> Optional[ExtendedAgentStateItem]:
    if item_id is not None:
        find_section = get_artifact_id_part(item_id, ArtifactIdPart.TYPE_2)
        if find_section is not None:
            for section, items in aggregate.state_parts.items():
                if section.startswith(find_section[:4]):
                    for item in items:
                        if item.id == item_id:
                            return item
    return None
    
def apply_delta_to_aggregate(metrics: MetricsWrapper,  
                             last_aggregate: ExtendedAgentState, 
                             latest_extended_state: ExtendedAgentState, 
                             new_delta: DistillationDelta) -> ExtendedAgentState:
    # first Deep copy the last aggregate to ensure immutability of the source state
    aggregate = last_aggregate.model_copy(deep=True)

    # then lets add all items from the latest_extended_state to the aggregate
    for name, state_parts in latest_extended_state.state_parts.items():
        aggregated_parts = aggregate.state_parts.get(name, [])
        for item in state_parts:
            aggregated_parts.append(item)
        aggregate.state_parts[name] = aggregated_parts
        
    #finally lets add the deltas
    if new_delta is not None:
        for section, deltas in new_delta:
            for delta in deltas:
                target = _find_extended_item_by_id(aggregate, delta.prior_id)
                source = _find_extended_item_by_id(aggregate, delta.latest_id)
                
                target_type = get_artifact_id_part(delta.prior_id, ArtifactIdPart.TYPE_2) if target is not None else delta.prior_id
                source_type = get_artifact_id_part(delta.latest_id, ArtifactIdPart.TYPE_2) if source is not None else delta.latest_id
                    
                if target and source:
                    metrics.emit(metrics.get_counter_message(f"distillation_{source_type}_{delta.action.value}_{target_type}", f"{section} state observed"))
                    target.deltas.append(delta)
                else:
                    if target is None:
                        metrics.emit(metrics.get_counter_message(f"distillation_{target_type}_hallucination", f"{target_type} hallucination observed"))
                    if source is None:
                        metrics.emit(metrics.get_counter_message(f"distillation_{source_type}_hallucination", f"{source_type} hallucination observed"))
                    print("delta contains hallucination", delta)
    
    return aggregate
        
        
