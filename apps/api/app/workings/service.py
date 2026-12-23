"""Submit one line of workings: parse, interpret, verify, persist (idempotently).

Verification runs before any database write so no transaction is held open while a verifier
(later: Lean) works. A verifier failure, timeout or malformed reply is recorded as such and is
never treated as a wrong answer.
"""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.interpretation import pipeline
from app.mathematics.rules import RULE_REVISION, Candidate, claim_status
from app.mathematics.syntax import Equation, MathState, to_text
from app.models import User, WorkingsAttempt, WorkingsInterpretation, WorkingsMarkRun, WorkingsStep, WorkingsVerification
from app.verification import Claim, Status, VerificationRequest, VerificationResult, Verifier
from app.workings.families import candidates as demonstrated
from app.workings.families import canonical_line, is_goal, kind_of, parse_statement, verification_pair
from app.workings.rubric import MarkResult, StepEvidence, evidence_hash, mark_family, rubric_identity

MAX_STEPS = 40
VERIFY_TIMEOUT_S = 5.0
MATCHER_VERSION = "1"
FAST_VERIFIER_IDS = {"python-exact", "unknown"}  # first-line verifiers; anything else is a later second opinion
_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="verifier")


class StepConflict(Exception):
    """Sequence or idempotency-key problem; the API maps this to 409."""


@dataclass
class StepOutcome:
    step: WorkingsStep
    created: bool


def _technical_failure(claim: Claim, status: Status, code: str, detail: str) -> VerificationResult:
    return VerificationResult(
        status=status, claim=claim, reason_code=code, detail=detail, verifier="unknown", verifier_version="-"
    )


def safe_verify(verifier: Verifier, request: VerificationRequest, timeout_s: float | None = None) -> VerificationResult:
    """Never raises. Infrastructure problems become EXECUTION_ERROR / TIMEOUT, not student errors."""
    future = _pool.submit(verifier.verify, request)
    try:
        result = future.result(timeout=VERIFY_TIMEOUT_S if timeout_s is None else timeout_s)
    except FutureTimeout:
        future.cancel()
        return _technical_failure(request.claim, Status.TIMEOUT, "verifier_timeout", "The checker took too long.")
    except Exception:  # noqa: BLE001 - any verifier crash is an infrastructure error
        return _technical_failure(request.claim, Status.EXECUTION_ERROR, "verifier_crashed", "The checker failed.")
    if not isinstance(result, VerificationResult) or not isinstance(result.status, Status):
        return _technical_failure(
            request.claim, Status.EXECUTION_ERROR, "malformed_verifier_response", "The checker returned an unusable reply."
        )
    return result


def _state_hash(before: Equation, after: Equation, claim: Claim) -> str:
    return hashlib.sha256(f"{claim.value}|{to_text(before)}|{to_text(after)}".encode()).hexdigest()


def _find_step(db: Session, attempt_id: int, client_step_id: str) -> WorkingsStep | None:
    return db.scalar(
        select(WorkingsStep).where(WorkingsStep.attempt_id == attempt_id, WorkingsStep.client_step_id == client_step_id)
    )


def submit_step(
    db: Session,
    attempt: WorkingsAttempt,
    *,
    client_step_id: str,
    sequence: int,
    text: str,
    claimed_reason: str | None,
    claimed_operation: tuple[str, str | None] | None = None,
    interpreter: str = "patterns",
    verifier: Verifier,
) -> StepOutcome:
    """Raises mathematics.parse.ParseError for unreadable input (nothing is stored) and StepConflict."""
    existing = _find_step(db, attempt.id, client_step_id)
    if existing is not None:
        if existing.sequence != sequence or existing.surface_text != text.strip():
            raise StepConflict("client_step_id was already used for a different step.")
        return StepOutcome(existing, created=False)

    steps = list(attempt.steps)
    if attempt.status != "in_progress":
        raise StepConflict("This attempt is finished.")
    if len(steps) >= MAX_STEPS:
        raise StepConflict(f"An attempt can have at most {MAX_STEPS} lines.")
    if sequence != len(steps) + 1:
        raise StepConflict(f"Expected sequence {len(steps) + 1}.")

    kind = kind_of(attempt.family_id)
    after = parse_statement(kind, text)  # ParseError propagates: unreadable lines are not evidence
    start = parse_statement(kind, attempt.start_equation)
    before = parse_statement(kind, steps[-1].surface_text) if steps else start
    reference_text = steps[-1].surface_text if steps else attempt.start_equation

    t_before, t_after = verification_pair(kind, reference_text, text)
    transition = safe_verify(verifier, VerificationRequest(MathState(t_before), MathState(t_after), Claim.EQUIVALENT))
    if not steps:
        o_before, o_after, original = t_before, t_after, transition
    else:
        o_before, o_after = verification_pair(kind, attempt.start_equation, text)
        original = safe_verify(verifier, VerificationRequest(MathState(o_before), MathState(o_after), Claim.EQUIVALENT))

    candidates = demonstrated(kind, before, after)
    interpretation = "unknown" if not candidates else "matched" if len(candidates) == 1 else "ambiguous"
    if claimed_operation:  # a choice from the list beats anything typed
        said = pipeline.explicit(*claimed_operation)
        claimed_reason = claimed_reason or said.candidate.label  # type: ignore[union-attr]
    else:
        said = pipeline.from_text(claimed_reason, candidates, interpreter)
    claim = "not_given" if not claimed_reason else claim_status(said.candidate, candidates)
    consistent = {Status.VERIFIED: "yes", Status.DISPROVED: "no"}.get(original.status, "unknown")

    step = WorkingsStep(
        attempt_id=attempt.id,
        sequence=sequence,
        client_step_id=client_step_id,
        surface_text=text.strip(),
        canonical_text=canonical_line(kind, after),
        claimed_reason=claimed_reason,
        interpretation_status=interpretation,
        claim_status=claim,
        consistent_with_original=consistent,
        goal_reached=consistent == "yes" and is_goal(kind, after),
        profiling_eligible=db.scalar(select(User.adaptive_enabled).where(User.id == attempt.user_id)) or False,
    )
    step.interpretations = [_interpretation_row(c) for c in candidates]
    if said.candidate is not None:  # kept apart from what the line demonstrates
        step.interpretations.append(
            WorkingsInterpretation(
                rule_id=said.candidate.rule_id, rule_revision=said.candidate.revision,
                argument=said.candidate.argument, source=said.source, matcher_version=said.version,
            )
        )
    step.verifications = [
        _verification_row("transition", transition, t_before, t_after),
        _verification_row("original", original, o_before, o_after),
    ]
    db.add(step)
    try:
        db.commit()
    except IntegrityError:  # a concurrent retry won the race: return its row, add nothing
        db.rollback()
        winner = _find_step(db, attempt.id, client_step_id)
        if winner is None:
            raise StepConflict("Another line was saved at this position.") from None
        return StepOutcome(winner, created=False)
    db.refresh(step)
    return StepOutcome(step, created=True)


