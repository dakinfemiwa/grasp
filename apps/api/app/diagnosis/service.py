"""The one entry point the API uses after a line is stored."""

import logging

from sqlalchemy.orm import Session

from app.diagnosis.evidence import record_step
from app.diagnosis.project import project
from app.knowledge import get_knowledge
from app.models import WorkingsAttempt, WorkingsStep

log = logging.getLogger("grasp.diagnosis")


def observe_step(db: Session, attempt: WorkingsAttempt, step: WorkingsStep) -> None:
    """Record evidence and refresh beliefs in its own transaction. A failure here never fails the line:
    the step is already committed and `python -m app.diagnosis.rebuild` can replay it."""
    step_id = step.id
    try:
        knowledge = get_knowledge()
        if record_step(db, attempt, step, knowledge) is not None:
            project(db, attempt.user_id, knowledge)
        db.commit()
    except Exception:
        db.rollback()
        log.exception("diagnosis failed for step id=%s; replay with app.diagnosis.rebuild", step_id)
