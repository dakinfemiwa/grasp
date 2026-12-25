import logging
import secrets
from collections.abc import Callable
from contextlib import contextmanager
from functools import partial

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.config import Settings, get_settings
from app.core.ratelimit import limited
from app.db.session import SessionLocal
from app.db.session import get_db
from app.diagnosis.select import open_decision
from app.diagnosis.service import observe_step
from app.interpretation.pipeline import InvalidOperation
from app.mathematics.parse import ParseError
from app.mathematics.rules import LABELS, Candidate
from app.models import User, WorkingsAttempt, WorkingsStep
from app.schemas.workings import (
    MAX_SEED,
    AttemptOut,
    CandidateOut,
    CreateAttemptIn,
    CriterionOut,
    HelpOut,
    ResultOut,
    StepIn,
    StepOut,
)
from app.teaching import service as teaching
from app.verification import ExactVerifier, Status, Verifier
from app.verification.lean_client import LeanVerifier
from app.workings.families import KIND_EXPAND, kind_of
from app.workings import strategy
from app.workings.kernel import run_kernel_checks
from app.workings.questions import FAMILY_ID, generate
from app.workings.rubric import MarkResult
from app.workings.service import StepConflict, current_result, finish_attempt, submit_step

router = APIRouter(prefix="/workings", tags=["workings"])
log = logging.getLogger("grasp.workings")

# Each verified line runs the checker, so steps get the tightest budget.
_new_attempt_user = limited("workings.attempts", lambda s: s.rate_limit_attempts_per_hour, 3600)
_step_user = limited("workings.steps", lambda s: s.rate_limit_steps_per_minute, 60)
_finish_user = limited("workings.finish", lambda s: s.rate_limit_finish_per_minute, 60)


RECENT_QUESTIONS, FRESH_TRIES = 50, 20


def get_verifier() -> Verifier:
    """Dependency so tests (and later the Lean service) can substitute the verifier."""
    return ExactVerifier()


KernelRunner = Callable[[int], None]


@contextmanager
def _session_scope():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_kernel_runner(settings: Settings = Depends(get_settings)) -> KernelRunner | None:
    """Background Lean second opinion, or None when LEAN_SERVICE_URL is not set. Tests override this."""
    if not settings.lean_service_url:
        return None
    lean = LeanVerifier(settings.lean_service_url, settings.lean_timeout_s)
    return partial(run_kernel_checks, _session_scope, lean, timeout_s=settings.lean_timeout_s + 5)  # type: ignore[arg-type,return-value]


def _owned_attempt(db: Session, attempt_id: int, user: User) -> WorkingsAttempt:
    attempt = db.scalar(select(WorkingsAttempt).where(WorkingsAttempt.id == attempt_id, WorkingsAttempt.user_id == user.id))
    if attempt is None:  # same answer for "missing" and "someone else's": no existence leak
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attempt not found.")
    return attempt


def _transition(step: WorkingsStep):
    """The fast verifier's answer (the one the student sees); Lean rows are a later second opinion."""
    return next(v for v in step.verifications if v.scope == "transition" and v.verifier != "lean")


def _kernel_checked(step: WorkingsStep) -> bool:
    return any(v.scope == "transition" and v.kernel_checked and v.status == Status.VERIFIED.value for v in step.verifications)


def _feedback(step: WorkingsStep) -> tuple[str, str]:
    t = _transition(step)
    expand = kind_of(step.attempt.family_id) == KIND_EXPAND
    if t.status in (Status.EXECUTION_ERROR.value, Status.TIMEOUT.value):
        return "The checker is unavailable right now. Your line is saved and has not been marked wrong.", "retry_later"
    if t.status == Status.UNVERIFIED.value:
        return f"I can't check this line automatically ({t.reason_code.replace('_', ' ')}). It has not been marked wrong.", "continue"
    if t.status == Status.DISPROVED.value:
        if expand:
            return "This line is not equal to your previous line. Check the step you took.", "revise_step"
        return "This line does not have the same solutions as your previous line. Check the step you took.", "revise_step"
    if step.goal_reached and expand:
        return "Your line is equal to the original expression and is finished. Well done.", "done"
    if step.goal_reached:
        return "Your line has the same solutions as the original equation and is solved. Well done.", "done"
    if step.consistent_with_original == "no":
        return (
            "This line follows correctly from your previous line, but your working has drifted from the original question.",
            "revise_step",
        )
    if expand:
        return "This line is equal to your previous line. Keep going.", "continue"
    return "This line keeps the same solutions. Keep going.", "continue"


def step_out(step: WorkingsStep) -> StepOut:
    t = _transition(step)
    message, next_action = _feedback(step)
    return StepOut(
        sequence=step.sequence,
        client_step_id=step.client_step_id,
        expression=step.surface_text,
        claimed_reason=step.claimed_reason,
        interpretation_status=step.interpretation_status,  # type: ignore[arg-type]
        candidate_operations=[
            CandidateOut(rule_id=i.rule_id, label=Candidate(i.rule_id, i.argument).label, argument=i.argument)
            for i in step.demonstrated
            if i.rule_id in LABELS
        ],
        claimed_reason_status=step.claim_status,  # type: ignore[arg-type]
        verification_status=t.status,
        verified_by=t.verifier,
        kernel_checked=_kernel_checked(step),
        consistent_with_original=step.consistent_with_original,  # type: ignore[arg-type]
        goal_reached=step.goal_reached,
        mathematical_feedback=message,
        next_action=next_action,  # type: ignore[arg-type]
    )


RESULT_NOTE = (
    "Grasp practice marking against a versioned rubric. It is not examiner-equivalent. "
    "Lines the checker could not verify are pending, never counted as wrong."
)


