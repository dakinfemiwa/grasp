"""Which question to ask next: deterministic, logged scoring over the authored probes.

score = (expected information gain about the probe's misconceptions, weighted up where earlier evidence has
         raised one above its prior, + a small bonus for uncertain skills) / cost
        - a penalty for having asked it recently.
Ties break on probe id. Each choice is stored with the beliefs it was made from.
"""

import hashlib
import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.diagnosis.consent import adaptive_on
from app.knowledge.schema import Knowledge, Probe
from app.models import DiagnosticDecision, StudentMisconceptionState, StudentSkillState, WorkingsAttempt
from app.workings.questions import MAX_SEED

POLICY_VERSION = "select-1"
FEASIBLE_PREREQUISITE = 0.25
SKILL_WEIGHT = 0.25
REPEAT_PENALTY = 0.15
RELEVANCE_WEIGHT = 3.0  # how much more a suspected misconception is worth resolving
RECENT = 5
RESPONSES = ("correct", "matches", "other_wrong")


def entropy(p: float) -> float:
    return 0.0 if p <= 0 or p >= 1 else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def information_gain(prior: float, held, not_held) -> float:
    expected = 0.0
    for response in RESPONSES:
        with_it = prior * getattr(held, response)
        total = with_it + (1 - prior) * getattr(not_held, response)
        if total > 0:
            expected += total * entropy(with_it / total)
    return entropy(prior) - expected


def beliefs_for(db: Session, user_id: int, knowledge: Knowledge) -> dict[str, dict[str, float]]:
    skills = {s.id: s.bkt.p0 for s in knowledge.skills.values()}
    for row in db.scalars(select(StudentSkillState).where(StudentSkillState.user_id == user_id)):
        if row.skill_id in skills:
            skills[row.skill_id] = row.mastery
    held = {m.id: m.prior for m in knowledge.misconceptions.values()}
    for row in db.scalars(select(StudentMisconceptionState).where(StudentMisconceptionState.user_id == user_id)):
        if row.misconception_id in held:
            held[row.misconception_id] = row.probability
    return {
        "skills": {k: round(v, 6) for k, v in sorted(skills.items())},
        "misconceptions": {k: round(v, 6) for k, v in sorted(held.items())},
    }


def score_probes(beliefs: dict, knowledge: Knowledge, recent: list[str]) -> list[dict]:
    """Every probe with its score, best first. Pure."""
    out = []
    for probe in knowledge.probes.values():
        feasible = all(
            beliefs["skills"][pre] >= FEASIBLE_PREREQUISITE
            for skill in probe.skills
            for pre in knowledge.skills[skill].prerequisites
        )
        gain = 0.0
        for h in probe.hypotheses:
            p = beliefs["misconceptions"][h.misconception]
            relevance = 1 + RELEVANCE_WEIGHT * max(0.0, p - knowledge.misconceptions[h.misconception].prior)
            gain += relevance * information_gain(p, h.given_held, h.given_not_held)
        uncertainty = sum(entropy(beliefs["skills"][s]) for s in probe.skills) / len(probe.skills)
        score = (gain + SKILL_WEIGHT * uncertainty) / probe.cost - REPEAT_PENALTY * recent.count(probe.id)
        out.append({"probe": probe.id, "feasible": feasible, "gain": round(gain, 6), "score": round(score, 6)})
    return sorted(out, key=lambda c: (not c["feasible"], -c["score"], c["probe"]))


def _seed(user_id: int, probe_id: str, n: int) -> int:
    return int(hashlib.sha256(f"{user_id}:{probe_id}:{n}".encode()).hexdigest(), 16) % MAX_SEED


def _answered(db: Session, user_id: int, decision: DiagnosticDecision) -> bool:
    return db.scalar(
        select(WorkingsAttempt.id)
        .where(
            WorkingsAttempt.user_id == user_id,
            WorkingsAttempt.family_id == decision.family_id,
            WorkingsAttempt.seed == decision.seed,
        )
        .limit(1)
    ) is not None


def open_decision(db: Session, user_id: int, family_id: str, seed: int) -> DiagnosticDecision | None:
    """A recommendation for exactly this question that has not been attempted yet."""
    decision = db.scalar(
        select(DiagnosticDecision)
        .where(DiagnosticDecision.user_id == user_id, DiagnosticDecision.family_id == family_id,
               DiagnosticDecision.seed == seed)
        .limit(1)
    )
    if decision is None or not adaptive_on(db, user_id):
        return None
    return decision if not _answered(db, user_id, decision) else None


def next_probe(db: Session, user_id: int, knowledge: Knowledge) -> tuple[DiagnosticDecision, Probe]:
    """Choose and log the next probe (commits). Asking again before answering returns the same one."""
    history = list(
        db.scalars(select(DiagnosticDecision).where(DiagnosticDecision.user_id == user_id).order_by(DiagnosticDecision.id))
    )
    beliefs = beliefs_for(db, user_id, knowledge)
    if history:
        last = history[-1]
        if last.beliefs == beliefs and last.probe_id in knowledge.probes and not _answered(db, user_id, last):
            return last, knowledge.probes[last.probe_id]
    candidates = score_probes(beliefs, knowledge, [d.probe_id for d in history[-RECENT:]])
    best = candidates[0]
    probe = knowledge.probes[best["probe"]]
    decision = DiagnosticDecision(
        user_id=user_id,
        policy_version=POLICY_VERSION,
        content_hash=knowledge.content_hash,
        probe_id=probe.id,
        family_id=probe.family_id,
        seed=_seed(user_id, probe.id, sum(1 for d in history if d.probe_id == probe.id)),
        rationale=f"highest score {best['score']} (information gain {best['gain']}) among {len(candidates)} probes",
        beliefs=beliefs,
        candidates=candidates,
    )
    db.add(decision)
    db.commit()
    return decision, probe
