from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MAX_SEED = 2**31 - 1


class _Strict(BaseModel):
    # Unknown fields are rejected, so e.g. a `lean_source` payload is a validation error, not ignored input.
    model_config = ConfigDict(extra="forbid")


class CreateAttemptIn(_Strict):
    family_id: str | None = Field(default=None, max_length=60)
    seed: int | None = Field(default=None, ge=0, le=MAX_SEED)


class WorkingsIn(_Strict):
    format: Literal["math"]
    expression: str = Field(min_length=1, max_length=120)


class OperationIn(_Strict):
    rule_id: Literal[
        "algebra.add_both", "algebra.subtract_both", "algebra.multiply_both", "algebra.divide_both",
        "algebra.expand_brackets", "algebra.simplify",
    ]
    argument: str | None = Field(default=None, max_length=20)


class StepIn(_Strict):
    client_step_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.:-]+$")
    sequence: int = Field(ge=1, le=100)
    workings: WorkingsIn
    claimed_reason: str | None = Field(default=None, max_length=200)
    claimed_operation: OperationIn | None = None


class CandidateOut(BaseModel):
    rule_id: str
    label: str
    argument: str | None


class StepOut(BaseModel):
    sequence: int
    client_step_id: str
    expression: str
    claimed_reason: str | None
    interpretation_status: Literal["matched", "ambiguous", "unknown"]
    candidate_operations: list[CandidateOut]
    claimed_reason_status: Literal["consistent", "inconsistent", "unrecognised", "not_given"]
    verification_status: str  # transition: previous line -> this line
    verified_by: str
    kernel_checked: bool
    consistent_with_original: Literal["yes", "no", "unknown"]
    goal_reached: bool
    mathematical_feedback: str
    next_action: Literal["continue", "revise_step", "done", "retry_later"]
    help_available: bool = False


class CriterionOut(BaseModel):
    id: str
    description: str
    marks: int
    state: Literal["awarded", "not_awarded", "pending"]
    evidence_steps: list[int]
    basis: str


class ResultOut(BaseModel):
    rubric_id: str
    rubric_version: int
    marks_awarded: int
    marks_available: int
    criteria: list[CriterionOut]
    # Three separate questions: did they solve it, how much working did they show, what is unresolved.
    correctness: Literal["correct", "not_solved", "unresolved"]
    completeness: Literal["working_shown", "answer_only", "none"]
    unresolved_steps: list[int]
    ambiguous_steps: list[int]
    locally_valid_after_error: list[int]
    claimed_method_mismatches: list[int]
    strategy_notes: list[str]
    note: str


class ContrastOut(BaseModel):
    valid: str
    invalid: str
    why: str


class HelpOut(BaseModel):
    hint: str
    worked_example: list[str]
    contrast: ContrastOut
    transfer_family: str


class AttemptOut(BaseModel):
    id: int
    family_id: str
    family_version: int
    prompt: str
    start_equation: str  # for kind "expand" this is an expression
    kind: Literal["equation", "expand"]
    status: str
    steps: list[StepOut]
    result: ResultOut | None = None
    help_available: bool = False
