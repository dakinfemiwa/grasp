"""Cheapest route first: what the student picked, then their words. Otherwise unknown.

The classifier is deliberately absent: it is evaluated offline only (app/interpretation/benchmark.py).
"""

from dataclasses import dataclass

from app.interpretation import grammar
from app.mathematics.rules import ADD_BOTH, DIVIDE_BOTH, MULTIPLY_BOTH, SUBTRACT_BOTH, Candidate, parse_claimed_reason

PATTERNS_VERSION = "patterns-1"
NEEDS_ARGUMENT = (ADD_BOTH, SUBTRACT_BOTH, MULTIPLY_BOTH, DIVIDE_BOTH)


class InvalidOperation(ValueError):
    pass


@dataclass(frozen=True)
class Claimed:
    candidate: Candidate | None
    source: str  # explicit | parser
    version: str


def explicit(rule_id: str, argument: str | None) -> Claimed:
    """A choice from the operation list. The argument goes through the same safe parser as workings."""
    value = None
    if argument and argument.strip():
        if rule_id not in NEEDS_ARGUMENT:
            raise InvalidOperation("That operation does not take a number.")
        value = grammar._canonical(argument.strip().lower())
        if value is None:
            raise InvalidOperation("Enter a number or a simple term such as 2x.")
    return Claimed(Candidate(rule_id, value), "explicit", "explicit-1")


def from_text(text: str | None, candidates: list[Candidate], interpreter: str) -> Claimed:
    if interpreter == "grammar":
        return Claimed(grammar.interpret(text, candidates), "parser", grammar.GRAMMAR_VERSION)
    return Claimed(parse_claimed_reason(text), "parser", PATTERNS_VERSION)
