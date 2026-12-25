"""Belief states turned into cautious labels. The thresholds are heuristics."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.knowledge.schema import Knowledge
from app.models import StudentMisconceptionState, StudentSkillState

MIN_EVIDENCE = 3
SECURE = 0.85
WORTH_CHECKING_ITEMS = 2  # one isolated slip is never reported
WORTH_CHECKING_PROBABILITY = 0.5


def skill_status(mastery: float, effective_evidence: float) -> str:
    if effective_evidence < MIN_EVIDENCE - 1e-9:
        return "not_enough_evidence"
    return "secure" if mastery >= SECURE else "developing"


def is_worth_checking(probability: float, supporting_items: int) -> bool:
    return supporting_items >= WORTH_CHECKING_ITEMS and probability >= WORTH_CHECKING_PROBABILITY


def worth_checking(db: Session, user_id: int, knowledge: Knowledge) -> list[str]:
    return [
        row.misconception_id
        for row in db.scalars(
            select(StudentMisconceptionState)
            .where(StudentMisconceptionState.user_id == user_id)
            .order_by(StudentMisconceptionState.misconception_id)
        )
        if row.misconception_id in knowledge.misconceptions and is_worth_checking(row.probability, row.supporting_items)
    ]


def skill_summary(db: Session, user_id: int, knowledge: Knowledge) -> list[tuple[str, str, str, int]]:
    states = {r.skill_id: r for r in db.scalars(select(StudentSkillState).where(StudentSkillState.user_id == user_id))}
    out = []
    for skill in knowledge.skills.values():
        row = states.get(skill.id)
        count = row.evidence_count if row else 0
        out.append((skill.id, skill.title, skill_status(row.mastery if row else skill.bkt.p0, row.effective_evidence if row else 0), count))
    return out
