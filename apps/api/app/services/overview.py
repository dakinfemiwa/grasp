"""The account holder's topics: what they have done and, only if they opted in, how it is going.

Activity (when, how many) is the student's own history and is always shown. Confidence is an inference, so it
exists only while adaptive practice is on and only from answers given while it was on. It is computed on read and
never stored. The thresholds are provisional and have not been calibrated against real students.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Evidence, QuestionInstance, Topic, User, WorkingsAttempt

MIN_QUESTIONS = 5
WINDOW = 10
SECURE_AT = 0.8


@dataclass
class TopicProgress:
    topic: Topic
    questions: int = 0
    last_at: datetime | None = None
    confidence: str | None = None  # None while adaptive practice is off


def confidence_label(scores: list[float]) -> str:
    """`scores` are oldest first, each the share of one question the student got right."""
    if len(scores) < MIN_QUESTIONS:
        return "not_enough"
    recent = scores[-WINDOW:]
    return "secure" if sum(recent) / len(recent) >= SECURE_AT else "developing"


def topic_progress(db: Session, user: User) -> list[TopicProgress]:
    topics = list(db.scalars(select(Topic).order_by(Topic.position)))
    by_source = {source: t.slug for t in topics for source in t.sources}
    # (when, eligible score or None) per topic
    done: dict[str, list[tuple[datetime, float | None]]] = {t.slug: [] for t in topics}

    answers = db.execute(
        select(Evidence, QuestionInstance.template_id)
        .join(QuestionInstance, QuestionInstance.id == Evidence.instance_id)
        .where(Evidence.user_id == user.id)
        .order_by(Evidence.created_at, Evidence.id)
    )
    for evidence, template_id in answers:
        if (slug := by_source.get(template_id)) is None or not evidence.marking:
            continue
        score = sum(s["outcome"] == "correct" for s in evidence.marking) / len(evidence.marking)
        done[slug].append((evidence.created_at, score if evidence.profiling_eligible else None))

    attempts = db.scalars(
        select(WorkingsAttempt)
        .options(selectinload(WorkingsAttempt.steps))
        .where(WorkingsAttempt.user_id == user.id)
        .order_by(WorkingsAttempt.created_at, WorkingsAttempt.id)
    )
    for attempt in attempts:
        solved = any(s.goal_reached for s in attempt.steps)
        # A question opened and left, or still being worked on, is not a result.
        if (slug := by_source.get(attempt.family_id)) is None or not attempt.steps:
            continue
        eligible = [s for s in attempt.steps if s.profiling_eligible]
        counts = bool(eligible) and (solved or attempt.status == "finished")
        score = float(any(s.goal_reached for s in eligible)) if counts else None
        done[slug].append((attempt.created_at, score))

    result = []
    for t in topics:
        rows = sorted(done[t.slug], key=lambda r: r[0])
        progress = TopicProgress(topic=t, questions=len(rows), last_at=rows[-1][0] if rows else None)
        if user.adaptive_enabled:
            progress.confidence = confidence_label([score for _, score in rows if score is not None])
        result.append(progress)
    return result
