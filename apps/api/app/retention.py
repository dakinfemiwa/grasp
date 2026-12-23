"""Delete accounts that have not been used for 12 months.

    python -m app.retention            # dry run: says how many would go, changes nothing
    python -m app.retention --delete   # really deletes; also needs RETENTION_DELETE_ENABLED=true

With that setting on, the API also runs this itself once a day. Turning it on in production is the owner's call.
"""

import asyncio
import logging
import sys
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.identity import ClerkIdentityProvider, IdentityUnavailable, get_identity_provider
from app.db.base import utcnow
from app.models import DeletedIdentity, User
from app.services.accounts import delete_account

log = logging.getLogger("grasp.retention")
INACTIVE_AFTER = timedelta(days=365)
MARKER_LIFETIME = timedelta(days=1)
DAY_S = 24 * 60 * 60


def run(db: Session, identity: ClerkIdentityProvider, *, really: bool, now: datetime | None = None) -> dict[str, int]:
    now = now or utcnow()
    due = list(db.scalars(select(User).where(User.last_active_at < now - INACTIVE_AFTER)))
    result = {"due": len(due), "deleted": 0, "failed": 0}
    if not really:
        return result
    for user in due:
        user_id = user.id
        try:
            delete_account(db, user, identity)
            result["deleted"] += 1
        except IdentityUnavailable:
            db.rollback()
            result["failed"] += 1
            log.warning("retention: could not delete user id=%s; will retry", user_id)
    db.execute(delete(DeletedIdentity).where(DeletedIdentity.deleted_at < now - MARKER_LIFETIME))
    db.commit()
    return result


def run_once(really: bool) -> dict[str, int]:
    from app.db.session import SessionLocal

    with SessionLocal() as db:
        return run(db, get_identity_provider(get_settings()), really=really)


async def daily() -> None:
    while True:
        try:
            log.info("retention: %s", await asyncio.to_thread(run_once, True))
        except Exception:  # never stop the daily loop
            log.exception("retention run failed")
        await asyncio.sleep(DAY_S)


def main() -> None:
    really = "--delete" in sys.argv
    if really and not get_settings().retention_delete_enabled:
        raise SystemExit("Refusing to delete: set RETENTION_DELETE_ENABLED=true first.")
    print(f"{'deleted' if really else 'dry run'}: {run_once(really)}")


if __name__ == "__main__":
    main()
