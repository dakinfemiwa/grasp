"""Re-mark finished attempts with the CURRENT rubric, appending new runs (old runs are never edited).

    python -m app.workings.remark              # all finished attempts
    python -m app.workings.remark --attempt 12

A run is only added when the rubric version or the stored evidence differs from every earlier run,
so running this twice is a no-op. Students then see the latest run.
"""

import argparse

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import WorkingsAttempt, WorkingsMarkRun
from app.workings.rubric import RUBRIC_ID, RUBRIC_VERSION
from app.workings.service import record_mark_run


def remark(db, attempt_id: int | None = None) -> tuple[int, int]:
    """Returns (attempts examined, new runs added)."""
    query = select(WorkingsAttempt).where(WorkingsAttempt.status == "finished")
    if attempt_id is not None:
        query = query.where(WorkingsAttempt.id == attempt_id)
    examined = added = 0
    for attempt in db.scalars(query).all():
        examined += 1
        before = len(attempt.mark_runs)
        record_mark_run(db, attempt)
        db.refresh(attempt)
        added += len(attempt.mark_runs) - before
    return examined, added


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--attempt", type=int, default=None)
    args = parser.parse_args()
    with SessionLocal() as db:
        examined, added = remark(db, args.attempt)
    print(f"rubric {RUBRIC_ID} v{RUBRIC_VERSION}: examined {examined} finished attempt(s), added {added} run(s)")


if __name__ == "__main__":
    main()
