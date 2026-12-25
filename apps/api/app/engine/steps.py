"""A template made of independent answer boxes: one box is one marked step.

A subclass declares its `parts`, how to sample values, and the expected value and explanation of each part.
The response model, fields, hints, criteria and marking follow from that. Steps are marked separately, with no
follow-through between them.
"""

import math
import random
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field, create_model

from app.engine.base import (
    Bounds,
    FieldKind,
    Hint,
    MarkedStep,
    MarkingCriterion,
    QuestionTemplate,
    ResponseField,
    WorkedStep,
)
from app.engine.expr import ExpressionError, compile_equation, compile_expression, equivalent, proportional
from app.models.enums import StepOutcome


@dataclass(frozen=True)
class Part:
    name: str
    objective: str
    title: str  # heading of the worked-solution step
    label: str
    kind: FieldKind
    hint: str
    help: str = ""
    tolerance: float = 1e-6
    variable: str = "x"
    form: str = ""  # expressions only: a regex the answer (spaces removed) must also match
    form_feedback: str = ""
    accepts: Callable[[str], bool] | None = None  # like `form`, for shapes a regex cannot describe
    options: tuple[str, ...] = ()  # choices only
    constant: bool = False  # expressions only: the answer must end "+ c"


class NoSlots(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Params(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


def signed(n: int) -> str:
    return f"+ {n}" if n >= 0 else f"- {-n}"


def term(coefficient: int, symbol: str, first: bool = False) -> str:
    """One term of a written expression: term(-1, "x") -> "- x"; a zero term is omitted."""
    if coefficient == 0:
        return ""
    size = "" if abs(coefficient) == 1 and symbol else str(abs(coefficient))
    if first:
        return f"{'-' if coefficient < 0 else ''}{size}{symbol}"
    return f" {'-' if coefficient < 0 else '+'} {size}{symbol}"


_TYPES: dict[FieldKind, Any] = {
    FieldKind.NUMBER: (float | None, None),
    FieldKind.NUMBER_LIST: (list[float] | None, Field(default=None, max_length=4)),
    FieldKind.EXPRESSION: (str | None, Field(default=None, max_length=120)),
    FieldKind.EQUATION: (str | None, Field(default=None, max_length=120)),
    FieldKind.CHOICE: (str | None, Field(default=None, max_length=120)),
}


class StepTemplate(QuestionTemplate[Any, NoSlots, Any]):
    parts: ClassVar[tuple[Part, ...]]
    slots_model = NoSlots

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if not hasattr(cls, "parts"):  # an intermediate base class
            return
        cls.response_model = create_model(
            f"{cls.__name__}Response",
            __config__=ConfigDict(extra="forbid", allow_inf_nan=False),
            **{p.name: _TYPES[p.kind] for p in cls.parts},
        )
        cls.response_fields = tuple(ResponseField(p.name, p.label, p.kind, help=p.help, options=p.options) for p in cls.parts)
        cls.hints = tuple(Hint(p.name, p.objective, p.hint) for p in cls.parts)
        cls.marking_criteria = tuple(MarkingCriterion(p.name, p.objective, p.title) for p in cls.parts)
        cls.primary_objective = cls.parts[0].objective
        cls.secondary_objectives = tuple(dict.fromkeys(p.objective for p in cls.parts[1:] if p.objective != cls.parts[0].objective))

    def sample(self, rng: random.Random, bounds: Bounds) -> Any:
        return self.params_model(**{name: rng.randint(*bounds[name]) for name in bounds})

    def answers(self, p: Any) -> dict[str, Any]:
        """Expected value per part: a number, a list of numbers, or an expression string."""
        raise NotImplementedError

    def explain(self, p: Any) -> dict[str, str]:
        raise NotImplementedError

    def expected_answer(self, p: Any, s: NoSlots) -> Any:
        return self.response_model(**self.answers(p))

    def worked_solution(self, p: Any, s: NoSlots) -> list[WorkedStep]:
        text = self.explain(p)
        return [WorkedStep(part.objective, part.title, text[part.name]) for part in self.parts]

    def _judge(self, part: Part, expected: Any, given: Any) -> tuple[bool, str]:
        wrong = f"Not quite. {part.hint}"
        if part.kind is FieldKind.NUMBER:
            return math.isclose(given, expected, abs_tol=part.tolerance), wrong
        if part.kind is FieldKind.NUMBER_LIST:
            ok = len(given) == len(expected) and all(
                math.isclose(g, e, abs_tol=part.tolerance) for g, e in zip(sorted(given), sorted(expected), strict=True)
            )
            return ok, wrong
        if part.kind is FieldKind.CHOICE:
            return given == expected, wrong
        if part.kind is FieldKind.EQUATION:  # any rearrangement or multiple of the expected equation
            try:
                left, right = compile_equation(given, part.variable)
            except ExpressionError as exc:
                return False, str(exc)
            left0, right0 = compile_equation(expected, part.variable)
            return proportional(lambda v: left(v) - right(v), lambda v: left0(v) - right0(v)), wrong
        written = given.replace(" ", "").replace("−", "-")
        if part.constant:
            stripped = re.sub(r"\+[cC]$", "", written)
            if stripped == written:
                return False, "Don't forget the constant of integration: end with + c."
            written = stripped
        try:
            same = equivalent(
                compile_expression(written, part.variable), compile_expression(expected.removesuffix(" + c"), part.variable)
            )
        except ExpressionError as exc:
            return False, str(exc)
        if same and part.form and not re.fullmatch(part.form, written):
            return False, part.form_feedback
        if same and part.accepts and not part.accepts(written):
            return False, part.form_feedback
        return same, wrong

    def mark(self, p: Any, s: NoSlots, r: Any) -> list[MarkedStep]:
        expected = self.answers(p)
        steps = []
        for part in self.parts:
            given = getattr(r, part.name)
            if given is None or given == "" or given == []:
                steps.append(MarkedStep(part.name, part.objective, StepOutcome.MISSING, "No answer given."))
                continue
            ok, feedback = self._judge(part, expected[part.name], given)
            outcome = StepOutcome.CORRECT if ok else StepOutcome.INCORRECT
            steps.append(MarkedStep(part.name, part.objective, outcome, "Correct." if ok else feedback))
        return steps
