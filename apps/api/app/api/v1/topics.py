from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.db.session import get_db
from app.models import Topic, User
from app.schemas.topic import OverviewOut, TopicOut, TopicProgressOut
from app.services.overview import topic_progress

router = APIRouter(tags=["topics"])

RECENT = 3


def _fields(t: Topic) -> dict:
    return {"slug": t.slug, "title": t.title, "description": t.description, "kind": t.kind, "sources": t.sources, "levels": t.levels}


@router.get("/topics", response_model=list[TopicOut])
def list_topics(db: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> list[TopicOut]:
    return [TopicOut(**_fields(t)) for t in db.scalars(select(Topic).order_by(Topic.position))]


@router.get("/students/me/overview", response_model=OverviewOut)
def read_overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> OverviewOut:
    progress = topic_progress(db, user)
    recent = sorted((p for p in progress if p.last_at), key=lambda p: p.last_at, reverse=True)[:RECENT]
    return OverviewOut(
        adaptive_enabled=user.adaptive_enabled,
        level_focus=user.level_focus,
        topics=[
            TopicProgressOut(**_fields(p.topic), questions=p.questions, last_at=p.last_at, confidence=p.confidence)
            for p in progress
        ],
        recent=[p.topic.slug for p in recent],
    )
