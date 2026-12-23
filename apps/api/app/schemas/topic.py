from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class TopicOut(BaseModel):
    slug: str
    title: str
    description: str
    kind: Literal["workings", "model"]
    sources: list[str]
    levels: list[Literal["gcse", "gcse_higher", "a_level"]]


class TopicProgressOut(TopicOut):
    questions: int
    last_at: datetime | None
    confidence: Literal["not_enough", "developing", "secure"] | None


class OverviewOut(BaseModel):
    adaptive_enabled: bool
    level_focus: Literal["all", "gcse", "a_level"]
    topics: list[TopicProgressOut]  # menu order
    recent: list[str]  # slugs, most recent first
