from typing import Optional, List, Tuple, Dict, Literal
from pydantic import BaseModel

AgentToolKit = Literal["worker_tools", 
                       "knowledge_tools", 
                       "adjudicator_tools",
                       "context_expansion_tools",
                       ]
# ---------------------------------------------------------------------------
# 1) Scaffold – full shape, but only request, base_url and mode are required
#    Every other field is Optional
# ---------------------------------------------------------------------------
class AgentRequest(BaseModel):
    request: str                    # ← required
    base_url: str                   # ← required
    mode: AgentToolKit              # ← required
    system_message: Optional[str] = None
    execution_id: Optional[str] = None
    max_iterations: Optional[int] = 150
    truncate_at: Optional[int] = 20_000
    distill_at: Optional[int] = 2_000
    compression_tiers: Optional[List[Tuple[int, int]]] = [(10, 2000), (5, 5000), (3, 10000)] #this is a char count
    compression_adjust_by_utility: Optional[float] = 1.2
    worker_model: Optional[str] = "gpt-oss:20b"
    worker_temp: Optional[float] = 0.8
    worker_num_ctx: Optional[int] = 40_960
    worker_num_predict:  Optional[int] = 10_000
    async_distillation: Optional[bool] = False
    distillation_model: Optional[str] = "llama3.2:3b"
    distillation_base_url: Optional[str] = None #setting up for the upcoming hardware, will default to base_url
    distillation_temp: Optional[float] = 0.8
    distillation_num_ctx: Optional[int] = 10000
    distillation_num_predict:  Optional[int] = 5000
    distillation_delta_model: Optional[str] = "llama3.2:3b"
    distillation_delta_base_url: Optional[str] = None #setting up for the upcoming hardware, will default to base_url
    distillation_delta_temp: Optional[float] = 0.8 
    distillation_delta_num_ctx: Optional[int] = 10000
    distillation_delta_num_predict:  Optional[int] = 5000
    verbose: Optional[bool] = False
    internal_flags: Optional[Dict] = {} #this is internal use
    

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
