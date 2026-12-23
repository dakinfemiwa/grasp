"""`python -m app.diagnosis.rebuild`: replay any missing events, then recompute every belief state."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.diagnosis.evidence import record_step
from app.diagnosis.project import project
from app.knowledge import get_knowledge
from app.models import WorkingsAttempt


def rebuild(db: Session) -> tuple[int, int]:
    """(events added, students projected). Deterministic: attempts and steps are replayed in order."""
    knowledge = get_knowledge()
    added, users = 0, set()
    for attempt in db.scalars(select(WorkingsAttempt).order_by(WorkingsAttempt.id)).all():
        users.add(attempt.user_id)
        for step in attempt.steps:
            added += record_step(db, attempt, step, knowledge) is not None
    for user_id in sorted(users):
        project(db, user_id, knowledge)
    db.commit()
    return added, len(users)


if __name__ == "__main__":
    with SessionLocal() as session:
        added, users = rebuild(session)
    print(f"added {added} missing events; rebuilt beliefs for {users} students")
