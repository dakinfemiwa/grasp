"""Workings question families. A question is a pure function of (family id, version, seed).

Design rule (same as the template engine): sample the independent values and DERIVE the rest so
a clean answer is guaranteed. Here: pick a, b and the answer x0, then derive c = a(x0 + b).
Every generated question is self-checked with the verifier before it is returned.
"""

import random
from dataclasses import dataclass
from fractions import Fraction

from app.mathematics.parse import parse_equation
from app.mathematics.syntax import MathState
from app.verification import Claim, ExactVerifier, Status, VerificationRequest

FAMILY_ID = "LIN-BRACKET-SOLVE"
FAMILY_VERSION = 1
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
    solution: Fraction  # server-side only; never serialised to students


def generate(seed: int, family_id: str = FAMILY_ID) -> WorkingsQuestion:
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
