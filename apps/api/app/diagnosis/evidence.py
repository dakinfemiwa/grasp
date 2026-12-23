"""From a stored step to evidence rows. Append-only and idempotent.

Lines the checker could not decide produce nothing: a technical limit is never a student's mistake.
Attribution only covers what the line shows; hidden intermediate steps are never credited.
"""

import hashlib

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.diagnosis import detectors
from app.diagnosis.consent import adaptive_on
from app.knowledge.schema import Knowledge, Probe
from app.models import (
    DiagnosticDecision,
    LearningEvent,
    MisconceptionEvidence,
    SkillEvidence,
    WorkingsAttempt,
    WorkingsStep,
)
from app.verification import Status
from app.workings.families import kind_of, parse_statement

ATTRIBUTION_VERSION = "attr-1"
EVENT_SCHEMA_VERSION = 1
AMBIGUOUS_STRENGTH = 0.5
ANSWER_ONLY_STRENGTH = 0.3


def probe_for(db: Session, attempt: WorkingsAttempt, knowledge: Knowledge) -> Probe | None:
    """The authored probe this attempt is answering, if it was chosen as one."""
    if attempt.purpose != "diagnostic":
        return None
    decision = db.scalar(
        select(DiagnosticDecision)
        .where(
            DiagnosticDecision.user_id == attempt.user_id,
            DiagnosticDecision.family_id == attempt.family_id,
            DiagnosticDecision.seed == attempt.seed,
        )
        .order_by(DiagnosticDecision.id.desc())
        .limit(1)
    )
    return knowledge.probes.get(decision.probe_id) if decision else None


def _was_assisted(db: Session, attempt: WorkingsAttempt, step: WorkingsStep) -> bool:
    shown = db.scalars(
        select(LearningEvent.payload).where(
            LearningEvent.attempt_id == attempt.id, LearningEvent.event_type == "intervention_shown"
        )
    ).all()
    # Only lines written after the help count as assisted, so a replay judges them the same way.
    if any(step.sequence > payload.get("after_step", 0) for payload in shown):
        return True
    if attempt.purpose != "diagnostic":
        return False
    # In a diagnostic question, being told a line was wrong is itself help for the lines after it.
    return any(
        v.scope == "transition" and v.status == Status.DISPROVED.value
        for earlier in attempt.steps
        if earlier.sequence < step.sequence
        for v in earlier.verifications
    )


def _transition_status(step: WorkingsStep) -> str:
    return next(v.status for v in step.verifications if v.scope == "transition" and v.verifier != "lean")


def _skill_rows(kind, attempt, step, status, after, knowledge, probe, matched):
    """[(skill_id, kind_of_evidence, correct, strength)]"""
    outcome = probe.skills if probe else tuple(
        s for s in (knowledge.family_outcomes.get(attempt.family_id),) if s is not None
    )
    candidates = [i.rule_id for i in step.demonstrated]
    if status == Status.VERIFIED.value:
        bare_number = kind == "expand" and step.sequence == 1 and step.goal_reached and after.lhs.__class__.__name__ in ("Num", "Neg")
        if step.sequence == 1 and step.goal_reached and (not candidates or bare_number):
            return [(s, "answer_only", True, ANSWER_ONLY_STRENGTH) for s in outcome]
        per_rule = [set(knowledge.rule_skills.get(r, ())) for r in candidates]
        if not per_rule:
            return []
        shared = set.intersection(*per_rule)
        return [(s, "demonstrated", True, 1.0) for s in sorted(shared)] + [
            (s, "inferred", True, AMBIGUOUS_STRENGTH) for s in sorted(set.union(*per_rule) - shared)
        ]
    if matched:
        skills = sorted({k for m in matched for k in knowledge.misconceptions[m].skills})
        return [(s, "demonstrated", False, 1.0) for s in skills]
    claimed = next((i for i in step.interpretations if i.source != "state_difference"), None)
    if claimed and claimed.rule_id in knowledge.rule_skills:
        return [(s, "inferred", False, AMBIGUOUS_STRENGTH) for s in knowledge.rule_skills[claimed.rule_id]]
    return [(s, "inferred", False, AMBIGUOUS_STRENGTH) for s in outcome]


def record_step(db: Session, attempt: WorkingsAttempt, step: WorkingsStep, knowledge: Knowledge) -> LearningEvent | None:
    """Add (but do not commit) the event for this step, or None if there is nothing new to record.

    Every route to evidence goes through here, including rebuilds, so this is where the opt-in is enforced."""
    if not step.profiling_eligible or not adaptive_on(db, attempt.user_id):
        return None
    status = _transition_status(step)
    if status not in (Status.VERIFIED.value, Status.DISPROVED.value):
        return None
    kind = kind_of(attempt.family_id)
    before_text = attempt.steps[step.sequence - 2].surface_text if step.sequence >= 2 else attempt.start_equation
    before, after = parse_statement(kind, before_text), parse_statement(kind, step.surface_text)

    # Keyed on the transformation itself: resubmitting the same line adds nothing.
    digest = hashlib.sha256(f"{before_text}|{step.canonical_text}".encode()).hexdigest()[:40]
    key = f"step:{attempt.id}:{digest}"
    if db.scalar(select(LearningEvent.id).where(LearningEvent.user_id == attempt.user_id, LearningEvent.idempotency_key == key)):
        return None

    probe = probe_for(db, attempt, knowledge)
    assisted = _was_assisted(db, attempt, step)
    matched = detectors.detect(kind, before, after) if status == Status.DISPROVED.value else []
    matched = [m for m in matched if m in knowledge.misconceptions]

    rows = _skill_rows(kind, attempt, step, status, after, knowledge, probe, matched)

    if status == Status.DISPROVED.value:
        responses = {h.misconception: "other_wrong" for h in probe.hypotheses} if probe and step.sequence == 1 else {}
        responses.update({m: "matches" for m in matched})
    else:
        shown = detectors.contradicted(before, {i.rule_id for i in step.demonstrated})
        responses = {m: "correct" for m in shown if m in knowledge.misconceptions}
        if probe and step.sequence == 1 and step.goal_reached:
            responses.update({h.misconception: "correct" for h in probe.hypotheses})

    event = LearningEvent(
        user_id=attempt.user_id,
        attempt_id=attempt.id,
        idempotency_key=key,
        event_type="step",
        schema_version=EVENT_SCHEMA_VERSION,
        assisted=assisted,
        payload={"step": step.sequence, "status": status, "purpose": attempt.purpose, "matched": matched},
        content_release=knowledge.release,
        content_hash=knowledge.content_hash,
    )
    event.skill_evidence = [
        SkillEvidence(
            user_id=attempt.user_id,
            skill_id=skill,
            skill_revision=knowledge.skills[skill].revision,
            kind=evidence_kind,
            correct=correct,
            strength=strength,
            learning_opportunity=attempt.purpose == "practice" and not assisted and evidence_kind == "demonstrated",
            assisted=assisted,
            attribution_version=ATTRIBUTION_VERSION,
        )
        for skill, evidence_kind, correct, strength in rows
    ]
    event.misconception_evidence = [
        MisconceptionEvidence(
            user_id=attempt.user_id,
            misconception_id=m,
            misconception_revision=knowledge.misconceptions[m].revision,
            response=response,
            item_key=f"{attempt.family_id}:{attempt.seed}",
            probe_id=probe.id if probe and any(h.misconception == m for h in probe.hypotheses) else None,
            assisted=assisted,
            detector_version=detectors.DETECTOR_VERSION,
        )
        for m, response in sorted(responses.items())
    ]
    db.add(event)
    db.flush()
    return event
