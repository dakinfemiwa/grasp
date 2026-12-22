"""Safe parser: student text -> AST. A hand-written recursive descent; nothing is evaluated.

Accepted: numbers (integers, decimals), single-letter variables, + - * / ^ ( ), '=', implicit
multiplication (`2x`, `3(x+2)`, `x(x+1)`, `(a)(b)`). Exponents are integer literals 0..4.
Anything else, including multi-letter words and any punctuation such as `:=` or `\\`, is rejected
as inert text with a ParseError; it is never interpreted.
"""

import re
from fractions import Fraction

from app.mathematics.syntax import Add, Div, Equation, Expr, Mul, Neg, Num, Pow, Var

MAX_LENGTH = 120
MAX_EXPONENT = 4

_SUBS = {"−": "-", "–": "-", "×": "*", "·": "*", "÷": "/", "²": "^2", "³": "^3", "⁴": "^4"}
_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([a-z]+)|(.))")


class ParseError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _tokenise(text: str) -> list[tuple[str, str]]:
    if len(text) > MAX_LENGTH:
        raise ParseError("too_long", f"Keep each line under {MAX_LENGTH} characters.")
    for old, new in _SUBS.items():
        text = text.replace(old, new)
    text = text.lower().strip()
    if not text:
        raise ParseError("empty", "Enter an equation.")
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if m is None:  # only trailing whitespace remains
            break
        pos = m.end()
        num, word, op = m.groups()
        if num is not None:
            tokens.append(("num", num))
        elif word is not None:
            if len(word) > 1:
                raise ParseError("unsupported_text", f"'{word}' is not supported. Use single-letter variables only.")
            tokens.append(("var", word))
        elif op in "+-*/^()=":
            tokens.append(("op", op))
        else:
            raise ParseError("unsupported_character", f"The character '{op}' is not supported.")
    return tokens


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]]) -> None:
        self.tokens = tokens
        self.i = 0

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def take(self) -> tuple[str, str]:
        tok = self.peek()
        if tok is None:
            raise ParseError("incomplete", "The expression ends unexpectedly.")
        self.i += 1
        return tok

    def at_op(self, *ops: str) -> bool:
        tok = self.peek()
        return tok is not None and tok[0] == "op" and tok[1] in ops

    def expect_op(self, op: str) -> None:
        tok = self.take()
        if tok != ("op", op):
            raise ParseError("unexpected_token", f"Expected '{op}' but found '{tok[1]}'.")

    def expr(self) -> Expr:
        node = self.term()
        while self.at_op("+", "-"):
            op = self.take()[1]
            right = self.term()
            node = Add(node, right if op == "+" else Neg(right))
        return node

    def starts_atom(self) -> bool:
        tok = self.peek()
        return tok is not None and (tok[0] == "var" or tok == ("op", "("))

    def term(self) -> Expr:
        node = self.unary()
        while True:
            if self.at_op("*", "/"):
                op = self.take()[1]
                right = self.unary()
                node = Mul(node, right) if op == "*" else Div(node, right)
            elif self.starts_atom():  # implicit multiplication: 2x, 3(x+1), (a)(b)
                node = Mul(node, self.power())
            elif self.peek() is not None and self.peek()[0] == "num":
                raise ParseError("adjacent_numbers", "Two numbers next to each other: add an operator.")
            else:
                return node

    def unary(self) -> Expr:
        if self.at_op("-"):
            self.take()
            return Neg(self.unary())
        if self.at_op("+"):
            self.take()
            return self.unary()
        return self.power()

    def power(self) -> Expr:
        base = self.atom()
        if self.at_op("^"):
            self.take()
            sign = 1
            if self.at_op("-"):
                self.take()
                sign = -1
            tok = self.take()
            if tok[0] != "num" or "." in tok[1]:
                raise ParseError("bad_exponent", "Exponents must be whole numbers.")
            exp = sign * int(tok[1])
            if not 0 <= exp <= MAX_EXPONENT:
                raise ParseError("bad_exponent", f"Exponents must be between 0 and {MAX_EXPONENT}.")
            if self.at_op("^"):
                raise ParseError("bad_exponent", "Stacked powers are not supported.")
            return Pow(base, exp)
        return base

    def atom(self) -> Expr:
        kind, value = self.take()
        if kind == "num":
            return Num(Fraction(value))
        if kind == "var":
            return Var(value)
        if (kind, value) == ("op", "("):
            node = self.expr()
            self.expect_op(")")
            return node
        raise ParseError("unexpected_token", f"Unexpected '{value}'.")


def parse_expression(text: str) -> Expr:
    parser = _Parser(_tokenise(text))
    node = parser.expr()
    if parser.peek() is not None:
        raise ParseError("unexpected_token", f"Unexpected '{parser.peek()[1]}'.")  # type: ignore[index]
    return node


def parse_equation(text: str) -> Equation:
    tokens = _tokenise(text)
    if sum(1 for t in tokens if t == ("op", "=")) != 1:
        raise ParseError("not_an_equation", "Enter an equation with exactly one '=' sign.")
    cut = tokens.index(("op", "="))
    sides = []
    for part in (tokens[:cut], tokens[cut + 1 :]):
        if not part:
            raise ParseError("incomplete", "Both sides of the equation need something.")
        parser = _Parser(part)
        node = parser.expr()
        if parser.peek() is not None:
            raise ParseError("unexpected_token", f"Unexpected '{parser.peek()[1]}'.")  # type: ignore[index]
        sides.append(node)
    return Equation(sides[0], sides[1])
