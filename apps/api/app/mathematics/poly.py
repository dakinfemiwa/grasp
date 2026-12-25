"""Exact univariate polynomials over the rationals, built from the AST.

A polynomial is `{degree: Fraction}` with no zero coefficients. Anything that cannot be expressed
this way (division by a variable expression, several variables, degree above MAX_DEGREE) raises
Unsupported with a reason code, so callers answer UNVERIFIED rather than guess.
"""

from fractions import Fraction

from app.mathematics.syntax import Add, Div, Equation, Expr, Mul, Neg, Num, Pow, Var, variables

MAX_DEGREE = 4
Poly = dict[int, Fraction]


class Unsupported(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _trim(p: Poly) -> Poly:
    return {d: c for d, c in p.items() if c != 0}


def add(a: Poly, b: Poly) -> Poly:
    out = dict(a)
    for d, c in b.items():
        out[d] = out.get(d, Fraction(0)) + c
    return _trim(out)


def neg(a: Poly) -> Poly:
    return {d: -c for d, c in a.items()}


def sub(a: Poly, b: Poly) -> Poly:
    return add(a, neg(b))


def mul(a: Poly, b: Poly) -> Poly:
    out: Poly = {}
    for da, ca in a.items():
        for db, cb in b.items():
            out[da + db] = out.get(da + db, Fraction(0)) + ca * cb
    out = _trim(out)
    if out and max(out) > MAX_DEGREE:
        raise Unsupported("degree_too_high", f"Degrees above {MAX_DEGREE} are not supported.")
    return out


def scale(a: Poly, k: Fraction) -> Poly:
    return _trim({d: c * k for d, c in a.items()})


def degree(a: Poly) -> int:
    return max(a) if a else -1


def const(a: Poly) -> Fraction | None:
    """The value if `a` is a constant polynomial (including zero), else None."""
    if not a:
        return Fraction(0)
    return a[0] if set(a) == {0} else None


def to_poly(e: Expr, var: str) -> Poly:
    if isinstance(e, Num):
        return _trim({0: e.value})
    if isinstance(e, Var):
        if e.name != var:
            raise Unsupported("multiple_variables", "Only one variable per equation is supported.")
        return {1: Fraction(1)}
    if isinstance(e, Neg):
        return neg(to_poly(e.arg, var))
    if isinstance(e, Add):
        return add(to_poly(e.left, var), to_poly(e.right, var))
    if isinstance(e, Mul):
        return mul(to_poly(e.left, var), to_poly(e.right, var))
    if isinstance(e, Div):
        denom = to_poly(e.right, var)
        k = const(denom)
        if k is None:
            raise Unsupported(
                "division_by_variable_expression",
                "Dividing by an expression containing the variable needs a non-zero condition; not supported.",
            )
        if k == 0:
            raise Unsupported("division_by_zero", "Division by zero.")
        return scale(to_poly(e.left, var), 1 / k)
    if isinstance(e, Pow):
        base = to_poly(e.base, var)
        out: Poly = {0: Fraction(1)}
        for _ in range(e.exp):
            out = mul(out, base)
        return out
    raise Unsupported("unsupported_node", f"Unsupported syntax: {type(e).__name__}.")


def equation_variable(*eqs: Equation) -> str:
    names: set[str] = set()
    for eq in eqs:
        names |= variables(eq)
    if len(names) > 1:
        raise Unsupported("multiple_variables", "Only one variable per equation is supported.")
    return next(iter(names)) if names else "x"


def equation_poly(eq: Equation, var: str) -> Poly:
    """lhs - rhs: the equation is `poly = 0`."""
    return sub(to_poly(eq.lhs, var), to_poly(eq.rhs, var))


def poly_text(p: Poly, var: str = "x") -> str:
    """Readable form such as `3x - 2` (display only)."""
    if not p:
        return "0"
    parts: list[str] = []
    for d in sorted(p, reverse=True):
        c = p[d]
        mag = abs(c)
        coef = str(mag.numerator) if mag.denominator == 1 else f"{mag.numerator}/{mag.denominator}"
        if d == 0:
            body = coef
        else:
            core = var if d == 1 else f"{var}^{d}"
            body = core if mag == 1 else f"{coef}{core}"
        sign = "-" if c < 0 else "+"
        parts.append((sign, body))  # type: ignore[arg-type]
    first_sign, first_body = parts[0]  # type: ignore[misc]
    text = ("-" if first_sign == "-" else "") + first_body
    for sign, body in parts[1:]:  # type: ignore[misc]
        text += f" {sign} {body}"
    return text


def pretty(p: Poly, var: str = "x") -> str:
    """As printed in a question: `x² - 5x + 6`."""
    return poly_text(p, var).replace("^2", "²").replace("^3", "³").replace("^4", "⁴")


def evaluate(p: Poly, x: Fraction | int) -> Fraction:
    return sum((c * Fraction(x) ** d for d, c in p.items()), Fraction(0))


def derivative(p: Poly) -> Poly:
    return {d - 1: c * d for d, c in p.items() if d}


def integral(p: Poly) -> Poly:
    """The antiderivative with constant 0."""
    if p and max(p) >= MAX_DEGREE:
        raise Unsupported("degree_too_high", f"Degrees above {MAX_DEGREE} are not supported.")
    return {d + 1: c / (d + 1) for d, c in p.items()}


def from_roots(*roots: Fraction | int, leading: Fraction | int = 1) -> Poly:
    """leading × (x - r1)(x - r2)..."""
    p: Poly = _trim({0: Fraction(leading)})
    for r in roots:
        p = mul(p, _trim({1: Fraction(1), 0: -Fraction(r)}))
    return p
