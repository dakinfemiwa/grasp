from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TZDateTime, utcnow


class DeletedIdentity(Base):
    """A hash of a just-deleted sign-in id, so a session token still in flight cannot recreate the account.
    Removed after a day (app.retention)."""

    __tablename__ = "deleted_identities"

    identity_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    deleted_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
