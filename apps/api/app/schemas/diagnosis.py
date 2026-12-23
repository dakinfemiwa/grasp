"""What a student may see about their evidence: coarse labels, never probabilities or answers."""

from typing import Literal

from pydantic import BaseModel


class NextQuestionOut(BaseModel):
    family_id: str
    seed: int
    title: str
    reason_label: str


class SkillOut(BaseModel):
    id: str
    title: str
    status: Literal["not_enough_evidence", "developing", "secure"]
    evidence_count: int


class WorthCheckingOut(BaseModel):
    id: str
    title: str


class KnowledgeOut(BaseModel):
    enabled: bool  # false: adaptive tracking is off and both lists are empty
    skills: list[SkillOut]
    worth_checking: list[WorthCheckingOut]
    note: str
