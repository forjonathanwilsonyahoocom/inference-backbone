from pydantic import BaseModel, Field
from typing import Generic, TypeVar, Literal
from contracts.inference_contracts.artifact_identifier import ArtifactId
from datetime import datetime

class InfoNode(BaseModel):
    """For objects that are created by llm.with_structured_output
    these can be sent alongside with framework supplied info
    for enrichment of persisted artifacts without llm context pollution
    """
    id: ArtifactId
    source_id: ArtifactId | None = None #used when pulling extracting many infoNodes from one source (like AgentState)
    execution_id: str | None 
    model: str | None  = None #used on episode or other where model is not on contains
    instance_number_start: int | None = None
    instance_number_end: int | None = None
    content_hash: str | None = None 

T = TypeVar("T")

class InfoContainer(BaseModel, Generic[T]):
    info: InfoNode
    contains: T

EdgeType = Literal[
    "connects",
    "supports",
    "contradicts",
    "qualifies",
    "supersedes",
    "derived_from",
    "depends_on",
    "reports",
    "related_to",
    "refines",
    "generalizes",
    "specializes"
]

class InfoEdge(BaseModel):
    """A typed, directed relationship between graph objects."""

    id: str
    source_id: str #deliberately loose to allow connection from node OR edge
    source_type: str #because ids may over lap on diff types 
    target_id: str #deliberately loose to allow connection to node OR edge
    target_type: str #because ids may over lap on diff types 
    type: EdgeType
    context: str | None = None
    weight: float | None = Field(default=None, ge=0, le=1)
    confidence: float | None = Field(default=None, ge=0, le=1) #place holder for now
    execution_id: str | None = None

    model_name: str
      
    observed_at: datetime
    retrieved_at: datetime

    
