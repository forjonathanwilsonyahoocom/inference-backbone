import os
import requests
import json
from typing import List, Dict, Any, get_args
from uuid import uuid7
from langchain.tools import tool
from typing import List, Dict, Optional
from datetime import datetime, UTC
from agent.models import Iteration
from contracts.inference_contracts.worker_agent_request import AgentRequestInfoLimiter, AgentRequest
from contracts.inference_contracts.info import EdgeType, InfoEdge
from contracts.inference_contracts.artifact_identifier import ArtifactId
import json



accepted_edges = get_args(EdgeType)

FGE_DOCSTRING = f"""Create Edge in Knowledge graph

Parameters
----------
about : str
    A short description of what the call is about, hint for summarization and retrieval.
source_info_id : str
    the first info_id in the relationship
    UUID7[_type_number]+ identifier, EXAMPLES: [01a242d6-d651-71e5-926b-b48655ae1e26_state_23, 01a242d6-d651-71e5-926b-b48655ae1e26_state_23_observation_30
relationship_type : str
    relationship_type is one of:
       {accepted_edges},     
target_info_id : str
    the second info_id in the relationship
    UUID7[_type_number]+ identifier, EXAMPLES: [01a242d6-d651-71e5-926b-b48655ae1e26_state_23, 01a242d6-d651-71e5-926b-b48655ae1e26_state_23_observation_30
weight : float
    the strength of this relationship
confidence: float
    confidence in this edge assignment
Returns
-------
str
    JSON‑encoded representation of edge
    
"""


class FormGraphEdgeWrapper:
    """
    * holds the config AgentRequestInfoLimiter
    * provides @tool curry interface from signature shown to llm to what function requires 
    """
    def __init__(self, limiter: AgentRequestInfoLimiter, config: AgentRequest):
        self.limiter: AgentRequestInfoLimiter = limiter
        self.config: AgentRequest = config
        
    def get_form_graph_edge(self):
        @tool(description = FGE_DOCSTRING)
        def form_graph_edge(about: str, weight: float, confidence: float, source_info_id: str, relationship_type: str, target_info_id: str) -> str:
    
            return form_graph_edge_function(self.config, self.limiter, about, weight, confidence, source_info_id, relationship_type, target_info_id)
        return form_graph_edge
                

def form_graph_edge_function(config: AgentRequest, limiter: AgentRequestInfoLimiter, about: str, weight: float, confidence: float, source_info_id: str, relationship_type: str, target_info_id: str) -> str:
    """Internal helper for :func:`FormGraphEdgeWrapper.get_form_graph_edge`.

    Parameters
    ----------
    config: AgentRequest
        for harvesting current execution details
    limiter: AgentRequestInfoLimiter
        filters visibility in the form: 
            whitelist = {<execution_id> : ...}
                execution ids are required
            edge_source_execution_id: str
                when creating edges, agent can only create edges:
                    starting from artifacts in this execution
                    ending on artifacts from whitelist executions
    Returns
    -------
    str
        JSON‑encoded edge.
    """
    
    if relationship_type not in accepted_edges:
        raise ValueError(f"relationship_type must be one of: {accepted_edges}")
    
    source_id = ArtifactId(source_info_id)
        
  
    if not source_id.execution_id == limiter.edge_source_execution_id:
         raise ValueError(f"source_info_id must be from execution {limiter.edge_source_execution_id}")


    target_id = ArtifactId(target_info_id)
       
    if not target_id.execution_id in limiter.whitelist:
         raise ValueError(f"target_info_id must be from a whitelisted execution {list(limiter.whitelist.keys())}")

    source_type = source_id.type_1
        
    if source_id.type_2:
       source_type = f"{source_id.type_1}_{source_id.type_2}"
    
      
    target_type = target_id.type_1

    if target_id.type_2:
        target_type = f"{target_id.type_1}_{target_id.type_2}"
    
    now = datetime.now(UTC).isoformat()
    payload = InfoEdge(
        id = str(uuid7()),
        source_id=source_id,
        source_type = source_type,
        target_id=target_id,
        target_type = target_type,
        type=relationship_type,
        context="adjudicator run",
        weight=weight,
        confidence=confidence,
        execution_id = config.execution_id,
        model_name=config.worker_model,
        observed_at=now,
        retrieved_at=now,
    )
        
    try:
        resp = requests.post("http://backbone-api:8000/ingest/edge", json=payload.model_dump(mode="json"), timeout=10)
        resp.raise_for_status()
        
        return json.dumps(resp.json(), ensure_ascii=False, indent=2)
    except Exception as e:
        raise ValueError(f"ingest edge failed {e}") from e
        

def compress_form_graph_edge(result: Any, limit: int) -> str:
    """Return without compression."""
    
    return result
