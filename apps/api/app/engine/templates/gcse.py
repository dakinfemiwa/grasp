"""GCSE practice templates. spec_refs cite Pearson Edexcel GCSE Mathematics (1MA1) content numbers."""

import math
import random
from dataclasses import replace

from pydantic import Field

from app.catalogue import Domain
from app.engine.base import Bounds, Constraint, FieldKind
from app.engine.registry import register
from app.engine.steps import NoSlots, Params, Part, StepTemplate, signed, term
from app.mathematics.forms import is_product_of_two_brackets


class PercentParams(Params):
    price: int = Field(ge=2, le=40)  # in units of £20
    rate: int = Field(ge=1, le=8)  # in units of 5%
    sale: int = Field(ge=1, le=10)  # in units of 5%


@register
class PercentageChange(StepTemplate):
    id = "GCSE-PERCENT"
    version = 1
    title = "Percentage change and original value"
    domain = Domain.NUMBER
    spec_refs = ("R9",)
    default_scenario = "SCN-PRACTICE-PERCENT"
    params_model = PercentParams
    parts = (
        Part("multiplier", "NUM-01", "Find the multiplier", "Multiplier for the increase", FieldKind.NUMBER,
             "An increase of r% multiplies by 1 + r/100.", help="e.g. 1.2"),
        Part("new_price", "NUM-01", "Apply the increase", "New price (£)", FieldKind.NUMBER,
             "Multiply the old price by the multiplier.", tolerance=0.005),
        Part("original", "NUM-02", "Work back to the original", "Original price of the second item (£)", FieldKind.NUMBER,
             "The sale price is a percentage of the original, so divide by the multiplier.", tolerance=0.005),
    )

    def _values(self, p: PercentParams) -> tuple[int, int, int, float]:
        price, rate, sale = 20 * p.price, 5 * p.rate, 5 * p.sale
        return price, rate, sale, price * (100 - sale) / 100

    def render_prompt(self, p: PercentParams, s: NoSlots) -> str:
        price, rate, sale, reduced = self._values(p)
        return (
            f"A bike costs £{price} and its price goes up by {rate}%. "
            f"Separately, a tablet costs £{reduced:g} after a {sale}% reduction. "
            "Find the multiplier and new price of the bike, and the original price of the tablet."
        )

    def answers(self, p: PercentParams) -> dict:
        price, rate, _, _ = self._values(p)
        return {"multiplier": (100 + rate) / 100, "new_price": price * (100 + rate) / 100, "original": price}

    def explain(self, p: PercentParams) -> dict[str, str]:
        price, rate, sale, reduced = self._values(p)
        m = (100 + rate) / 100
        return {
            "multiplier": f"100% + {rate}% = {100 + rate}%, so the multiplier is {m:g}.",
            "new_price": f"{price} × {m:g} = £{price * m:g}.",
            "original": f"£{reduced:g} is {100 - sale}% of the original, so it was {reduced:g} ÷ {(100 - sale) / 100:g} = £{price}.",
        }

    def difficulty(self, p: PercentParams) -> int:
        return 2


class PercentParamsV2(PercentParams):
    tablet: int = Field(ge=2, le=40)  # in units of £20


