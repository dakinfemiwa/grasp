from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.engine.base import FieldKind
from app.models.enums import EvidenceOutcome, ReviewStatus, StepOutcome

MAX_SEED = 2**31 - 1


class ScenarioOut(BaseModel):
    id: str
    version: int
    title: str
    presentation: str
    review_status: ReviewStatus


class TemplateOut(BaseModel):
    id: str
    version: int
    title: str
    domain: str
    primary_objective: str
    secondary_objectives: list[str]
    spec_refs: list[str] = Field(description="Pearson Edexcel 9MA0 (Issue 4) theme or content numbers")
    review_status: ReviewStatus
    scenarios: list[ScenarioOut]


class CreateInstanceIn(BaseModel):
    template_id: str | None = Field(default=None, description="Defaults to a random servable template.")
    topic: str | None = Field(default=None, max_length=60, description="A topic slug: any of its question types.")
    scenario_id: str | None = Field(default=None, description="Defaults to a scenario picked from the seed.")
    avoid_template_id: str | None = Field(
        default=None, max_length=60, description="Pick a different model from this one, if another is available."
    )
    seed: int | None = Field(default=None, ge=0, le=MAX_SEED, description="Defaults to a random seed.")


class ObjectiveTag(BaseModel):
    id: str
    is_primary: bool


class ResponseFieldOut(BaseModel):
    name: str
    label: str
    kind: FieldKind
    help: str
    options: list[str]
    unit: str | None


class HintOut(BaseModel):
    id: str
    objective: str
    text: str


class GraphOut(BaseModel):
    """A curve to draw, and the same whole-number points as a table for anyone who cannot use the picture."""

    label: str
    x_range: tuple[int, int]
    y_range: tuple[int, int]
    curve: list[tuple[float, float]]
    table: list[tuple[int, int]]


class InstanceOut(BaseModel):
    """What a student sees before answering: no expected answer or worked solution."""

    id: int
    template_id: str
    template_version: int
    scenario: ScenarioOut
    prompt: str
    figures: list[GraphOut] = []
    difficulty: int
    objectives: list[ObjectiveTag]
    response_fields: list[ResponseFieldOut]
    hints: list[HintOut]


class AttemptIn(BaseModel):
    response: dict[str, Any] = Field(description="Validated against the template's response model.")
    hints_used: list[str] = Field(default_factory=list, max_length=20)
    time_taken_ms: int | None = Field(default=None, ge=0)


class MarkedStepOut(BaseModel):
    step: str
    objective: str
    outcome: StepOutcome
    feedback: str


class WorkedStepOut(BaseModel):
    objective: str
    title: str
    text: str


class AttemptOut(BaseModel):
    evidence_id: int
    attempt_number: int
    outcome: EvidenceOutcome
    steps: list[MarkedStepOut]
    objective_outcomes: dict[str, StepOutcome]
    expected_answer: dict[str, Any]
    worked_solution: list[WorkedStepOut]


class ObjectiveEvidenceOut(BaseModel):
    """Counts of recorded evidence for one objective. Not a mastery estimate."""

    id: str
    title: str
    correct: int
    incorrect: int
    missing: int
    last_outcome: StepOutcome | None
    last_at: datetime | None


class RecentAttemptOut(BaseModel):
    evidence_id: int
    instance_id: int
    template_id: str
    template_title: str
    scenario_title: str
    attempt_number: int
    outcome: EvidenceOutcome
    created_at: datetime


class EvidenceSummaryOut(BaseModel):
    note: str = "Counts from your first answer to each question. This is not an estimate of mastery."
    total_attempts: int
    objectives: list[ObjectiveEvidenceOut]
    recent: list[RecentAttemptOut]
