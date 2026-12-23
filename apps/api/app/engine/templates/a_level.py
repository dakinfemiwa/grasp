"""A Level practice templates. spec_refs cite Pearson Edexcel A level Mathematics (9MA0) content numbers."""

import math
import random

from pydantic import Field

from app.catalogue import Domain
from app.engine.base import Bounds, FieldKind
from app.engine.registry import register
from app.engine.steps import NoSlots, Params, Part, StepTemplate, signed, term


class CubicParams(Params):
    a: int = Field(ge=1, le=5)
    b: int = Field(ge=-6, le=6)
    c: int = Field(ge=-9, le=9)
    at: int = Field(ge=-3, le=4)


@register
class Differentiate(StepTemplate):
    id = "AL-DIFFERENTIATE"
    version = 1
    title = "Differentiate a polynomial"
    domain = Domain.CALCULUS
    spec_refs = ("7.2", "7.3")
    default_scenario = "SCN-PRACTICE-DIFFERENTIATE"
    params_model = CubicParams
    parts = (
        Part("derivative", "CAL-01", "Differentiate", "dy/dx", FieldKind.EXPRESSION,
             "Multiply by the power, then reduce the power by one.", help="e.g. 6x^2 - 4x + 1"),
        Part("gradient", "CAL-02", "Find the gradient", "Gradient at the given point", FieldKind.NUMBER,
             "Substitute the x-value into dy/dx."),
    )

    def render_prompt(self, p: CubicParams, s: NoSlots) -> str:
        curve = f"{term(p.a, 'x³', True)}{term(p.b, 'x²')}{term(p.c, 'x')}"
        return f"A curve has equation y = {curve}. Find dy/dx and the gradient of the curve where x = {p.at}."

    def answers(self, p: CubicParams) -> dict:
        derivative = f"{3 * p.a}x^2{term(2 * p.b, 'x')}{term(p.c, '')}"
        return {"derivative": derivative, "gradient": 3 * p.a * p.at**2 + 2 * p.b * p.at + p.c}

    def explain(self, p: CubicParams) -> dict[str, str]:
        answer = self.answers(p)
        return {
            "derivative": f"Differentiating term by term, dy/dx = {answer['derivative']}.",
            "gradient": f"At x = {p.at}, dy/dx = {answer['gradient']}.",
        }

    def difficulty(self, p: CubicParams) -> int:
        return 2


class IntegralParams(Params):
    a: int = Field(ge=1, le=4)
    b: int = Field(ge=-5, le=5)
    c: int = Field(ge=-9, le=9)
    upper: int = Field(ge=2, le=4)


@register
class Integrate(StepTemplate):
    id = "AL-INTEGRATE"
    version = 1
    title = "Integrate a polynomial"
    domain = Domain.CALCULUS
    spec_refs = ("8.2", "8.3")
    default_scenario = "SCN-PRACTICE-INTEGRATE"
    params_model = IntegralParams
    parts = (
        Part("integral", "CAL-03", "Integrate", "Indefinite integral", FieldKind.EXPRESSION,
             "Raise each power by one and divide by the new power.", help="End with + c", constant=True),
        Part("area", "CAL-04", "Evaluate between the limits", "Value of the definite integral", FieldKind.NUMBER,
             "Substitute the upper limit, then subtract the value at the lower limit."),
    )

    def _integrand(self, p: IntegralParams) -> str:
        return f"{3 * p.a}x²{term(2 * p.b, 'x')}{term(p.c, '')}"

    def render_prompt(self, p: IntegralParams, s: NoSlots) -> str:
        f = self._integrand(p)
        return f"Find the indefinite integral of {f}, then its definite integral from x = 1 to x = {p.upper}."

    def answers(self, p: IntegralParams) -> dict:
        big = lambda x: p.a * x**3 + p.b * x**2 + p.c * x  # noqa: E731
        integral = f"{term(p.a, 'x^3', True)}{term(p.b, 'x^2')}{term(p.c, 'x')} + c"
        return {"integral": integral, "area": big(p.upper) - big(1)}

    def explain(self, p: IntegralParams) -> dict[str, str]:
        answer = self.answers(p)
        return {
            "integral": f"∫({self._integrand(p)}) dx = {answer['integral']}.",
            "area": f"Evaluating at {p.upper} and at 1 and subtracting gives {answer['area']}.",
        }

    def difficulty(self, p: IntegralParams) -> int:
        return 3


