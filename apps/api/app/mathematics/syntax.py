"""Structured, whitelisted mathematical syntax tree (exact rationals, no eval).

Subtraction is `Add(a, Neg(b))`. Surface text is kept separately by callers: two expressions with
the same meaning can be different strategy choices (expanded vs factorised), so the tree is not
normalised here.
"""

from dataclasses import dataclass, field
from fractions import Fraction

SCHEMA_VERSION = 1


class Expr:
    """Base class of expression nodes."""


@dataclass(frozen=True)
class Num(Expr):
    value: Fraction


@dataclass(frozen=True)
class Var(Expr):
    name: str


@dataclass(frozen=True)
class Neg(Expr):
    arg: Expr


@dataclass(frozen=True)
class Add(Expr):
    left: Expr
    right: Expr


@dataclass(frozen=True)
class Mul(Expr):
    left: Expr
    right: Expr


@dataclass(frozen=True)
class Div(Expr):
    left: Expr
    right: Expr


@dataclass(frozen=True)
class Pow(Expr):
    base: Expr
    exp: int


@dataclass(frozen=True)
class Equation:
    lhs: Expr
    rhs: Expr


def to_text(e: Expr | Equation) -> str:
    """Deterministic, fully bracketed serialisation. Used for hashing and cache keys, not display."""
    if isinstance(e, Equation):
        return f"{to_text(e.lhs)}={to_text(e.rhs)}"
    if isinstance(e, Num):
        v = e.value
        return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"
    if isinstance(e, Var):
        return e.name
    if isinstance(e, Neg):
        return f"neg({to_text(e.arg)})"
    if isinstance(e, Add):
        return f"add({to_text(e.left)},{to_text(e.right)})"
    if isinstance(e, Mul):
        return f"mul({to_text(e.left)},{to_text(e.right)})"
    if isinstance(e, Div):
        return f"div({to_text(e.left)},{to_text(e.right)})"
    if isinstance(e, Pow):
        return f"pow({to_text(e.base)},{e.exp})"
    raise TypeError(f"unsupported node {type(e).__name__}")


def variables(e: Expr | Equation) -> set[str]:
    if isinstance(e, Equation):
        return variables(e.lhs) | variables(e.rhs)
    if isinstance(e, Var):
        return {e.name}
    if isinstance(e, Num):
        return set()
    if isinstance(e, Neg):
        return variables(e.arg)
    if isinstance(e, Pow):
        return variables(e.base)
    if isinstance(e, (Add, Mul, Div)):
        return variables(e.left) | variables(e.right)
    raise TypeError(f"unsupported node {type(e).__name__}")


def bracket_count(e: Expr) -> int:
    """Number of products/quotients that still have a sum as an operand (unexpanded brackets)."""
    if isinstance(e, (Num, Var)):
        return 0
    if isinstance(e, Neg):
        return bracket_count(e.arg)
    if isinstance(e, Pow):
        return bracket_count(e.base) + (1 if isinstance(e.base, Add) else 0)
    if isinstance(e, (Add, Mul, Div)):
        own = 0
        if isinstance(e, Mul) and (isinstance(e.left, Add) or isinstance(e.right, Add)):
            own = 1
        return own + bracket_count(e.left) + bracket_count(e.right)
    raise TypeError(f"unsupported node {type(e).__name__}")


@dataclass(frozen=True)
class MathState:
    """What a verifier needs: the statement, the variable domain and explicit assumptions."""

    statement: Equation
    domain: str = "real"
    assumptions: tuple[str, ...] = field(default_factory=tuple)
    schema_version: int = SCHEMA_VERSION

    def canonical(self) -> str:
        return f"v{self.schema_version}|{self.domain}|{'&'.join(self.assumptions)}|{to_text(self.statement)}"
