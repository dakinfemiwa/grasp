"""Workings question families. A question is a pure function of (family id, version, seed).

Design rule (same as the template engine): sample the independent values and DERIVE the rest so
a clean answer is guaranteed. Here: pick a, b and the answer x0, then derive c = a(x0 + b).
Every generated question is self-checked with the verifier before it is returned.
"""

import random
from dataclasses import dataclass, field
from fractions import Fraction

from app.mathematics.parse import parse_equation, parse_expression
from app.mathematics.syntax import Equation, MathState, bracket_count
from app.verification import Claim, ExactVerifier, Status, VerificationRequest

FAMILY_ID = "LIN-BRACKET-SOLVE"  # the default family
FAMILY_VERSION = 1
EXPAND_LINEAR, EXPAND_NEGATIVE, EXPAND_NUMERIC = "ALG-EXPAND-LINEAR", "ALG-EXPAND-NEGATIVE", "ALG-EXPAND-NUMERIC"
FAMILY_IDS = (FAMILY_ID, EXPAND_LINEAR, EXPAND_NEGATIVE, EXPAND_NUMERIC)
MAX_SEED = 2**31 - 1


class InvalidQuestion(Exception):
    """A generated question failed its own checks. Raised at generation, never during an attempt."""


@dataclass(frozen=True)
class WorkingsQuestion:
    family_id: str
    family_version: int
    seed: int
    start_equation: str
    prompt: str
    solution: Fraction | None  # server-side only; never serialised to students
    # Server-side only: misconception id -> the wrong line that misconception would produce (for diagnosis).
    signatures: dict[str, str] = field(default_factory=dict)


def generate(seed: int, family_id: str = FAMILY_ID) -> WorkingsQuestion:
    if family_id in (EXPAND_LINEAR, EXPAND_NEGATIVE, EXPAND_NUMERIC):
        return _generate_expand(seed, family_id)
    if family_id != FAMILY_ID:
        raise KeyError(family_id)
    rng = random.Random(f"{FAMILY_ID}:v{FAMILY_VERSION}:{seed}")
    a = rng.randint(2, 9)
    b = rng.choice([n for n in range(-9, 10) if n != 0])
    x0 = rng.choice([n for n in range(-9, 13) if n != -b])  # x0 + b != 0, so c != 0
    c = a * (x0 + b)
    inner = f"x + {b}" if b > 0 else f"x - {-b}"
    equation = f"{a}({inner}) = {c}"
    question = WorkingsQuestion(
        family_id=FAMILY_ID,
        family_version=FAMILY_VERSION,
        seed=seed,
        start_equation=equation,
        prompt=f"Solve {equation}. Show each line of your working.",
        solution=Fraction(x0),
    )
    _self_check(question)
    return question


def _self_check(q: WorkingsQuestion) -> None:
    start = parse_equation(q.start_equation)
    answer = parse_equation(f"x = {q.solution}")
    result = ExactVerifier().verify(VerificationRequest(MathState(start), MathState(answer), Claim.EQUIVALENT))
    if result.status is not Status.VERIFIED:
        raise InvalidQuestion(f"{q.start_equation}: expected solution failed verification ({result.reason_code})")


# --- expand families (derive, don't filter: the wrong-answer signature comes from the same parameters) ----------


def _sum_text(b: int) -> str:
    return f"+ {b}" if b > 0 else f"- {-b}"


def _generate_expand(seed: int, family_id: str) -> WorkingsQuestion:
    rng = random.Random(f"{family_id}:v1:{seed}")
    if family_id == EXPAND_NUMERIC:
        a, b, c = rng.randint(2, 9), rng.randint(1, 9), rng.randint(1, 9)
        start, prompt = f"{a}({b} + {c})", f"Work out {a}({b} + {c}). Show each line of your working."
        signatures = {"algebra.expand.first_term_only": f"{a * b + c}"}
    else:
        a = rng.randint(2, 9) if family_id == EXPAND_LINEAR else -rng.randint(2, 9)
        b = rng.choice([n for n in range(-9, 10) if n != 0])
        start = f"{a}(x {_sum_text(b)})"
        prompt = f"Expand {start}. Show each line of your working."
        signatures = {"algebra.expand.first_term_only": f"{a}x {_sum_text(b)}"}
    question = WorkingsQuestion(
        family_id=family_id, family_version=FAMILY_VERSION, seed=seed,
        start_equation=start, prompt=prompt, solution=None, signatures=signatures,
    )
    _self_check_expand(question)
    return question


def _self_check_expand(q: WorkingsQuestion) -> None:
    """The start must have a bracket, and every signature must be a genuinely DIFFERENT value (else it is no probe)."""
    start = parse_expression(q.start_equation)
    if bracket_count(start) < 1:
        raise InvalidQuestion(f"{q.start_equation}: no bracket to expand")
    for name, wrong in q.signatures.items():
        r = ExactVerifier().verify(
            VerificationRequest(MathState(Equation(start, start)), MathState(Equation(start, parse_expression(wrong))), Claim.EQUIVALENT)
        )
        if r.status is not Status.DISPROVED:
            raise InvalidQuestion(f"{q.start_equation}: signature for {name} is not actually wrong ({r.status})")
