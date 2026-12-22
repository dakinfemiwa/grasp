import secrets

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.db.session import get_db
from app.mathematics.parse import ParseError
from app.mathematics.rules import LABELS, Candidate
from app.models import User, WorkingsAttempt, WorkingsStep
from app.schemas.workings import MAX_SEED, AttemptOut, CandidateOut, CreateAttemptIn, StepIn, StepOut
from app.verification import ExactVerifier, Status, Verifier
from app.workings.questions import FAMILY_ID, generate
from app.workings.service import StepConflict, submit_step

router = APIRouter(prefix="/workings", tags=["workings"])


def get_verifier() -> Verifier:
    """Dependency so tests (and later the Lean service) can substitute the verifier."""
    return ExactVerifier()


def _owned_attempt(db: Session, attempt_id: int, user: User) -> WorkingsAttempt:
    attempt = db.scalar(select(WorkingsAttempt).where(WorkingsAttempt.id == attempt_id, WorkingsAttempt.user_id == user.id))
    if attempt is None:  # same answer for "missing" and "someone else's": no existence leak
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attempt not found.")
    return attempt


def _transition(step: WorkingsStep):
    return next(v for v in step.verifications if v.scope == "transition")


def _feedback(step: WorkingsStep) -> tuple[str, str]:
    t = _transition(step)
    if t.status in (Status.EXECUTION_ERROR.value, Status.TIMEOUT.value):
        return "The checker is unavailable right now. Your line is saved and has not been marked wrong.", "retry_later"
    if t.status == Status.UNVERIFIED.value:
        return f"I can't check this line automatically ({t.reason_code.replace('_', ' ')}). It has not been marked wrong.", "continue"
    if t.status == Status.DISPROVED.value:
        return "This line does not have the same solutions as your previous line. Check the step you took.", "revise_step"
    if step.goal_reached:
        return "Your line has the same solutions as the original equation and is solved. Well done.", "done"
    if step.consistent_with_original == "no":
        return (
            "This line follows correctly from your previous line, but your working has drifted from the original equation.",
            "revise_step",
        )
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
            for i in step.interpretations
            if i.rule_id in LABELS
        ],
        claimed_reason_status=step.claim_status,  # type: ignore[arg-type]
        verification_status=t.status,
        verified_by=t.verifier,
        kernel_checked=t.kernel_checked,
        consistent_with_original=step.consistent_with_original,  # type: ignore[arg-type]
        goal_reached=step.goal_reached,
        mathematical_feedback=message,
        next_action=next_action,  # type: ignore[arg-type]
    )


def attempt_out(attempt: WorkingsAttempt) -> AttemptOut:
    question = generate(attempt.seed, attempt.family_id)
    return AttemptOut(
        id=attempt.id,
        family_id=attempt.family_id,
        family_version=attempt.family_version,
        prompt=question.prompt,
        start_equation=attempt.start_equation,
        status=attempt.status,
        steps=[step_out(s) for s in attempt.steps],
    )


@router.post("/attempts", response_model=AttemptOut, status_code=status.HTTP_201_CREATED)
def create_attempt(
    body: CreateAttemptIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> AttemptOut:
    seed = body.seed if body.seed is not None else secrets.randbelow(MAX_SEED + 1)
    try:
        question = generate(seed, body.family_id or FAMILY_ID)
    except KeyError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown question family.") from None
    attempt = WorkingsAttempt(
        user_id=user.id,
        family_id=question.family_id,
        family_version=question.family_version,
        seed=question.seed,
        start_equation=question.start_equation,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt_out(attempt)


@router.get("/attempts/{attempt_id}", response_model=AttemptOut)
def get_attempt(attempt_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> AttemptOut:
    return attempt_out(_owned_attempt(db, attempt_id, user))


@router.post("/attempts/{attempt_id}/steps", response_model=StepOut, status_code=status.HTTP_201_CREATED)
def post_step(
    attempt_id: int,
    body: StepIn,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    verifier: Verifier = Depends(get_verifier),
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
            verifier=verifier,
        )
    except ParseError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{exc.message} [{exc.code}]") from None
    except StepConflict as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    if not outcome.created:
        response.status_code = status.HTTP_200_OK
    return step_out(outcome.step)
