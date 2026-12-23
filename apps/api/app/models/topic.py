from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, JSONType


class Topic(Base):
    """Database mirror of content/topics/topics.yaml."""

    __tablename__ = "topics"
    __table_args__ = (CheckConstraint("kind IN ('workings', 'model')", name="kind_valid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(300))
    kind: Mapped[str] = mapped_column(String(20))
    sources: Mapped[list[str]] = mapped_column(JSONType)
    position: Mapped[int] = mapped_column(Integer)
    levels: Mapped[list[str]] = mapped_column(JSONType, default=list, server_default="[]")
