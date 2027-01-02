from typing import Optional, Dict, List
from contracts.inference_contracts.agent_state_extended import ExtendedAgentStateItem
from contracts.inference_contracts.agent_state import Decision
from contracts.inference_contracts.agent_state_delta import ElementDelta, DeltaAction

def project_for_worker(item: ExtendedAgentStateItem[Decision]) -> Optional[str]:
    """
    Per-type worker projection for Decision.

    Returns markdown string for one item, or None if it should not appear
    in the worker's context (e.g., contains RETIRE action).
    """
    # Rule: Never send retired text to the LLM.
    if any(delta.action == DeltaAction.RETIRE for delta in item.deltas):
        return None

    # Rule: Return markdown string with the elements of the contains
    # for each of the deltas: action, latest_id, and text
    
    # If no deltas, return a simple markdown summary of the item
    if not item.deltas:
        return f"- Subject: '{item.contains.subject}' (Question: {item.contains.question}, Status: {item.contains.status}, Confidence: {item.contains.confidence:.2f})"

    # If deltas exist, summarize the item + its deltas
    delta_lines = []
    for delta in item.deltas:
        action_str = delta.action.value.upper()
        latest_id_str = delta.latest_id if delta.latest_id else "N/A"
        text_str = delta.text if delta.text else "N/A"
        delta_lines.append(f"  - Action: {action_str}, Latest ID: {latest_id_str}, Text: {text_str[:100]}...") # Truncate text for brevity
    
    return f"- Decision (ID: {item.id}):  Subject: '{item.contains.subject}' (Question: {item.contains.question}, Status: {item.contains.status}, Confidence: {item.contains.confidence:.2f})\n" + "\n".join(delta_lines)

def project_for_delta(item: ExtendedAgentStateItem[Decision]) -> Dict:
    """
    Per-type delta extractor projection for Decision.
    Scaffolding: just model_dump the input.
    """
    # This pass is scaffolding as per intent.
    return item.model_dump()
