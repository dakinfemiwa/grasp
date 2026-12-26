"""The account holder's topics: what they have done and, only if they opted in, how it is going.

Activity (when, how many) is the student's own history and is always shown. Confidence is an inference, so it
exists only while adaptive practice is on and only from answers given while it was on. It is computed on read and
never stored. Similar, repeated and helped answers count for much less (app.diagnosis.exposure). The thresholds are provisional and have not been calibrated against real students.
"""

import json
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.diagnosis.exposure import Exposure
from app.models import Evidence, LearningEvent, QuestionInstance, Topic, User, WorkingsAttempt

MIN_QUESTIONS = 5  # total weight needed, so five only if each is a different kind of question
WINDOW = 10
SECURE_AT = 0.8


@dataclass
class TopicProgress:
    topic: Topic
    questions: int = 0
    last_at: datetime | None = None
    confidence: str | None = None  # None while adaptive practice is off


@dataclass(frozen=True)
class Result:
    when: datetime
    question: str  # identifies the exact question
    structure: str  # identifies the kind of question, whatever its numbers
    score: float | None  # None: not eligible for any estimate
    helped: bool = False


def confidence_label(results: list[tuple[float, float]]) -> str:
    """`results` are (score, weight), oldest first; a score is the share of one question the student got right."""
    if sum(weight for _, weight in results) < MIN_QUESTIONS - 1e-9:
        return "not_enough"
    recent = results[-WINDOW:]
    average = sum(s * w for s, w in recent) / sum(w for _, w in recent)
    return "secure" if average >= SECURE_AT else "developing"


def weighted(rows: list[Result]) -> list[tuple[float, float]]:
    """(score, weight) for the eligible results. `rows` are oldest first."""
    exposure = Exposure()
    return [(r.score, exposure.weigh(r.question, r.structure, helped=r.helped)) for r in rows if r.score is not None]


def topic_progress(db: Session, user: User) -> list[TopicProgress]:
    topics = list(db.scalars(select(Topic).order_by(Topic.position)))
    by_source: dict[str, list[str]] = {}  # a question that joins topics counts towards each of them
    for t in topics:
        for source in t.sources:
            by_source.setdefault(source, []).append(t.slug)
    done: dict[str, list[Result]] = {t.slug: [] for t in topics}

    answers = db.execute(
        select(Evidence, QuestionInstance.template_id, QuestionInstance.parameters, QuestionInstance.problem_metadata)
        .join(QuestionInstance, QuestionInstance.id == Evidence.instance_id)
        .where(Evidence.user_id == user.id)
        .order_by(Evidence.created_at, Evidence.id)
    )
    for evidence, template_id, parameters, metadata in answers:
        if template_id not in by_source or not evidence.marking:
            continue
        score = sum(s["outcome"] == "correct" for s in evidence.marking) / len(evidence.marking)
        result_row = Result(
            when=evidence.created_at,
            question=f"{template_id}:{json.dumps(parameters, sort_keys=True)}",
            # Older templates ask one kind of question each, so their id stands for the structure.
            structure=metadata["fingerprint"] if metadata else template_id,
            score=score if evidence.profiling_eligible else None,
            helped=bool(evidence.hints_used),
        )
        for slug in by_source[template_id]:
            done[slug].append(result_row)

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
        if attempt.family_id not in by_source or not attempt.steps:
            continue
        eligible = [s for s in attempt.steps if s.profiling_eligible]
        counts = bool(eligible) and (solved or attempt.status == "finished")
        score = float(any(s.goal_reached for s in eligible)) if counts else None
        result_row = Result(
            when=attempt.created_at,
            question=f"{attempt.family_id}:{attempt.start_equation}",
            structure=attempt.family_id,
            score=score,
            helped=attempt.id in helped,
        )
        for slug in by_source[attempt.family_id]:
            done[slug].append(result_row)

    result = []
    for t in topics:
        rows = sorted(done[t.slug], key=lambda r: r.when)
        progress = TopicProgress(topic=t, questions=len({r.question for r in rows}), last_at=rows[-1].when if rows else None)
        if user.adaptive_enabled:
            progress.confidence = confidence_label(weighted(rows))
        result.append(progress)
    return result
