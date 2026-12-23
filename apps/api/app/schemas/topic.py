from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class TopicOut(BaseModel):
    slug: str
    title: str
    description: str
    kind: Literal["workings", "model"]
    sources: list[str]


class TopicProgressOut(TopicOut):
    questions: int
    last_at: datetime | None
    confidence: Literal["not_enough", "developing", "secure"] | None


class OverviewOut(BaseModel):
    adaptive_enabled: bool
    topics: list[TopicProgressOut]  # menu order
    recent: list[str]  # slugs, most recent first
