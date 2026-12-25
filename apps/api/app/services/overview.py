"""The account holder's topics: what they have done and, only if they opted in, how it is going.

Activity (when, how many) is the student's own history and is always shown. Confidence is an inference, so it
exists only while adaptive practice is on and only from answers given while it was on. It is computed on read and
never stored. It uses independent work only: one result per distinct question, given without a hint and before the
solution was shown. The thresholds are provisional and have not been calibrated against real students.
"""

import json
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Evidence, LearningEvent, QuestionInstance, Topic, User, WorkingsAttempt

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


def first_results(rows: list[tuple[datetime, str, float | None]]) -> list[float]:
    """The first eligible score for each distinct question. `rows` are oldest first."""
    first: dict[str, float] = {}
    for _, question, score in rows:
        if score is not None:
            first.setdefault(question, score)
    return list(first.values())


def topic_progress(db: Session, user: User) -> list[TopicProgress]:
    topics = list(db.scalars(select(Topic).order_by(Topic.position)))
    by_source = {source: t.slug for t in topics for source in t.sources}
    # (when, which question, eligible score or None) per topic
    done: dict[str, list[tuple[datetime, str, float | None]]] = {t.slug: [] for t in topics}

    answers = db.execute(
        select(Evidence, QuestionInstance.template_id, QuestionInstance.parameters)
        .join(QuestionInstance, QuestionInstance.id == Evidence.instance_id)
        .where(Evidence.user_id == user.id)
        .order_by(Evidence.created_at, Evidence.id)
    )
    for evidence, template_id, parameters in answers:
        if (slug := by_source.get(template_id)) is None or not evidence.marking:
            continue
        score = sum(s["outcome"] == "correct" for s in evidence.marking) / len(evidence.marking)
        # The solution is returned with the first marking, so later attempts are practice, not evidence.
        independent = evidence.profiling_eligible and evidence.attempt_number == 1 and not evidence.hints_used
        question = f"{template_id}:{json.dumps(parameters, sort_keys=True)}"
        done[slug].append((evidence.created_at, question, score if independent else None))

    attempts = db.scalars(
        select(WorkingsAttempt)
        .options(selectinload(WorkingsAttempt.steps))
        .where(WorkingsAttempt.user_id == user.id)
        .order_by(WorkingsAttempt.created_at, WorkingsAttempt.id)
    )
    helped = set(
        db.scalars(
            select(LearningEvent.attempt_id).where(
                LearningEvent.user_id == user.id, LearningEvent.event_type == "intervention_shown"
            )
        )
    )
    for attempt in attempts:
        solved = any(s.goal_reached for s in attempt.steps)
        # A question opened and left, or still being worked on, is not a result.
        if (slug := by_source.get(attempt.family_id)) is None or not attempt.steps:
            continue
        eligible = [s for s in attempt.steps if s.profiling_eligible]
        counts = bool(eligible) and attempt.id not in helped and (solved or attempt.status == "finished")
        score = float(any(s.goal_reached for s in eligible)) if counts else None
        done[slug].append((attempt.created_at, f"{attempt.family_id}:{attempt.start_equation}", score))

    result = []
    for t in topics:
        rows = sorted(done[t.slug], key=lambda r: r[0])
        progress = TopicProgress(topic=t, questions=len({q for _, q, _ in rows}), last_at=rows[-1][0] if rows else None)
        if user.adaptive_enabled:
            progress.confidence = confidence_label(first_results(rows))
        result.append(progress)
    return result
