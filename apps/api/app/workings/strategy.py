"""Qualitative remarks about the route taken. No score, no effect on marks, only checked lines count.

Stored append-only per (attempt, methodology version, evidence), separately from mark runs.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.mathematics.parse import parse_equation
from app.mathematics.poly import Unsupported, const, to_poly
from app.mathematics.rules import DIVIDE_BOTH, EXPAND
from app.mathematics.search import shortest_route
from app.mathematics.syntax import Equation, Mul
from app.models import StrategyEvaluation, WorkingsAttempt
from app.workings.families import KIND_EQUATION, kind_of
from app.workings.rubric import evidence_hash
from app.workings.service import evidence_for

METHODOLOGY_VERSION = "strategy-1"


def _divisible_bracket(start: Equation) -> tuple[int, int] | None:
    """(k, c) for k(...) = c where k divides c, so dividing first is clean."""
    lhs = start.lhs
    if not isinstance(lhs, Mul):
        return None
    try:
        k, c = const(to_poly(lhs.left, "x")), const(to_poly(start.rhs, "x"))
    except Unsupported:
        return None
    if k is None or c is None or k in (0, 1) or k.denominator != 1 or (c / k).denominator != 1:
        return None
    return int(k), int(c)


def observe(attempt: WorkingsAttempt) -> list[str]:
    """Remarks for a solved equation; nothing for unfinished or unchecked work."""
    if kind_of(attempt.family_id) != KIND_EQUATION or not any(s.goal_reached for s in attempt.steps):
        return []
    checked = []
    for step in attempt.steps:
        if step.consistent_with_original == "yes":
            checked.append(step)
        if step.goal_reached:
            break
    notes: list[str] = []
    rules = [{i.rule_id for i in s.demonstrated} for s in checked]
    if rules and DIVIDE_BOTH in rules[0]:
        notes.append("You divided before expanding, keeping the bracket together.")
    elif rules and EXPAND in rules[0]:
        notes.append("You expanded the bracket first.")
        if found := _divisible_bracket(parse_equation(attempt.start_equation)):
            k, c = found
            notes.append(f"{k} divides {c}, so dividing both sides by {k} first is a shorter option. Both routes are correct.")

    states = [parse_equation(attempt.start_equation), *(parse_equation(s.surface_text) for s in checked)]
    repeated = [s.sequence for i, s in enumerate(checked, start=1) if states[i] in states[:i]]
    if repeated:
        lines = ", ".join(map(str, repeated))
        notes.append(f"Line {lines} goes back to an equation you already had.")

    route = shortest_route(attempt.start_equation)
    if route and len(checked) > len(route.rules):
        notes.append(
            f"You used {len(checked)} lines; a checked route with {len(route.rules)} exists. "
            "Writing more steps is not a mistake."
        )
    return notes


def record(db: Session, attempt: WorkingsAttempt) -> list[str]:
    """Store (once per evidence) and return the remarks. Commits."""
    digest = evidence_hash(evidence_for(attempt))
    existing = db.scalar(
        select(StrategyEvaluation).where(
            StrategyEvaluation.attempt_id == attempt.id,
            StrategyEvaluation.methodology_version == METHODOLOGY_VERSION,
            StrategyEvaluation.evidence_hash == digest,
        )
    )
    if existing:
        return list(existing.observations)
    notes = observe(attempt)
    db.add(StrategyEvaluation(attempt_id=attempt.id, methodology_version=METHODOLOGY_VERSION,
                              evidence_hash=digest, observations=notes))
    db.commit()
    return notes


def stored(db: Session, attempt: WorkingsAttempt) -> list[str]:
    row = db.scalar(
        select(StrategyEvaluation)
        .where(StrategyEvaluation.attempt_id == attempt.id)
        .order_by(StrategyEvaluation.id.desc())
        .limit(1)
    )
    return list(row.observations) if row else []
