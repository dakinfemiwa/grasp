"""Rule matching: propose which operations could turn `before` into `after`.

This only describes the *shape* of a transformation (add 2 to both sides, divide by 3, expand
brackets). Whether the step is mathematically valid is the verifier's job; a described operation
can be invalid and is kept, since plausible invalid operations feed misconception matching later.
Several candidates may match (a compressed step is not attributed to one hidden path).
"""

import re
from dataclasses import dataclass
from fractions import Fraction

from app.mathematics.parse import ParseError, parse_expression
from app.mathematics.poly import (
    Poly,
    Unsupported,
    const,
    equation_variable,
    poly_text,
    scale,
    sub,
    to_poly,
)
from app.mathematics.syntax import Equation, bracket_count

RULE_REVISION = 1

ADD_BOTH = "algebra.add_both"
SUBTRACT_BOTH = "algebra.subtract_both"
MULTIPLY_BOTH = "algebra.multiply_both"
DIVIDE_BOTH = "algebra.divide_both"
EXPAND = "algebra.expand_brackets"
SIMPLIFY = "algebra.simplify"

LABELS = {
    ADD_BOTH: "add to both sides",
    SUBTRACT_BOTH: "subtract from both sides",
    MULTIPLY_BOTH: "multiply both sides",
    DIVIDE_BOTH: "divide both sides",
    EXPAND: "expand brackets",
    SIMPLIFY: "simplify",
}


@dataclass(frozen=True)
class Candidate:
    rule_id: str
    argument: str | None = None  # canonical text of the operand, e.g. "3" or "2x"
    revision: int = RULE_REVISION

    @property
    def label(self) -> str:
        base = LABELS[self.rule_id]
        if self.argument is None:
            return base
        verb = {
            ADD_BOTH: f"add {self.argument} to both sides",
            SUBTRACT_BOTH: f"subtract {self.argument} from both sides",
            MULTIPLY_BOTH: f"multiply both sides by {self.argument}",
            DIVIDE_BOTH: f"divide both sides by {self.argument}",
        }
        return verb.get(self.rule_id, base)


def _frac_text(k: Fraction) -> str:
    return str(k.numerator) if k.denominator == 1 else f"{k.numerator}/{k.denominator}"


def _ratio(num: Poly, den: Poly) -> Fraction | None:
    """k such that num == k * den (k a non-zero constant), else None."""
    if not den or not num or set(num) != set(den):
        return None
    d = max(den)
    k = num[d] / den[d]
    return k if all(num[i] == k * den[i] for i in den) else None


def _scale_factor(lb: Poly, rb: Poly, la: Poly, ra: Poly) -> Fraction | None:
    """k != 0 with la == k*lb and ra == k*rb. A zero side constrains nothing but must stay zero."""
    k: Fraction | None = None
    for num, den in ((la, lb), (ra, rb)):
        if not den:
            if num:
                return None
            continue
        r = _ratio(num, den)
        if r is None or (k is not None and r != k):
            return None
        k = r
    return k


def propose(before: Equation, after: Equation) -> list[Candidate]:
    try:
        var = equation_variable(before, after)
        lb, rb = to_poly(before.lhs, var), to_poly(before.rhs, var)
        la, ra = to_poly(after.lhs, var), to_poly(after.rhs, var)
    except Unsupported:
        return []

    out: list[Candidate] = []
    dl, dr = sub(la, lb), sub(ra, rb)
    if dl == dr and dl:  # the same amount appeared on both sides
        positive = dl[max(dl)] > 0
        magnitude = dl if positive else scale(dl, Fraction(-1))
        out.append(Candidate(ADD_BOTH if positive else SUBTRACT_BOTH, poly_text(magnitude, var)))

    k = _scale_factor(lb, rb, la, ra)
    if k is not None and k != 1:
        divide = abs(k) < 1
        out.append(Candidate(DIVIDE_BOTH if divide else MULTIPLY_BOTH, _frac_text(1 / k if divide else k)))

    if la == lb and ra == rb and (before.lhs != after.lhs or before.rhs != after.rhs):
        fewer = bracket_count(after.lhs) + bracket_count(after.rhs) < bracket_count(before.lhs) + bracket_count(before.rhs)
        out.append(Candidate(EXPAND if fewer else SIMPLIFY))
    return out


# --- the student's own words ------------------------------------------------------------------

_NUMBER = r"([-+]?[\w./^]+)"
_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(rf"\b(?:subtract|take away|minus|take)\s+{_NUMBER}(?:\s+from)?\s+(?:both|each)"), SUBTRACT_BOTH),
    (re.compile(rf"\badd\s+{_NUMBER}(?:\s+to)?\s+(?:both|each)"), ADD_BOTH),
    (re.compile(rf"\bdivide\s+(?:both|each)\s+sides?\s+by\s+{_NUMBER}"), DIVIDE_BOTH),
    (re.compile(rf"\bmultiply\s+(?:both|each)\s+sides?\s+by\s+{_NUMBER}"), MULTIPLY_BOTH),
    (re.compile(r"\b(?:expand|multiply out)\b"), EXPAND),
    (re.compile(r"\b(?:simplify|collect)\b"), SIMPLIFY),
]


def parse_claimed_reason(text: str | None) -> Candidate | None:
    """Map free text to one operation, or None when it is not recognised (never a guess)."""
    if not text:
        return None
    lowered = text.lower().strip()
    for pattern, rule_id in _PATTERNS:
        m = pattern.search(lowered)
        if not m:
            continue
        if rule_id in (EXPAND, SIMPLIFY):
            return Candidate(rule_id)
        try:
            poly = to_poly(parse_expression(m.group(1)), "x")
        except (ParseError, Unsupported):
            return None
        k = const(poly)
        return Candidate(rule_id, _frac_text(k) if k is not None else poly_text(poly, "x"))
    return None


def claim_status(claimed: Candidate | None, candidates: list[Candidate]) -> str:
    """`consistent` / `inconsistent` / `unrecognised` / `not_given`."""
    if claimed is None:
        return "unrecognised"
    for c in candidates:
        if c.rule_id == claimed.rule_id and (claimed.argument is None or c.argument == claimed.argument):
            return "consistent"
    return "inconsistent"
