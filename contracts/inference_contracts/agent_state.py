# schema_v2.py
from __future__ import annotations

from typing import Any, List, Literal
from pydantic import BaseModel, field_validator, Field
from contracts.inference_contracts.artifact_identifier import ArtifactId

# --------------------------------------------------------------------------- #
# 1️⃣  Artifact
# --------------------------------------------------------------------------- #
ArtifactType = Literal["file", "web_fetch", "llm_intent"]
DecisionState = Literal["pending", "accepted", "rejected"]

class Artifact(BaseModel):
    """Represents a useful fragment of a tool’s output."""
    location: str = Field(description="filename or source of Artifact")
    type: ArtifactType
    value: str = Field(description="a snippet from the artifact")

    @field_validator("location", "value")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("must not be empty")
        return v


# --------------------------------------------------------------------------- #
# 2️⃣  Observation
# --------------------------------------------------------------------------- #
class Observation(BaseModel):
    statement: str
    source: str = Field(description="filename or source of Observation")
    confidence: float

    @field_validator("statement", "source")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("must not be empty")
        return v

    @field_validator("confidence")
    @classmethod
    def in_range(cls, v: float) -> float:
        if not 0 <= v <= 1:
            raise ValueError("confidence must be between 0 and 1")
        return v


# --------------------------------------------------------------------------- #
# 3️⃣  Understanding
# --------------------------------------------------------------------------- #
class Understanding(BaseModel):
    concept: str = Field(description="high level explanation of Understanding")
    detail: str = Field(description="description of Understanding")
    confidence: float

    @field_validator("concept", "detail")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("must not be empty")
        return v

    @field_validator("confidence")
    @classmethod
    def in_range(cls, v: float) -> float:
        if not 0 <= v <= 1:
            raise ValueError("confidence must be between 0 and 1")
        return v
# --------------------------------------------------------------------------- #
# 4️⃣  Hypothesis
# --------------------------------------------------------------------------- #
HypothesisStatus = Literal["pending", "supported", "ruled‑out"]


class Hypothesis(BaseModel):
    hypothesis: str = Field(description="statement of hypothesis")
    source: str = Field(description="what hypothesis is based on")
    status: HypothesisStatus
    confidence: float


    @field_validator("hypothesis", "source")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("must not be empty")
        return v


    @field_validator("confidence")
    @classmethod
    def in_range(cls, v: float) -> float:
        if not 0 <= v <= 1:
            raise ValueError("confidence must be between 0 and 1")
        return v


# --------------------------------------------------------------------------- #
# 5️⃣  Completed Step
# --------------------------------------------------------------------------- #
class CompletedStep(BaseModel):
    step: str = Field(description="description of what was attempted")
    result: str = Field(description="outcome of step")
    confidence: float

    @field_validator("step", "result")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("must not be empty")
        return v

    @field_validator("confidence")
    @classmethod
    def in_range(cls, v: float) -> float:
        if not 0 <= v <= 1:
            raise ValueError("confidence must be between 0 and 1")
        return v


# --------------------------------------------------------------------------- #
# 5️⃣  Completed Step
# --------------------------------------------------------------------------- #
class Decision(BaseModel):
    subject: str = Field(description="domain of decision")
    question: str = Field(description="what are we deciding")
    confidence: float
    status: DecisionState

    @field_validator("subject", "question")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("must not be empty")
        return v

    @field_validator("confidence")
    @classmethod
    def in_range(cls, v: float) -> float:
        if not 0 <= v <= 1:
            raise ValueError("confidence must be between 0 and 1")
        return v


# --------------------------------------------------------------------------- #
# 6️⃣  Root Model – the overall “state” container
# --------------------------------------------------------------------------- #
class AgentState(BaseModel):
    """
    A container for the various artifacts the agent has produced.
    """
    
    artifacts: List[Artifact] = []
    observations: List[Observation] = []
    understandings: List[Understanding] = []
    hypotheses: List[Hypothesis] = []
    completed_steps: List[CompletedStep] = []
    decisions: List[Decision] = []

    # ---- before‑mode list coercion ---------------------------------------
    @field_validator(
        "artifacts",
        "observations",
        "understandings",
        "hypotheses",
        "completed_steps",
        "decisions",
        mode="before",
    )
    @classmethod
    def ensure_list(cls, v: Any) -> List[Any]:
        """
        If a single dict (or even a single primitive) is supplied, wrap it in
        a list so that the normal validators get a list to work on.
        """
        if isinstance(v, list):
            return v
        # Special case: a string, int, etc. – just wrap it
        return [v]


# --------------------------------------------------------------------------- #
# 7️⃣  Quick sanity‑check
# --------------------------------------------------------------------------- #
def test_state_object():
     # Single artifact dict – gets wrapped into a list automatically
     state = AgentState(
         artifacts={"id": "a1", "type": "file", "value": "def foo(): pass"},
         observations=[
             {"statement": "The file contains a function",
              "source": "a1",
              "confidence": 0.95}
         ],
         understandings=[{"concept": "Python function",
                          "detail": "Simple function definition.",
                          "confidence": 0.95}],
         hypotheses=[{"hypothesis": "The function does something",
                       "status": "pending",
                       "confidence": 0.5}],
         completed_steps=[{"step": "Load file",
                           "result": "Read a1 successfully.",
                           "confidence": 0.95}],
         decisions=[{"subject": "Load file",
                           "question": "Read a1 successfully?",
                           "status" : "pending",
                           "confidence": 0.95}]
     )

     print(state.json(indent=2))

