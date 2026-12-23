from datetime import datetime

from sqlalchemy import Boolean, String, false
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TZDateTime, str_enum, utcnow
from app.models.enums import UserRole


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Clerk user id (JWT `sub`). The only link between identity provider and our data.
    external_auth_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    role: Mapped[UserRole] = mapped_column(
        str_enum(UserRole, "user_role"), default=UserRole.STUDENT, server_default=UserRole.STUDENT.value
    )
    display_name: Mapped[str | None] = mapped_column(String(255))
    # Adaptive tracking is opt-in (app.diagnosis.consent). The time and wording version record the last choice.
    adaptive_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    adaptive_changed_at: Mapped[datetime | None] = mapped_column(TZDateTime())
    adaptive_notice_version: Mapped[str | None] = mapped_column(String(20))
    # Which topics the practice menu shows: "all", "gcse" or "a_level".
    level_focus: Mapped[str] = mapped_column(String(10), default="all", server_default="all")
    # Terms, privacy notice and age check (app.core.agreement). No date of birth is stored.
    agreement_version: Mapped[str | None] = mapped_column(String(20))
    agreed_at: Mapped[datetime | None] = mapped_column(TZDateTime())
    age_confirmed_at: Mapped[datetime | None] = mapped_column(TZDateTime())
    # Updated at most daily; drives deletion after 12 months unused (app.retention).
    last_active_at: Mapped[datetime | None] = mapped_column(TZDateTime(), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
