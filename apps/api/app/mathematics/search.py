"""Bounded search for a short route from a linear equation to `x = number`.

Moves are the ordinary ones (divide by a common factor, expand, move a term, divide by the coefficient).
It is breadth-first with caps on depth, states and time, so "shortest" means shortest among these moves.
A move is only kept if the exact verifier agrees the solutions are unchanged.
"""

import time
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from fractions import Fraction

from app.mathematics.parse import parse_equation
from app.mathematics.poly import Poly, Unsupported, const, equation_variable, poly_text, scale, sub, to_poly
from app.mathematics.rules import ADD_BOTH, DIVIDE_BOTH, EXPAND, SUBTRACT_BOTH
from app.mathematics.syntax import Add, Equation, Expr, MathState, Mul, Neg, bracket_count, to_text
from app.verification import Claim, ExactVerifier, Status, VerificationRequest

MAX_DEPTH = 6
MAX_STATES = 300
MAX_SECONDS = 1.0


@dataclass(frozen=True)
class Route:
    rules: tuple[str, ...]
    lines: tuple[str, ...]


def _bracket_factor(side: Expr, var: str) -> Fraction | None:
    """k when the side is k(...), else None."""
    if isinstance(side, Neg):
        k = _bracket_factor(side.arg, var)
        return None if k is None else -k
    if isinstance(side, Mul) and isinstance(side.right, Add):
        return const(to_poly(side.left, var))
    return None


def _text(side: Expr, var: str) -> str:
    """Readable form of one side, keeping a single bracket if there is one."""
    k = _bracket_factor(side, var)
    if k is None or k == 1:
        return poly_text(to_poly(side, var), var)
    inner = side.arg.right if isinstance(side, Neg) else side.right  # type: ignore[union-attr]
    return f"{poly_text({0: k}, var)}({poly_text(to_poly(inner, var), var)})"


def _moves(eq: Equation, var: str) -> Iterator[tuple[str, str]]:
    """(rule, next line)."""
    left, right = to_poly(eq.lhs, var), to_poly(eq.rhs, var)
    if bracket_count(eq.lhs) + bracket_count(eq.rhs):
        yield EXPAND, f"{poly_text(left, var)} = {poly_text(right, var)}"
        for side, other, swapped in ((eq.lhs, right, False), (eq.rhs, left, True)):
            k = _bracket_factor(side, var)
            if k not in (None, 0, 1):
                inner = poly_text(scale(to_poly(side, var), 1 / k), var)
                value = poly_text(scale(other, 1 / k), var)
                yield DIVIDE_BOTH, f"{value} = {inner}" if swapped else f"{inner} = {value}"
        return
    for p, q in ((left, right), (right, left)):
        for degree, coefficient in p.items():
            # Move a term off a side that has something else on it, or an x term that is on both sides.
            if (degree == 0 and len(p) > 1) or (degree == 1 and 1 in q):
                term: Poly = {degree: coefficient}
                rule = SUBTRACT_BOTH if coefficient > 0 else ADD_BOTH
                yield rule, f"{poly_text(sub(left, term), var)} = {poly_text(sub(right, term), var)}"
    for p in (left, right):
        if set(p) == {1} and p[1] != 1:
            yield DIVIDE_BOTH, f"{poly_text(scale(left, 1 / p[1]), var)} = {poly_text(scale(right, 1 / p[1]), var)}"


def _solved(eq: Equation, var: str) -> bool:
    for a, b in ((eq.lhs, eq.rhs), (eq.rhs, eq.lhs)):
        if to_text(a) == var and const(to_poly(b, var)) is not None:
            return True
    return False


def shortest_route(equation: str) -> Route | None:
    """None when no route is found inside the caps (which is not a claim that there is none)."""
    deadline = time.monotonic() + MAX_SECONDS
    verifier = ExactVerifier()
    try:
        start = parse_equation(equation)
        var = equation_variable(start)
        queue: deque[tuple[Equation, tuple[str, ...], tuple[str, ...]]] = deque([(start, (), ())])
        seen = {to_text(start)}
        while queue and len(seen) <= MAX_STATES and time.monotonic() < deadline:
            eq, rules, lines = queue.popleft()
            if _solved(eq, var):
                return Route(rules, lines)
            if len(rules) >= MAX_DEPTH:
                continue
            for rule, line in _moves(eq, var):
                nxt = parse_equation(line)
                if to_text(nxt) in seen:
                    continue
                check = verifier.verify(VerificationRequest(MathState(start), MathState(nxt), Claim.EQUIVALENT))
                if check.status is Status.VERIFIED:
                    seen.add(to_text(nxt))
                    queue.append((nxt, (*rules, rule), (*lines, line)))
    except (Unsupported, ValueError):
        return None
    return None
