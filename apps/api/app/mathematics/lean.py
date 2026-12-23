"""Lean 4 statement generation from a validated AST. Lean text is ONLY ever produced here, from nodes.

Soundness guard: Lean's division is total (x / 0 = 0), so a statement with a non-constant
denominator could be provable in Lean but false mathematically. Such statements are refused
(`unsupported_for_lean`), which surfaces as UNVERIFIED, never as a false VERIFIED.
"""

from app.mathematics.syntax import Add, Div, Equation, Expr, Mul, Neg, Num, Pow, Var, variables

THEOREM = "grasp_step"


class UnsupportedForLean(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _expr(e: Expr) -> str:
    if isinstance(e, Num):
        v = e.value
        if v.denominator == 1:
            return f"({v.numerator} : ℝ)"
        return f"(({v.numerator} : ℝ) / {v.denominator})"
    if isinstance(e, Var):
        return f"v_{e.name}"
    if isinstance(e, Neg):
        return f"(-{_expr(e.arg)})"
    if isinstance(e, Add):
        return f"({_expr(e.left)} + {_expr(e.right)})"
    if isinstance(e, Mul):
        return f"({_expr(e.left)} * {_expr(e.right)})"
    if isinstance(e, Div):
        if not (isinstance(e.right, Num) and e.right.value != 0):
            raise UnsupportedForLean("division_by_non_constant")
        return f"({_expr(e.left)} / {_expr(e.right)})"
    if isinstance(e, Pow):
        return f"({_expr(e.base)} ^ {e.exp})"
    raise UnsupportedForLean("unsupported_node")


def _eq(eq: Equation) -> str:
    return f"({_expr(eq.lhs)} = {_expr(eq.rhs)})"


def lean_statement(before: Equation, after: Equation, claim: str) -> str:
    """A complete theorem with its proof. `claim` is 'equivalent' or 'implies'."""
    names = sorted(variables(before) | variables(after))
    binders = " ".join(f"(v_{n} : ℝ)" for n in names)
    binders = f" {binders}" if binders else ""
    if claim == "equivalent":
        goal = f"{_eq(before)} ↔ {_eq(after)}"
        proof = "constructor <;> intro h <;> first | linarith | nlinarith [h]"
    elif claim == "implies":
        goal = f"{_eq(before)} → {_eq(after)}"
        proof = "intro h; first | linarith | nlinarith [h]"
    else:
        raise UnsupportedForLean("unsupported_claim")
    return f"theorem {THEOREM}{binders} : {goal} := by\n  {proof}\n"
