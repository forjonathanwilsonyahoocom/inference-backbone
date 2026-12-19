from typing import Tuple, Any, Optional, List, Dict
from uuid import uuid7
from pydantic import BaseModel
from contracts.inference_contracts.agent_state_delta import DistillationDelta
from contracts.inference_contracts.agent_state_extended import ExtendedAgentState
from contracts.inference_contracts.worker_agent_request import AgentRequest
from prompts.worker import DEFAULT_SYSTEM_PROMPT
from prompts.adjudicator import ADJUDICATOR_PROMPT
from prompts.knowledge import KNOWLEDGE_WORK_PROMPT
from prompts.context_expander import CONTEXT_EXPANSION_PROMPT

# ---------------------------------------------------------------------------
# 2) Materialization – replace every None with the implementation default
# ---------------------------------------------------------------------------
def materialize_agent_request(scaffold: AgentRequest) -> AgentRequest:
    
    default_prompt = DEFAULT_SYSTEM_PROMPT
    if scaffold.mode == "knowledge_tools":
        default_prompt = KNOWLEDGE_WORK_PROMPT
    elif scaffold.mode == "adjudicator_tools":
        default_prompt = ADJUDICATOR_PROMPT
    elif scaffold.mode == "context_expansion_tools":
        default_prompt = CONTEXT_EXPANSION_PROMPT
        
    return AgentRequest(
        request=scaffold.request,
        base_url=scaffold.base_url,
        mode=scaffold.mode,
        system_message=scaffold.system_message if scaffold.system_message is not None else default_prompt,
        execution_id=scaffold.execution_id if scaffold.execution_id is not None else str(uuid7()),
        max_iterations=scaffold.max_iterations if scaffold.max_iterations is not None else 150,
        truncate_at=scaffold.truncate_at if scaffold.truncate_at is not None else 20_000, #this is a token estimate
        distill_at=scaffold.distill_at if scaffold.distill_at is not None else 2_000, #this is a token estimate
        compression_tiers=scaffold.compression_tiers if scaffold.compression_tiers is not None else [(10, 2000), (5, 5000), (3, 10000)], #this is a char count
        compression_adjust_by_utility=scaffold.compression_adjust_by_utility if scaffold.compression_adjust_by_utility is not None else 1.2,
        worker_model=scaffold.worker_model if scaffold.worker_model is not None else "gpt-oss:20b",
        worker_temp=scaffold.worker_temp if scaffold.worker_temp is not None else 0.01,
        worker_num_ctx=scaffold.worker_num_ctx if scaffold.worker_num_ctx is not None else 40_960,
        worker_num_predict=scaffold.worker_num_predict if scaffold.worker_num_predict is not None else 20_000,
        distillation_model=scaffold.distillation_model if scaffold.distillation_model is not None else "gpt-oss:20b",
        distillation_temp=scaffold.distillation_temp if scaffold.distillation_temp is not None else 0.01,
        distillation_num_ctx=scaffold.distillation_num_ctx if scaffold.distillation_num_ctx is not None else 40_960,
        distillation_num_predict=scaffold.distillation_num_predict if scaffold.distillation_num_predict is not None else 20_000,
        distillation_delta_model=scaffold.distillation_delta_model if scaffold.distillation_delta_model is not None else "gpt-oss:20b",
        verbose=scaffold.verbose if scaffold.verbose is not None else False,
        internal_flags={},
    )

    
class ToolCallResultWrapper(BaseModel):
    """One captured result of a single tool call made by the agent.

    The loop used to hold a single ``ToolCallResultWrapper`` per turn.
    It now holds a *list* of them, so one turn can issue several tool
    calls and every result is preserved independently of the
    compression tier that applies to it.

    ``tool_call_result`` is the raw payload returned by the tool.
    ``tool_call_result_compressed`` is the value actually shown back to
    the LLM, and ``tool_call_result_chunks`` holds the ranked evidence
    fragments that back that compressed value.
    """

    tool_call_id: str
    tool_call_result: Any = None
    tool_call_result_instance_number: int = None
    tool_call_result_compressed: Any = None
    tool_call_result_chunks: List[Dict] = None
    tool_call_result_chunk_query: str = None
    tool_call_result_utility: float = None
    tool_call_fingerprint: Optional[str] = None
    result_fingerprint: Optional[str] = None
    compression_limit: Optional[int] = None
    tool_name: Optional[str] = None
    stagnant_count: int = 0
    is_silenced: bool = False #set to remove from context


class Iteration(BaseModel):
    iteration: int
    model_response: Any = None
    model_response_compressed: Any = None
    model_response_instance_number: int = None
    compression_limit: Optional[int] = None
    tool_call_results: List[ToolCallResultWrapper] = []
    is_summarized: bool = False #this iteration is already in the distillation


def find_tool_call_result(wrappers: List[ToolCallResultWrapper], tool_call_id: str) -> Optional[ToolCallResultWrapper]:
    """Return the wrapper whose ``tool_call_id`` matches, or None."""
    for wrapper in wrappers:
        if wrapper.tool_call_id == tool_call_id:
            return wrapper
    return None


class Compaction(BaseModel):
    states: List[ExtendedAgentState] = [] #holds the progressive original agent state objects with attached ids
    aggregation: ExtendedAgentState = None #holds the aggregate state, with delta lists, to be projected for the llm
    aggregation_worker_projection: str = None
    summary_deltas: List[DistillationDelta] = [] #holds the list of delta update from the summary_aggregate to the latest summary
    fallback: str = ""  # only holds a mechanically extracted string when llm call fails multiple times TODO: Clean this out
    upto: int = 0       # history[:upto] is in the compaction
    truncated_at: int = -1 #signal for compressor to stop handling


