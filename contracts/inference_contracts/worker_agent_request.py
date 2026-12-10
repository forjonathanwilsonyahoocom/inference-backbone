from typing import Optional, List, Tuple, Dict
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# 1) Scaffold – full shape, but only request, base_url and mode are required
#    Every other field is Optional (defaults to None)
# ---------------------------------------------------------------------------
class AgentRequest(BaseModel):
    request: str                    # ← required
    base_url: str                   # ← required
    mode: str                       # ← required
    system_message: Optional[str] = None
    execution_id: Optional[str] = None
    max_iterations: Optional[int] = None
    truncate_at: Optional[int] = None
    distill_at: Optional[int] = None
    compression_tiers: Optional[List[Tuple[int, int]]] = None
    compression_adjust_by_utility: Optional[float] = None
    worker_model: Optional[str] = None
    worker_temp: Optional[float] = None
    worker_num_ctx: Optional[int] = None
    worker_num_predict:  Optional[int] = None
    distillation_model: Optional[str] = None
    distillation_temp: Optional[float] = None
    distillation_num_ctx: Optional[int] = None
    distillation_num_predict:  Optional[int] = None
    distillation_delta_model: Optional[str] = None
    verbose: Optional[bool] = None


class AgentRequestInfoLimiter(BaseModel):
    """
    Defines the information visibility and edge creation
    permissions for an adjudicatrix agent execution.
    | Whitelist value | Meaning |
    |---|---|
    | Execution absent | Forbidden |
    | Execution present, empty dict | All info types permitted |
    | Info type absent | Forbidden |
    | Source type present, empty list | All source types permitted |
    | Source type absent from nonempty list | Forbidden |
    """
    # Optional: empty dict means "no whitelist" -> allow all (both tools and the
    # contract treat a missing/empty whitelist as "allow all"). A *nonempty*
    # whitelist restricts which info types are searchable and which executions may
    # be edge targets.
    whitelist: Dict[str, Dict[str, List[str]]] = {}
    #info search whitelist
    #    filters visibility in the form: 
    #        whitelist = {<execution_id> : { <allowed info type> : [<allowed source types>],
    #                                        <allowed info type> : [<allowed source types>],
    #                                            ...}}
    #        empty dict or list means allow all
    edge_source_execution_id: str
    #when creating edges, agent can only create edges:
    #   starting from artifacts in this execution
    #   ending on artifacts from whitelist executions
    
class AgentRequestExtended(BaseModel):
    agent_request: AgentRequest
    agent_request_info_limiter: AgentRequestInfoLimiter
