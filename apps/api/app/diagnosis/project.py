"""Belief states are a pure function of the stored evidence and the current content.

Recomputed from scratch for one student each time, so incremental and rebuilt states cannot differ.
Assisted work is kept but does not move any estimate. Similar and repeated questions move it less (exposure.py). Evidence about an older revision of a skill or
misconception is not pooled with the current one.
"""

from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.diagnosis import bkt, misconceptions
from app.diagnosis.exposure import Exposure
from app.knowledge.schema import Knowledge
from app.models import (
    LearningEvent,
    MisconceptionEvidence,
    SkillEvidence,
    StudentMisconceptionState,
    StudentSkillState,
    WorkingsAttempt,
)

_PRIORITY = {"matches": 2, "other_wrong": 1, "correct": 0}


@dataclass(frozen=True)
class SkillBelief:
    mastery: float
    evidence_count: int
    effective_evidence: float  # evidence_count with similar and repeated work counted at its reduced weight


@dataclass(frozen=True)
class MisconceptionBelief:
    probability: float
    supporting_items: int
    contradicting_items: int


def skill_beliefs(
    rows: list[SkillEvidence], knowledge: Knowledge, weights: dict[int, float] | None = None
) -> dict[str, SkillBelief]:
    """`weights` is per event id; an event that is not listed counts in full."""
    state: dict[str, tuple[float, int, float]] = {}
    for r in sorted(rows, key=lambda r: r.id):
        skill = knowledge.skills.get(r.skill_id)
        if r.assisted or skill is None or skill.revision != r.skill_revision:
            continue
        w = (weights or {}).get(r.event_id, 1.0)
        p, n, total = state.get(skill.id, (skill.bkt.p0, 0, 0.0))
        p = bkt.update(p, r.correct, skill.bkt, strength=r.strength, learn=r.learning_opportunity, weight=w)
        state[skill.id] = (p, n + 1, total + w)
    return {k: SkillBelief(*v) for k, v in state.items()}


def misconception_beliefs(rows: list[MisconceptionEvidence], knowledge: Knowledge) -> dict[str, MisconceptionBelief]:
    # One question counts once per misconception: showing the pattern anywhere in it outweighs the rest.
    per_item: dict[tuple[str, str], MisconceptionEvidence] = {}
    for r in sorted(rows, key=lambda r: r.id):
        m = knowledge.misconceptions.get(r.misconception_id)
        if r.assisted or m is None or m.revision != r.misconception_revision:
            continue
        key = (r.misconception_id, r.item_key)
        if key not in per_item or _PRIORITY[r.response] > _PRIORITY[per_item[key].response]:
            per_item[key] = r
    state: dict[str, tuple[float, int, int]] = {}
    for (mid, _), r in per_item.items():
        p, up, down = state.get(mid, (knowledge.misconceptions[mid].prior, 0, 0))
        likelihoods: tuple = ()
        probe = knowledge.probes.get(r.probe_id) if r.probe_id else None
        if probe:
            likelihoods = next(
                ((h.given_held, h.given_not_held) for h in probe.hypotheses if h.misconception == mid), ()
            )
        p = misconceptions.update(p, r.response, *likelihoods)
        state[mid] = (p, up + (r.response == "matches"), down + (r.response == "correct"))
    return {k: MisconceptionBelief(*v) for k, v in state.items()}


def event_weights(db: Session, user_id: int) -> dict[int, float]:
    """Weight per learning event. Every line of one attempt shares the weight of that attempt."""
    rows = db.execute(
        select(LearningEvent.id, LearningEvent.attempt_id, WorkingsAttempt.family_id, WorkingsAttempt.start_equation)
        .join(WorkingsAttempt, WorkingsAttempt.id == LearningEvent.attempt_id)
        .where(LearningEvent.user_id == user_id, LearningEvent.event_type == "step", LearningEvent.assisted.is_(False))
        .order_by(LearningEvent.id)
    )
    exposure, per_attempt, weights = Exposure(), {}, {}
    for event, attempt, family, question in rows:
        if attempt not in per_attempt:
            per_attempt[attempt] = exposure.weigh(f"{family}:{question}", family)
        weights[event] = per_attempt[attempt]
    return weights


def project(db: Session, user_id: int, knowledge: Knowledge) -> None:
    """Replace this student's state rows. Does not commit."""
    rows = list(db.scalars(select(SkillEvidence).where(SkillEvidence.user_id == user_id)))
    skills = skill_beliefs(rows, knowledge, event_weights(db, user_id))
    beliefs = misconception_beliefs(
        list(db.scalars(select(MisconceptionEvidence).where(MisconceptionEvidence.user_id == user_id))), knowledge
    )
    db.execute(delete(StudentSkillState).where(StudentSkillState.user_id == user_id))
    db.execute(delete(StudentMisconceptionState).where(StudentMisconceptionState.user_id == user_id))
    db.add_all(
        StudentSkillState(
            user_id=user_id, skill_id=k, skill_revision=knowledge.skills[k].revision, model_version=bkt.MODEL_VERSION,
            mastery=b.mastery, evidence_count=b.evidence_count,
            effective_evidence=b.effective_evidence, content_hash=knowledge.content_hash,
        )
        for k, b in sorted(skills.items())
    )
    db.add_all(
        StudentMisconceptionState(
            user_id=user_id, misconception_id=k, misconception_revision=knowledge.misconceptions[k].revision,
            model_version=misconceptions.MODEL_VERSION, probability=b.probability,
            supporting_items=b.supporting_items, contradicting_items=b.contradicting_items,
            content_hash=knowledge.content_hash,
        )
        for k, b in sorted(beliefs.items())
    )
    db.flush()
