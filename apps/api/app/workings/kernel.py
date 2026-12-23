"""Second-opinion kernel checks, run in the background AFTER a step is saved and answered.

The student already has the fast exact-verifier answer. Here Lean re-checks the lines that the fast
verifier VERIFIED and, if the kernel agrees, a new verification row (`verifier=lean`,
`kernel_checked=true`) is appended. Nothing is overwritten, and a Lean failure changes nothing for the
student: it is stored as information only. Never raises.
"""

import logging
from collections.abc import Callable
from contextlib import AbstractContextManager

from sqlalchemy.orm import Session

from app.mathematics.syntax import MathState
from app.models import WorkingsStep
from app.verification import Claim, Status, VerificationRequest, Verifier
from app.workings.families import kind_of, verification_pair
from app.workings.service import FAST_VERIFIER_IDS, _verification_row, safe_verify

log = logging.getLogger("grasp.kernel")
KERNEL_TIMEOUT_S = 90.0

SessionFactory = Callable[[], AbstractContextManager[Session]]


def run_kernel_checks(session_factory: SessionFactory, lean: Verifier, step_id: int, timeout_s: float = KERNEL_TIMEOUT_S) -> int:
    """Returns how many new Lean verification rows were stored."""
    try:
        with session_factory() as db:
            step = db.get(WorkingsStep, step_id)
            if step is None:
                return 0
            attempt, steps = step.attempt, step.attempt.steps
            kind = kind_of(attempt.family_id)
            previous = steps[step.sequence - 2].surface_text if step.sequence >= 2 else None
            refs = {"transition": previous or attempt.start_equation, "original": attempt.start_equation}
            done = {(v.scope, v.verifier) for v in step.verifications}
            stored = 0
            for scope in ("transition", "original"):
                before_eq, after_eq = verification_pair(kind, refs[scope], step.surface_text)
                fast = next((v for v in step.verifications if v.scope == scope and v.verifier in FAST_VERIFIER_IDS), None)
                if fast is None or fast.status != Status.VERIFIED.value or (scope, "lean") in done:
                    continue
                result = safe_verify(lean, VerificationRequest(MathState(before_eq), MathState(after_eq), Claim.EQUIVALENT), timeout_s)
                step.verifications.append(_verification_row(scope, result, before_eq, after_eq))
                stored += 1
                if scope == "transition" and step.sequence == 1:  # transition == original for the first line
                    done.add(("original", "lean"))
                    step.verifications.append(_verification_row("original", result, before_eq, after_eq))
                    stored += 1
                    break
            db.commit()
            return stored
    except Exception:  # noqa: BLE001 - background work must never raise into the server
        log.exception("kernel check failed for step %s", step_id)
        return 0
