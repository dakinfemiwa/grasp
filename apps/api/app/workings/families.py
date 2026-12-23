"""How each question family turns a student's line into statements for matching and verification.

kind "equation": every line is an equation; validity = same solutions as the previous line / the original.
kind "expand":   every line is an expression; validity = identical as a polynomial (an identity), checked by
                 asking whether `reference = line` holds for ALL x, using the same exact verifier.
For interpretation (rule matching) an expression line E is represented as the statement `E = E`, so the
existing matcher recognises expansion and simplification without any new rules.
"""

from app.mathematics.parse import parse_equation, parse_expression
from app.mathematics.rules import EXPAND, SIMPLIFY, Candidate, propose
from app.mathematics.syntax import Equation, Expr, Neg, Num, Var, bracket_count, to_text, variables

KIND_EQUATION = "equation"
KIND_EXPAND = "expand"


def kind_of(family_id: str) -> str:
    return KIND_EXPAND if family_id.startswith("ALG-EXPAND") else KIND_EQUATION


def parse_statement(kind: str, text: str) -> Equation:
    """The line as a statement for rule matching. Raises ParseError for unreadable input."""
    if kind == KIND_EXPAND:
        e = parse_expression(text)
        return Equation(e, e)
    return parse_equation(text)


def candidates(kind: str, before: Equation, after: Equation) -> list[Candidate]:
    """Operations the line demonstrates. An expression has no "both sides", so only rewrites apply to it."""
    found = propose(before, after)
    if kind == KIND_EXPAND:
        return [c for c in found if c.rule_id in (EXPAND, SIMPLIFY)]
    return found


def verification_pair(kind: str, reference_text: str, line_text: str) -> tuple[Equation, Equation]:
    """(before, after) to hand to a verifier for the claim 'line keeps the reference's meaning'."""
    if kind == KIND_EXPAND:
        ref, line = parse_expression(reference_text), parse_expression(line_text)
        return Equation(ref, ref), Equation(ref, line)  # all x  vs  {x : ref(x) = line(x)}
    return parse_equation(reference_text), parse_equation(line_text)


def _is_constant(e: Expr) -> bool:
    return isinstance(e, Num) or (isinstance(e, Neg) and _is_constant(e.arg))


def is_goal(kind: str, statement: Equation) -> bool:
    """Is this line a finished answer (before checking it is consistent with the original)?"""
    if kind == KIND_EXPAND:
        if not variables(statement.lhs):  # "work out 4(2 + 3)" is finished only as a single number
            return _is_constant(statement.lhs)
        return bracket_count(statement.lhs) == 0
    return (isinstance(statement.lhs, Var) and _is_constant(statement.rhs)) or (
        _is_constant(statement.lhs) and isinstance(statement.rhs, Var)
    )


def canonical_line(kind: str, statement: Equation) -> str:
    return to_text(statement.lhs) if kind == KIND_EXPAND else to_text(statement)
