from enum import Enum
from pydantic import BaseModel, Field, ConfigDict


class StructuredModel(BaseModel):
    """Base configuration for structured transformation outputs."""
    model_config = ConfigDict(extra="forbid")


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EpistemicStatus(str, Enum):
    VERIFIED = "verified"
    HISTORICAL = "historical"
    INFERRED = "inferred"
    UNRESOLVED = "unresolved"


# --------------------------------------------------
# Task Understanding
# --------------------------------------------------

class TaskUnderstanding(StructuredModel):
    objective: str
    scope: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


# --------------------------------------------------
# Context Assessment
# --------------------------------------------------

class VerifiedFact(StructuredModel):
    fact: str
    source: str
    confidence: float = Field(ge=0.0, le=1.0)


class HistoricalDecision(StructuredModel):
    decision: str
    source: str | None = None
    rationale: str | None = None
    confidence: float | None = Field(
        default=None, ge=0.0, le=1.0
    )


class SupersededDecision(StructuredModel):
    decision: str
    superseded_by: str | None = None
    reason: str | None = None
    source: str | None = None


class KnownDiscrepancy(StructuredModel):
    subject: str
    description: str
    resolution: str | None = None
    source: str | None = None


class ContextAssessment(StructuredModel):
    verified_facts: list[VerifiedFact] = Field(
        default_factory=list
    )
    historical_decisions: list[HistoricalDecision] = Field(
        default_factory=list
    )
    superseded_decisions: list[SupersededDecision] = Field(
        default_factory=list
    )
    known_discrepancies: list[KnownDiscrepancy] = Field(
        default_factory=list
    )


# --------------------------------------------------
# Unresolved Items
# --------------------------------------------------

class UnresolvedItem(StructuredModel):
    question: str
    priority: Priority = Priority.MEDIUM
    evidence: str | None = None
    blocking: bool = False


# --------------------------------------------------
# Worker Instructions
# --------------------------------------------------

class WorkerInstructions(StructuredModel):
    objective: str
    preconditions: list[str] = Field(
        default_factory=list
    )
    steps: list[str] = Field(
        default_factory=list
    )
    constraints: list[str] = Field(
        default_factory=list
    )
    success_criteria: list[str] = Field(
        default_factory=list
    )
    report_requirements: list[str] = Field(
        default_factory=list
    )


# --------------------------------------------------
# Root Model
# --------------------------------------------------

class MissionContext(StructuredModel):
    task_understanding: TaskUnderstanding
    context: ContextAssessment
    unresolved: list[UnresolvedItem] = Field(
        default_factory=list
    )
    worker_instructions: WorkerInstructions
