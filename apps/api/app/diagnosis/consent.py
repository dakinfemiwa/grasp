"""The one place that knows whether a student may be profiled.

Off by default. Only lines written while it is on are ever eligible, so switching it on never reaches back into
earlier work. Switching it off deletes everything that was inferred. The user row is locked while either
happens (on PostgreSQL), so a line being processed cannot put beliefs back after they were removed.
"""

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.models import (
    DiagnosticDecision,
    Evidence,
    LearningEvent,
    MisconceptionEvidence,
    SkillEvidence,
    StudentMisconceptionState,
    StudentSkillState,
    User,
    WorkingsAttempt,
    WorkingsStep,
)

# Bump when the wording a student agrees to changes (apps/web/app/settings).
NOTICE_VERSION = "adaptive-1"
# Children first: evidence rows reference events.
INFERRED = (
    SkillEvidence, MisconceptionEvidence, LearningEvent,
    StudentSkillState, StudentMisconceptionState, DiagnosticDecision,
)


def locked_user(db: Session, user_id: int) -> User:
    return db.scalars(
        select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True)
    ).one()


def adaptive_on(db: Session, user_id: int) -> bool:
    return locked_user(db, user_id).adaptive_enabled


def forget_inferences(db: Session, user_id: int) -> None:
    """Delete everything inferred about this student and make their past lines ineligible. Does not commit."""
    for model in INFERRED:
        db.execute(delete(model).where(model.user_id == user_id))
    attempts = select(WorkingsAttempt.id).where(WorkingsAttempt.user_id == user_id)
    db.execute(update(WorkingsStep).where(WorkingsStep.attempt_id.in_(attempts)).values(profiling_eligible=False))
    db.execute(update(Evidence).where(Evidence.user_id == user_id).values(profiling_eligible=False))
    db.execute(update(WorkingsAttempt).where(WorkingsAttempt.user_id == user_id).values(purpose="practice"))


def set_adaptive(db: Session, user_id: int, enabled: bool) -> User:
    user = locked_user(db, user_id)
    if user.adaptive_enabled != enabled:
        user.adaptive_enabled = enabled
        user.adaptive_changed_at = utcnow()
        user.adaptive_notice_version = NOTICE_VERSION
        if not enabled:
            forget_inferences(db, user_id)
    db.commit()
    return user