@register
class PercentageChangeV2(PercentageChange):
    """v1 always gave the tablet the bike's price, so the prompt stated the last answer."""

    version = 2
    params_model = PercentParamsV2
    constraints = (
        Constraint(
            "answers_not_printed",
            "no price the student must find may appear in the question",
            lambda p: not {20 * p.price * (100 + 5 * p.rate) / 100, 20 * p.tablet}
            & {20 * p.price, 5 * p.rate, 5 * p.sale, p.tablet * (20 - p.sale)},
        ),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> PercentParamsV2:
        price, rate, sale = (rng.randint(*bounds[name]) for name in ("price", "rate", "sale"))
        tablet = rng.choice([t for t in range(bounds["tablet"][0], bounds["tablet"][1] + 1) if t != price])
        return PercentParamsV2(price=price, rate=rate, sale=sale, tablet=tablet)

    def render_prompt(self, p: PercentParamsV2, s: NoSlots) -> str:
        return (
            f"A bike costs £{20 * p.price} and its price goes up by {5 * p.rate}%. "
            f"Separately, a tablet costs £{p.tablet * (20 - p.sale)} after a {5 * p.sale}% reduction. "
            "Find the multiplier and new price of the bike, and the original price of the tablet."
        )

    def answers(self, p: PercentParamsV2) -> dict:
        return {**super().answers(p), "original": 20 * p.tablet}

    def explain(self, p: PercentParamsV2) -> dict[str, str]:
        kept, reduced = 100 - 5 * p.sale, p.tablet * (20 - p.sale)
        return {
            **super().explain(p),
            "original": f"£{reduced} is {kept}% of the original, so it was {reduced} ÷ {kept / 100:g} = £{20 * p.tablet}.",
        }


class FactoriseParams(Params):
    first: int = Field(ge=-9, le=9)
    second: int = Field(ge=-9, le=9)


@register
class FactoriseQuadratic(StepTemplate):
    id = "GCSE-FACTORISE"
    version = 1
    title = "Factorise and solve a quadratic"
    domain = Domain.ALGEBRA
    spec_refs = ("A4", "A18")
    default_scenario = "SCN-PRACTICE-FACTORISE"
    params_model = FactoriseParams
    parts = (
        Part("factorised", "ALG-01", "Factorise", "Factorised form", FieldKind.EXPRESSION,
             "Find two numbers that multiply to the constant and add to the coefficient of x.",
             help="e.g. (x + 2)(x - 5)", form=r"\(x[+-]\d+\)\*?\(x[+-]\d+\)",
             form_feedback="That is equal, but write it as two brackets multiplied together."),
        Part("solutions", "ALG-02", "Solve", "Solutions when it equals 0", FieldKind.NUMBER_LIST,
             "A product is zero when one of its brackets is zero.", help="Both values, separated by a comma"),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> FactoriseParams:
        values = [v for v in range(bounds["first"][0], bounds["first"][1] + 1) if v]
        first, second = rng.sample(values, 2)
        return FactoriseParams(first=first, second=second)

    def _quadratic(self, p: FactoriseParams) -> str:
        return f"x²{term(p.first + p.second, 'x')}{term(p.first * p.second, '')}"

    def render_prompt(self, p: FactoriseParams, s: NoSlots) -> str:
        return f"Factorise {self._quadratic(p)}, then solve {self._quadratic(p)} = 0."

    def answers(self, p: FactoriseParams) -> dict:
        return {"factorised": f"(x {signed(p.first)})(x {signed(p.second)})", "solutions": [-p.first, -p.second]}

    def explain(self, p: FactoriseParams) -> dict[str, str]:
        factorised = self.answers(p)["factorised"]
        return {
            "factorised": f"{p.first} × {p.second} = {p.first * p.second} and {p.first} + {p.second} = "
            f"{p.first + p.second}, so {self._quadratic(p)} = {factorised}.",
            "solutions": f"{factorised} = 0 gives x = {-p.first} or x = {-p.second}.",
        }

    def difficulty(self, p: FactoriseParams) -> int:
        return 2 if p.first > 0 and p.second > 0 else 3


@register
class FactoriseQuadraticV2(FactoriseQuadratic):
    """v1 marked correct factorisations such as (1 + x)(3 + x) wrong because of how they were written."""

    version = 2
    parts = (
        replace(FactoriseQuadratic.parts[0], form="", accepts=is_product_of_two_brackets),
        FactoriseQuadratic.parts[1],
    )


class SimultaneousParams(Params):
    x: int = Field(ge=-6, le=9)
    y: int = Field(ge=-6, le=9)
    a: int = Field(ge=1, le=6)
    b: int = Field(ge=1, le=6)
    c: int = Field(ge=1, le=6)
    d: int = Field(ge=1, le=6)


@register
class SimultaneousLinear(StepTemplate):
    id = "GCSE-SIMULTANEOUS"
    version = 1
    title = "Linear simultaneous equations"
    domain = Domain.ALGEBRA
    spec_refs = ("A19",)
    default_scenario = "SCN-PRACTICE-SIMULTANEOUS"
    params_model = SimultaneousParams
    parts = (
        Part("x", "ALG-03", "Eliminate one unknown and solve", "x", FieldKind.NUMBER,
             "Make the coefficients of y match, then add or subtract the equations."),
        Part("y", "ALG-03", "Substitute back", "y", FieldKind.NUMBER,
             "Put your x into either equation and solve for y."),
    )

    # The second equation is cx - dy, so the determinant -(ad + bc) is never zero.
    def _equations(self, p: SimultaneousParams) -> tuple[str, str]:
        return (
            f"{term(p.a, 'x', True)}{term(p.b, 'y')} = {p.a * p.x + p.b * p.y}",
            f"{term(p.c, 'x', True)}{term(-p.d, 'y')} = {p.c * p.x - p.d * p.y}",
        )

    def render_prompt(self, p: SimultaneousParams, s: NoSlots) -> str:
        first, second = self._equations(p)
        return f"Solve the simultaneous equations {first} and {second}."

    def answers(self, p: SimultaneousParams) -> dict:
        return {"x": p.x, "y": p.y}

    def explain(self, p: SimultaneousParams) -> dict[str, str]:
        e1, e2 = self._equations(p)
        total = p.d * (p.a * p.x + p.b * p.y) + p.b * (p.c * p.x - p.d * p.y)
        return {
            "x": f"Multiply ({e1}) by {p.d} and ({e2}) by {p.b}, then add: {p.a * p.d + p.b * p.c}x = {total}, so x = {p.x}.",
            "y": f"Substituting x = {p.x} into {e1} gives y = {p.y}.",
        }

    def difficulty(self, p: SimultaneousParams) -> int:
        return 3


class TriangleParams(Params):
    a: int = Field(ge=3, le=20)
    b: int = Field(ge=3, le=20)


@register
class RightTriangle(StepTemplate):
    id = "GCSE-TRIANGLE"
    version = 1
    title = "Pythagoras and trigonometry"
    domain = Domain.GEOMETRY
    spec_refs = ("G20", "G21")
    default_scenario = "SCN-PRACTICE-TRIANGLE"
    params_model = TriangleParams
    parts = (
        Part("hypotenuse", "GEO-01", "Use Pythagoras", "Length of PR (cm), to 1 decimal place", FieldKind.NUMBER,
             "The square on the longest side equals the sum of the other two squares.", tolerance=0.05),
        Part("angle", "GEO-02", "Use trigonometry", "Angle at P (degrees), to 1 decimal place", FieldKind.NUMBER,
             "From P you know the opposite and adjacent sides, so use tan.", tolerance=0.05),
    )

    def render_prompt(self, p: TriangleParams, s: NoSlots) -> str:
        return (
            f"Triangle PQR has a right angle at Q, PQ = {p.a} cm and QR = {p.b} cm. "
            "Find the length of PR and the size of the angle at P."
        )

    def answers(self, p: TriangleParams) -> dict:
        return {"hypotenuse": round(math.hypot(p.a, p.b), 1), "angle": round(math.degrees(math.atan2(p.b, p.a)), 1)}

    def explain(self, p: TriangleParams) -> dict[str, str]:
        answer = self.answers(p)
        return {
            "hypotenuse": f"PR² = {p.a}² + {p.b}² = {p.a**2 + p.b**2}, so PR = {answer['hypotenuse']} cm.",
            "angle": f"tan P = {p.b}/{p.a}, so P = {answer['angle']}°.",
        }

    def difficulty(self, p: TriangleParams) -> int:
        return 2
