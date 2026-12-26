"""Which practice question to give next within a topic, for students who turned adaptive practice on.

A rule, not a model, so it can be read and argued with:
- start at the easiest level the topic has;
- go up one level after two good answers in a row at that level or above, unaided and on questions not seen before;
- go down one level after a poor answer at that level or below;
- at that level, prefer the kind of question answered least often, and not the kind just given.

"Level" is the author's difficulty rating (docs/M6_DIFFICULTY_REVIEW.md), which has not been calibrated on students.
Only answers marked `profiling_eligible` are read. Nothing is stored: the level is worked out again each time.
"""

import json
import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine import generate, get_template
from app.engine.base import AnyTemplate, GeneratedQuestion
from app.models import Evidence, QuestionInstance

CHOICE_VERSION = "choose-1"
GOOD, POOR = 0.8, 0.5  # share of the marks
IN_A_ROW = 2
CANDIDATES = 24
LEVEL_SAMPLE = 60  # seeds used to find which levels a template can produce


@dataclass(frozen=True)
class Answered:
    question: str
    structure: str
    difficulty: int
    score: float
    helped: bool = False


def key_of(template_id: str, parameters: dict[str, Any]) -> str:
    return f"{template_id}:{json.dumps(parameters, sort_keys=True)}"


def structure_of(template_id: str, metadata: dict[str, Any] | None) -> str:
    """Older templates ask one kind of question each, so their id stands for the structure."""
    return metadata["fingerprint"] if metadata else template_id


@lru_cache(maxsize=256)
def _levels(template_id: str, version: int) -> frozenset[int]:
    template = get_template(template_id, version)
    return frozenset(generate(template, seed).difficulty for seed in range(LEVEL_SAMPLE))


def levels_of(templates: Sequence[AnyTemplate]) -> list[int]:
    return sorted(frozenset().union(*(_levels(t.id, t.version) for t in templates)))


def target_level(history: Sequence[Answered], levels: Sequence[int]) -> int:
    """The level to aim for. `history` is oldest first; `levels` are those the topic has, easiest first."""
    at, good, seen = 0, 0, set()
    for r in history:
        fresh = r.question not in seen
        seen.add(r.question)
        if not fresh:  # its solution has been shown, so it says little either way
            continue
        if r.score < POOR and r.difficulty <= levels[at]:
            at, good = max(0, at - 1), 0
        elif r.score >= GOOD and not r.helped and r.difficulty >= levels[at]:
            good += 1
            if good == IN_A_ROW:
                at, good = min(len(levels) - 1, at + 1), 0
        elif r.score < GOOD:
            good = 0
    return levels[at]


def pick(candidates: Sequence[GeneratedQuestion], history: Sequence[Answered], level: int) -> GeneratedQuestion:
    """The best candidate; the first of equals, so the caller's random order decides ties."""
    answered = {r.question for r in history}
    kinds = Counter(r.structure for r in history)
    last = history[-1].structure if history else None

    def rank(q: GeneratedQuestion) -> tuple:
        structure = structure_of(q.template_id, q.metadata)
        return (
            key_of(q.template_id, q.parameters) in answered, abs(q.difficulty - level), structure == last, kinds[structure],
        )

    return min(candidates, key=rank)


def history_of(db: Session, user_id: int, template_ids: Sequence[str]) -> list[Answered]:
    rows = db.execute(
        select(Evidence, QuestionInstance)
        .join(QuestionInstance, QuestionInstance.id == Evidence.instance_id)
        .where(Evidence.user_id == user_id, Evidence.profiling_eligible, QuestionInstance.template_id.in_(template_ids))
        .order_by(Evidence.created_at, Evidence.id)
    )
    return [
        Answered(
            question=key_of(i.template_id, i.parameters),
            structure=structure_of(i.template_id, i.problem_metadata),
            difficulty=i.difficulty,
            score=sum(s["outcome"] == "correct" for s in e.marking) / len(e.marking),
            helped=bool(e.hints_used),
        )
        for e, i in rows
        if e.marking
    ]


def choose(db: Session, user_id: int, templates: Sequence[AnyTemplate], make, rng: random.Random) -> GeneratedQuestion:
    """`make(template)` generates one random question. The caller must have checked consent."""
    history = history_of(db, user_id, [t.id for t in templates])
    order = [templates[i % len(templates)] for i in range(max(CANDIDATES, 3 * len(templates)))]
    rng.shuffle(order)
    return pick([make(t) for t in order], history, target_level(history, levels_of(templates)))
