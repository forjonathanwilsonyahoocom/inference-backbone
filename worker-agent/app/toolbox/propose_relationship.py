import json

from langchain.tools import tool
from typing import  Any, get_args
import json
from contracts.inference_contracts.info import EdgeType
from contracts.inference_contracts.artifact_identifier import ArtifactId, is_execution_id


accepted_edges = get_args(EdgeType)

PR_DOCSTRING = f"""record a proposed relationship between candidate chunks

Parameters
----------
about : str
    A short description of what the call is about, hint for summarization and retrieval.
source_id : str
    the first item in the relationship
target_id : str
    the second item in the relationship
relationship_type : str
    relationship_type is one of:
       {accepted_edges},     
explanation : str
    short summary of relationship 
confidence : float 
    0.0 to 1.0 assessment of certainty

Returns
-------
str
    JSON‑encoded representation of relationship.
    
"""
@tool(description = PR_DOCSTRING)
def propose_relationship(about: str, 
                         source_id: str,
                         target_id: str,
                         relationship_type: str,
                         explanation: str,
                         confidence: float) -> str:
    
    if relationship_type not in accepted_edges:
        raise ValueError(f"relationship_type must be one of: {accepted_edges}")

    try:
        source_id = ArtifactId(source_id)
    except Exception as e:
        if is_execution_id(source_id):
            source_id = ArtifactId(f"{source_id}_task_1")
        else:
            raise

    try:
        target_id = ArtifactId(target_id)
    except Exception as e:
        if is_execution_id(target_id):
            target_id = ArtifactId(f"{target_id}_task_1")
        else:
            raise

    payload = {
        "source_id": source_id,
        "target_id": target_id,
        "relationship_type": relationship_type,
        "explanation": explanation,
        "confidence": confidence,
    }
   
    return json.dumps(payload, ensure_ascii=False, indent=2)
        

def compress_propose_relationship(result: Any, limit: int) -> str:
    """Return unmodified."""
    
    return result
