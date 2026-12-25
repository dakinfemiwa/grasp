"""Questions about how an expression is written, as opposed to what it equals."""

from collections.abc import Iterator
from fractions import Fraction

from app.mathematics.parse import ParseError, parse_expression
from app.mathematics.poly import Unsupported, const, degree, equation_variable, to_poly
from app.mathematics.syntax import Equation, Expr, Mul, Neg, Num


def _factors(e: Expr) -> Iterator[Expr]:
    if isinstance(e, Mul):
        yield from _factors(e.left)
        yield from _factors(e.right)
    elif isinstance(e, Neg):
        yield Num(Fraction(-1))
        yield from _factors(e.arg)
    else:
        yield e


def is_product_of_two_brackets(text: str) -> bool:
    """Two linear factors with whole-number coefficients, in any order, with any whole-number multiplier."""
    try:
        e = parse_expression(text)
        var = equation_variable(Equation(e, e))
        polys = [to_poly(f, var) for f in _factors(e)]
    except (ParseError, Unsupported):
        return False
    whole = all(c.denominator == 1 for p in polys for c in p.values())
    return whole and all(const(p) is not None or degree(p) == 1 for p in polys) and sum(degree(p) == 1 for p in polys) == 2