def result_out(r: MarkResult) -> ResultOut:
    return ResultOut(
        rubric_id=r.rubric_id,
        rubric_version=r.rubric_version,
        marks_awarded=r.marks_awarded,
        marks_available=r.marks_available,
        criteria=[
            CriterionOut(
                id=c.id, description=c.description, marks=c.marks, state=c.state,  # type: ignore[arg-type]
                evidence_steps=list(c.evidence_steps), basis=c.basis,
            )
            for c in r.criteria
        ],
        correctness=r.correctness,  # type: ignore[arg-type]
        completeness=r.completeness,  # type: ignore[arg-type]
        unresolved_steps=list(r.unresolved_steps),
        ambiguous_steps=list(r.ambiguous_steps),
        locally_valid_after_error=list(r.locally_valid_after_error),
        claimed_method_mismatches=list(r.claimed_method_mismatches),
        strategy_notes=list(r.strategy_notes),
        note=RESULT_NOTE,
    )


def _with_notes(result: ResultOut, notes: list[str]) -> ResultOut:
    return result.model_copy(update={"strategy_notes": [*result.strategy_notes, *notes]})


def attempt_out(db: Session, attempt: WorkingsAttempt) -> AttemptOut:
    question = generate(attempt.seed, attempt.family_id)
    return AttemptOut(
        id=attempt.id,
        family_id=attempt.family_id,
        family_version=attempt.family_version,
        prompt=question.prompt,
        start_equation=attempt.start_equation,
        kind=kind_of(attempt.family_id),
        status=attempt.status,
        steps=[step_out(s) for s in attempt.steps],
        result=_with_notes(result_out(current_result(attempt)), strategy.stored(db, attempt))
        if attempt.status == "finished" else None,
        help_available=teaching.available(db, attempt) is not None,
    )


@router.post("/attempts", response_model=AttemptOut, status_code=status.HTTP_201_CREATED)
def create_attempt(
    body: CreateAttemptIn, db: Session = Depends(get_db), user: User = Depends(_new_attempt_user)
) -> AttemptOut:
    family_id = body.family_id or FAMILY_ID
    # Only so that the same question is not given again; nothing is inferred from it.
    seen = [] if body.seed is not None else db.scalars(
        select(WorkingsAttempt.start_equation)
        .where(WorkingsAttempt.user_id == user.id, WorkingsAttempt.family_id == family_id)
        .order_by(WorkingsAttempt.id.desc())
        .limit(RECENT_QUESTIONS)
    ).all()
    try:
        for _ in range(FRESH_TRIES):
            question = generate(body.seed if body.seed is not None else secrets.randbelow(MAX_SEED + 1), family_id)
            if question.start_equation not in seen:
                break
    except KeyError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown question family.") from None
    attempt = WorkingsAttempt(
        user_id=user.id,
        family_id=question.family_id,
        family_version=question.family_version,
        seed=question.seed,
        start_equation=question.start_equation,
        # Decided by the server: only a question it recommended counts as diagnostic.
        purpose="diagnostic" if open_decision(db, user.id, question.family_id, question.seed) else "practice",
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt_out(db, attempt)


@router.get("/attempts/{attempt_id}", response_model=AttemptOut)
def get_attempt(attempt_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> AttemptOut:
    return attempt_out(db, _owned_attempt(db, attempt_id, user))


@router.post("/attempts/{attempt_id}/steps", response_model=StepOut, status_code=status.HTTP_201_CREATED)
def post_step(
    attempt_id: int,
    body: StepIn,
    response: Response,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(_step_user),
    verifier: Verifier = Depends(get_verifier),
    kernel: KernelRunner | None = Depends(get_kernel_runner),
    settings: Settings = Depends(get_settings),
) -> StepOut:
    attempt = _owned_attempt(db, attempt_id, user)
    try:
        outcome = submit_step(
            db,
            attempt,
            client_step_id=body.client_step_id,
            sequence=body.sequence,
            text=body.workings.expression,
            claimed_reason=body.claimed_reason,
            claimed_operation=(body.claimed_operation.rule_id, body.claimed_operation.argument)
            if body.claimed_operation else None,
            interpreter=settings.interpreter,
            verifier=verifier,
        )
    except InvalidOperation as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{exc} [bad_operation]") from None
    except ParseError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{exc.message} [{exc.code}]") from None
    except StepConflict as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    if not outcome.created:
        response.status_code = status.HTTP_200_OK
    else:
        observe_step(db, attempt, outcome.step)
        if kernel is not None:
            background.add_task(kernel, outcome.step.id)
    return step_out(outcome.step).model_copy(update={"help_available": teaching.available(db, attempt) is not None})


@router.post("/attempts/{attempt_id}/help", response_model=HelpOut)
def get_help(attempt_id: int, db: Session = Depends(get_db), user: User = Depends(_finish_user)) -> HelpOut:
    """Authored help for a repeated pattern. Asking marks the rest of this attempt as assisted."""
    intervention = teaching.give(db, _owned_attempt(db, attempt_id, user))
    if intervention is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No help is available for this question.")
    return HelpOut.model_validate(intervention.model_dump(include={"hint", "worked_example", "contrast", "transfer_family"}))


@router.post("/attempts/{attempt_id}/finish", response_model=ResultOut)
def finish(attempt_id: int, db: Session = Depends(get_db), user: User = Depends(_finish_user)) -> ResultOut:
    """Idempotent. Marks from stored evidence only; later lines can no longer be added."""
    attempt = _owned_attempt(db, attempt_id, user)
    result = result_out(finish_attempt(db, attempt))
    try:
        notes = strategy.record(db, attempt)
    except Exception:  # remarks are extra; they must never cost a student their result
        db.rollback()
        log.exception("strategy evaluation failed for attempt id=%s", attempt_id)
        notes = []
    return _with_notes(result, notes)
