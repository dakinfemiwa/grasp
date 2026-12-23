"""When help is offered, and the record that it was given.

Offered only for practice (never during a diagnostic question), only for a misconception supported by
two or more separate questions, and recorded so that later lines in the attempt count as assisted.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.diagnosis.consent import adaptive_on
from app.diagnosis.summary import worth_checking
from app.knowledge import get_knowledge
from app.models import LearningEvent, WorkingsAttempt
from app.teaching import Intervention, get_teaching
from app.workings.families import KIND_EXPAND, kind_of

EVENT_TYPE = "intervention_shown"
# An expression question has no equation to balance.
_EXPAND_RELEVANT = {"algebra.expand.first_term_only"}


def available(db: Session, attempt: WorkingsAttempt) -> Intervention | None:
    if attempt.purpose != "practice" or attempt.status != "in_progress":
        return None
    if not adaptive_on(db, attempt.user_id):  # hints are chosen from what was inferred
        return None
    content = get_teaching()
    if content.review == "draft" and get_settings().environment != "development":
        return None  # same rule as question content: drafts stay in development
    flagged = set(worth_checking(db, attempt.user_id, get_knowledge()))
    if kind_of(attempt.family_id) == KIND_EXPAND:
        flagged &= _EXPAND_RELEVANT
    return next((i for i in content.interventions if i.misconception in flagged), None)


def give(db: Session, attempt: WorkingsAttempt) -> Intervention | None:
    """The help itself, recorded once per attempt and misconception (commits)."""
    intervention = available(db, attempt)
    if intervention is None:
        return None
    key = f"help:{attempt.id}:{intervention.misconception}"
    if not db.scalar(select(LearningEvent.id).where(LearningEvent.user_id == attempt.user_id, LearningEvent.idempotency_key == key)):
        knowledge = get_knowledge()
        db.add(LearningEvent(
            user_id=attempt.user_id, attempt_id=attempt.id, idempotency_key=key, event_type=EVENT_TYPE,
            schema_version=1, assisted=True,
            payload={"misconception": intervention.misconception, "teaching_version": get_teaching().version,
                     "after_step": len(attempt.steps)},
            content_release=knowledge.release, content_hash=knowledge.content_hash,
        ))
        db.commit()
    return intervention