def _interpretation_row(c: Candidate) -> WorkingsInterpretation:
    return WorkingsInterpretation(
        rule_id=c.rule_id,
        rule_revision=RULE_REVISION,
        argument=c.argument,
        source="state_difference",
        matcher_version=MATCHER_VERSION,
    )


def _verification_row(scope: str, r: VerificationResult, before: Equation, after: Equation) -> WorkingsVerification:
    return WorkingsVerification(
        scope=scope,
        claim=r.claim.value,
        status=r.status.value,
        reason_code=r.reason_code,
        detail=r.detail,
        counterexample=r.counterexample,
        verifier=r.verifier,
        verifier_version=r.verifier_version,
        kernel_checked=r.kernel_checked,
        contract_version=r.contract_version,
        latency_ms=r.latency_ms,
        state_hash=_state_hash(before, after, r.claim),
    )



def evidence_for(attempt: WorkingsAttempt) -> list[StepEvidence]:
    """Marking input, built only from stored rows (never from client data or the answer key)."""
    out = []
    for s in attempt.steps:
        by_scope = {v.scope: v.status for v in s.verifications if v.verifier in FAST_VERIFIER_IDS}
        out.append(
            StepEvidence(
                sequence=s.sequence,
                goal_reached=s.goal_reached,
                transition_status=by_scope.get("transition", Status.EXECUTION_ERROR.value),
                original_status=by_scope.get("original", Status.EXECUTION_ERROR.value),
                rule_ids=frozenset(i.rule_id for i in s.demonstrated),
                interpretation_status=s.interpretation_status,
                claim_status=s.claim_status,
            )
        )
    return out


def record_mark_run(db: Session, attempt: WorkingsAttempt) -> WorkingsMarkRun:
    """Mark the stored evidence with the current rubric and store it, once per (rubric version, evidence).

    Append-only: if this exact marking already exists it is returned; a changed rubric or changed
    evidence adds a new run. Old runs are never edited.
    """
    evidence = evidence_for(attempt)
    digest = evidence_hash(evidence)
    rubric_id, rubric_version = rubric_identity(attempt.family_id)
    existing = db.scalar(
        select(WorkingsMarkRun).where(
            WorkingsMarkRun.attempt_id == attempt.id,
            WorkingsMarkRun.rubric_id == rubric_id,
            WorkingsMarkRun.rubric_version == rubric_version,
            WorkingsMarkRun.evidence_hash == digest,
        )
    )
    if existing is not None:
        return existing
    result = mark_family(attempt.family_id, evidence)
    run = WorkingsMarkRun(
        attempt_id=attempt.id,
        rubric_id=result.rubric_id,
        rubric_version=result.rubric_version,
        marks_awarded=result.marks_awarded,
        marks_available=result.marks_available,
        result_json=result.to_json(),
        evidence_hash=digest,
    )
    db.add(run)
    try:
        db.commit()
    except IntegrityError:  # a concurrent finish stored the same marking first
        db.rollback()
        return db.scalar(
            select(WorkingsMarkRun).where(
                WorkingsMarkRun.attempt_id == attempt.id,
                WorkingsMarkRun.rubric_id == rubric_id,
                WorkingsMarkRun.rubric_version == rubric_version,
                WorkingsMarkRun.evidence_hash == digest,
            )
        )  # type: ignore[return-value]
    db.refresh(run)
    return run


def current_result(attempt: WorkingsAttempt) -> MarkResult:
    """What the student sees: the latest stored run, else a fresh (unstored) marking for old attempts."""
    if attempt.mark_runs:
        return MarkResult.from_json(attempt.mark_runs[-1].result_json)
    return mark_family(attempt.family_id, evidence_for(attempt))


def finish_attempt(db: Session, attempt: WorkingsAttempt) -> MarkResult:
    """Idempotent: closing a finished attempt returns the stored marking, adding nothing new."""
    if attempt.status != "finished":
        attempt.status = "finished"
        db.commit()
        db.refresh(attempt)
    record_mark_run(db, attempt)
    db.refresh(attempt)
    return current_result(attempt)
