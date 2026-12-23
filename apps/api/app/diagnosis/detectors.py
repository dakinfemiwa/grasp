"""Structural detectors: does a line have the exact shape a known misconception would produce?

A match is evidence, not a conclusion. Detectors are only run on lines the verifier DISPROVED;
contradictions are only drawn from lines it VERIFIED.
"""

from collections.abc import Iterator
from fractions import Fraction

from app.mathematics.poly import Poly, Unsupported, add, const, equation_variable, scale, sub, to_poly
from app.mathematics.rules import ADD_BOTH, DIVIDE_BOTH, EXPAND, MULTIPLY_BOTH, SUBTRACT_BOTH
from app.mathematics.syntax import Add, Div, Equation, Expr, Mul, Neg, Pow

DETECTOR_VERSION = "detect-1"

FIRST_TERM_ONLY = "algebra.expand.first_term_only"
ONE_SIDE_ONLY = "algebra.equation.one_side_only"
DIVIDE_ONE_TERM = "algebra.solve.divide_one_term"
SIGN_ON_TRANSPOSING = "algebra.solve.sign_on_transposing"


def _partial_expansions(e: Expr, var: str) -> Iterator[Expr]:
    """`e` with one product k(p + q) rewritten as kp + q."""
    if isinstance(e, Mul):
        for factor, bracket in ((e.left, e.right), (e.right, e.left)):
            if isinstance(bracket, Add):
                k = const(to_poly(factor, var))
                if k is not None and k != 1:
                    yield Add(Mul(factor, bracket.left), bracket.right)
    if isinstance(e, Neg):
        yield from (Neg(x) for x in _partial_expansions(e.arg, var))
    elif isinstance(e, Pow):
        return
    elif isinstance(e, (Add, Mul, Div)):
        yield from (type(e)(x, e.right) for x in _partial_expansions(e.left, var))
        yield from (type(e)(e.left, x) for x in _partial_expansions(e.right, var))


def _first_term_only(before: Expr, after: Poly, var: str) -> bool:
    true_value = to_poly(before, var)
    return any(to_poly(x, var) == after != true_value for x in _partial_expansions(before, var))


def _terms(p: Poly) -> Iterator[Poly]:
    for degree, coefficient in p.items():
        yield {degree: coefficient}


def _divided_one_term(side: Poly, other: Poly, new_side: Poly, new_other: Poly) -> bool:
    value, new_value = const(other), const(new_other)
    if value is None or new_value is None or value == 0 or new_value == 0 or len(side) < 2:
        return False
    k = value / new_value
    if k == 1 or set(side) != set(new_side):
        return False
    divided = [new_side[d] == side[d] / k for d in side]
    kept = [new_side[d] == side[d] for d in side]
    return all(a or b for a, b in zip(divided, kept)) and any(divided) and any(kept)


def _moved_without_sign_change(side: Poly, other: Poly, new_side: Poly, new_other: Poly) -> bool:
    return any(new_side == sub(side, t) and new_other == add(other, t) for t in _terms(side))


def _one_side_changed(side: Poly, new_side: Poly) -> bool:
    difference = sub(new_side, side)
    if len(difference) == 1:  # a single term added or taken away
        return True
    if not side or set(side) != set(new_side):
        return False
    ratios = {new_side[d] / side[d] for d in side}
    return len(ratios) == 1 and ratios != {Fraction(1)}


def detect(kind: str, before: Equation, after: Equation) -> list[str]:
    """Misconceptions whose signature this (wrong) line matches. At most the most specific one."""
    try:
        var = equation_variable(before, after)
        left, right = to_poly(before.lhs, var), to_poly(before.rhs, var)
        new_left, new_right = to_poly(after.lhs, var), to_poly(after.rhs, var)
        if kind == "expand":
            return [FIRST_TERM_ONLY] if _first_term_only(before.lhs, new_left, var) else []
        if (new_right == right and _first_term_only(before.lhs, new_left, var)) or (
            new_left == left and _first_term_only(before.rhs, new_right, var)
        ):
            return [FIRST_TERM_ONLY]
        sides = ((left, right, new_left, new_right), (right, left, new_right, new_left))
        if any(_divided_one_term(*s) for s in sides):
            return [DIVIDE_ONE_TERM]
        if any(_moved_without_sign_change(*s) for s in sides):
            return [SIGN_ON_TRANSPOSING]
        if (new_right == right and _one_side_changed(left, new_left)) or (
            new_left == left and _one_side_changed(right, new_right)
        ):
            return [ONE_SIDE_ONLY]
    except Unsupported:
        return []
    return []


def contradicted(before: Equation, rule_ids: set[str]) -> list[str]:
    """Misconceptions this (correct) line had the chance to show and did not."""
    try:
        var = equation_variable(before)
        out = []
        if EXPAND in rule_ids and any(True for side in (before.lhs, before.rhs) for _ in _partial_expansions(side, var)):
            out.append(FIRST_TERM_ONLY)
        if DIVIDE_BOTH in rule_ids and any(len(to_poly(s, var)) >= 2 for s in (before.lhs, before.rhs)):
            out.append(DIVIDE_ONE_TERM)
        if rule_ids & {ADD_BOTH, SUBTRACT_BOTH}:
            out.append(SIGN_ON_TRANSPOSING)
        if rule_ids & {ADD_BOTH, SUBTRACT_BOTH, MULTIPLY_BOTH, DIVIDE_BOTH}:
            out.append(ONE_SIDE_ONLY)
        return out
    except Unsupported:
        return []
