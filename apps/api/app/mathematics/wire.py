"""Strict JSON form of an equation AST: the only thing that crosses to the Lean service.

Deserialisation validates everything (node whitelist, depth, size, integer bounds, variable names),
so a hostile payload can at worst be rejected; it can never become program text.
"""

from fractions import Fraction

from app.mathematics.syntax import Add, Div, Equation, Expr, Mul, Neg, Num, Pow, Var

MAX_DEPTH = 40
MAX_NODES = 400
MAX_INT = 10**12
MAX_POWER = 4


class WireError(ValueError):
    pass


def expr_to_wire(e: Expr) -> dict:
    if isinstance(e, Num):
        return {"t": "num", "n": e.value.numerator, "d": e.value.denominator}
    if isinstance(e, Var):
        return {"t": "var", "name": e.name}
    if isinstance(e, Neg):
        return {"t": "neg", "arg": expr_to_wire(e.arg)}
    if isinstance(e, Pow):
        return {"t": "pow", "base": expr_to_wire(e.base), "exp": e.exp}
    if isinstance(e, (Add, Mul, Div)):
        kind = {Add: "add", Mul: "mul", Div: "div"}[type(e)]
        return {"t": kind, "l": expr_to_wire(e.left), "r": expr_to_wire(e.right)}
    raise WireError(f"unsupported node {type(e).__name__}")


def equation_to_wire(eq: Equation) -> dict:
    return {"lhs": expr_to_wire(eq.lhs), "rhs": expr_to_wire(eq.rhs)}


def _int(value: object, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or abs(value) > MAX_INT:
        raise WireError(f"{what} must be an integer with absolute value at most {MAX_INT}")
    return value


def expr_from_wire(data: object, _depth: int = 0, _count: list[int] | None = None) -> Expr:
    count = _count if _count is not None else [0]
    count[0] += 1
    if count[0] > MAX_NODES:
        raise WireError("expression is too large")
    if _depth > MAX_DEPTH:
        raise WireError("expression is nested too deeply")
    if not isinstance(data, dict) or not isinstance(data.get("t"), str):
        raise WireError("malformed node")
    kind = data["t"]

    def sub(key: str) -> Expr:
        return expr_from_wire(data.get(key), _depth + 1, count)

    if kind == "num":
        n, d = _int(data.get("n"), "numerator"), _int(data.get("d"), "denominator")
        if d <= 0:
            raise WireError("denominator must be positive")
        return Num(Fraction(n, d))
    if kind == "var":
        name = data.get("name")
        if not (isinstance(name, str) and len(name) == 1 and "a" <= name <= "z"):
            raise WireError("variable must be one lowercase ASCII letter")
        return Var(name)
    if kind == "neg":
        return Neg(sub("arg"))
    if kind == "pow":
        exp = _int(data.get("exp"), "exponent")
        if not 0 <= exp <= MAX_POWER:
            raise WireError("exponent out of range")
        return Pow(sub("base"), exp)
    if kind in ("add", "mul", "div"):
        left, right = sub("l"), sub("r")
        return {"add": Add, "mul": Mul, "div": Div}[kind](left, right)
    raise WireError(f"unknown node type {kind!r}")


def equation_from_wire(data: object) -> Equation:
    if not isinstance(data, dict):
        raise WireError("malformed equation")
    count = [0]
    return Equation(expr_from_wire(data.get("lhs"), 0, count), expr_from_wire(data.get("rhs"), 0, count))
