"""A user's data rights: a copy of what is held, and deletion of all of it."""

from datetime import datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.identity import ClerkIdentityProvider, identity_hash
from app.db.base import utcnow
from app.models import (
    DeletedIdentity,
    DiagnosticDecision,
    Evidence,
    LearningEvent,
    MisconceptionEvidence,
    SkillEvidence,
    StrategyEvaluation,
    StudentMisconceptionState,
    StudentSkillState,
    User,
    WorkingsAttempt,
)

# Internal bookkeeping, or things students are never shown (model probabilities).
HIDDEN = {"id", "user_id", "content_hash", "state_hash", "evidence_hash", "idempotency_key", "mastery", "probability", "beliefs"}


def _row(obj: Any) -> dict[str, Any]:
    result = {}
    for column in obj.__table__.columns:
        if column.name not in HIDDEN:
            value = getattr(obj, column.name)
            result[column.name] = value.isoformat() if isinstance(value, datetime) else value
    return result


def export_account(db: Session, user: User) -> dict[str, Any]:
    """Everything held about one user. Verification records are left out: they hold counterexamples,
    which students are never shown; what each line was judged to be is in the mark results."""

    def mine(model: Any) -> list[Any]:
        return list(db.scalars(select(model).where(model.user_id == user.id)))

    account = _row(user)
    account.pop("external_auth_id", None)
    working = []
    for attempt in mine(WorkingsAttempt):
        strategy = db.scalars(select(StrategyEvaluation).where(StrategyEvaluation.attempt_id == attempt.id))
        working.append(
            {
                **_row(attempt),
                "question_id": attempt.id,
                "lines": [_row(step) for step in attempt.steps],
                "marks": [_row(run) for run in attempt.mark_runs],
                "remarks": [_row(s) for s in strategy],
            }
        )
    return {
        "exported_at": utcnow().isoformat(),
        "account": account,
        "answers": [{"question": e.instance.prompt, **_row(e)} for e in mine(Evidence)],
        "working": working,
        "adaptive_estimates": {
            "events": [_row(x) for x in mine(LearningEvent)],
            "skill_evidence": [_row(x) for x in mine(SkillEvidence)],
            "misconception_evidence": [_row(x) for x in mine(MisconceptionEvidence)],
            "skills": [_row(x) for x in mine(StudentSkillState)],
            "possible_misconceptions": [_row(x) for x in mine(StudentMisconceptionState)],
            "recommendations": [_row(x) for x in mine(DiagnosticDecision)],
        },
    }


def delete_account(db: Session, user: User, identity: ClerkIdentityProvider) -> None:
    """The sign-in account first: if that fails nothing here is touched and the whole thing can be retried.
    Every table that refers to a user cascades from the user row."""
    identity.delete_user(user.external_auth_id)
    db.add(DeletedIdentity(identity_hash=identity_hash(user.external_auth_id)))
    db.execute(delete(User).where(User.id == user.id))
    db.commit()