class LogParams(Params):
    base: int = Field(ge=2, le=5)
    power: int = Field(ge=2, le=4)
    target: int = Field(ge=6, le=200)


@register
class ExponentialsAndLogs(StepTemplate):
    id = "AL-LOGS"
    version = 1
    title = "Logarithms and exponential equations"
    domain = Domain.EXPONENTIAL
    spec_refs = ("6.3", "6.5")
    default_scenario = "SCN-PRACTICE-LOGS"
    params_model = LogParams
    parts = (
        Part("log_value", "EXP-01", "Evaluate the logarithm", "Value of the logarithm", FieldKind.NUMBER,
             "Ask which power of the base gives the number."),
        Part("x", "EXP-02", "Solve with logarithms", "x, to 3 significant figures", FieldKind.NUMBER,
             "Take logs of both sides, so x = log(number) ÷ log(base).", tolerance=0.005),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> LogParams:
        base = rng.randint(*bounds["base"])
        power = rng.randint(*bounds["power"])
        # Not an exact power of the base, so the second part really needs logarithms.
        targets = [n for n in range(bounds["target"][0], bounds["target"][1] + 1)
                   if abs(math.log(n, base) - round(math.log(n, base))) > 0.02]
        return LogParams(base=base, power=power, target=rng.choice(targets))

    def render_prompt(self, p: LogParams, s: NoSlots) -> str:
        return (
            f"Find the value of log base {p.base} of {p.base ** p.power}. "
            f"Then solve {p.base}^x = {p.target}, giving x to 3 significant figures."
        )

    def answers(self, p: LogParams) -> dict:
        return {"log_value": p.power, "x": float(f"{math.log(p.target) / math.log(p.base):.3g}")}

    def explain(self, p: LogParams) -> dict[str, str]:
        return {
            "log_value": f"{p.base}^{p.power} = {p.base ** p.power}, so the logarithm is {p.power}.",
            "x": f"x = log {p.target} ÷ log {p.base} = {self.answers(p)['x']}.",
        }

    def difficulty(self, p: LogParams) -> int:
        return 3


class SequenceParams(Params):
    first: int = Field(ge=-10, le=20)
    difference: int = Field(ge=2, le=9)
    index: int = Field(ge=15, le=40)


@register
class ArithmeticSequence(StepTemplate):
    id = "AL-ARITHMETIC"
    version = 1
    title = "Arithmetic sequences and series"
    domain = Domain.SERIES
    spec_refs = ("4.4",)
    default_scenario = "SCN-PRACTICE-ARITHMETIC"
    params_model = SequenceParams
    parts = (
        Part("nth", "SEQ-01", "Find the nth term", "nth term", FieldKind.EXPRESSION,
             "Start from a + (n - 1)d.", help="In terms of n, e.g. 3n + 2", variable="n"),
        Part("term", "SEQ-01", "Use the nth term", "The requested term", FieldKind.NUMBER,
             "Substitute the term number for n."),
        Part("total", "SEQ-02", "Sum the series", "Sum up to and including that term", FieldKind.NUMBER,
             "Use n/2 × (first term + last term)."),
    )

    def render_prompt(self, p: SequenceParams, s: NoSlots) -> str:
        terms = ", ".join(str(p.first + i * p.difference) for i in range(4))
        return (
            f"An arithmetic sequence begins {terms}. Find the nth term, term number {p.index}, "
            f"and the sum of the first {p.index} terms."
        )

    def answers(self, p: SequenceParams) -> dict:
        last = p.first + (p.index - 1) * p.difference
        offset = p.first - p.difference
        nth = f"{p.difference}n" + (f" {signed(offset)}" if offset else "")
        return {"nth": nth, "term": last, "total": p.index * (p.first + last) / 2}

    def explain(self, p: SequenceParams) -> dict[str, str]:
        answer = self.answers(p)
        return {
            "nth": f"a = {p.first} and d = {p.difference}, so the nth term is {answer['nth']}.",
            "term": f"Term {p.index} is {answer['term']}.",
            "total": f"{p.index}/2 × ({p.first} + {answer['term']}) = {answer['total']:g}.",
        }

    def difficulty(self, p: SequenceParams) -> int:
        return 3
