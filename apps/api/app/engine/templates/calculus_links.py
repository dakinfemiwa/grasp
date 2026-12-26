"""One family, three tasks that need more than one topic: algebra, differentiation and integration together.

Which parts may be joined is decided in app/problems/compose.py. spec_refs cite Edexcel 9MA0 (2.6, 7.3, 8.2, 8.3).
"""

import random
from fractions import Fraction

from pydantic import Field

from app.catalogue import Domain
from app.engine.base import Bounds, Constraint, FieldKind
from app.engine.registry import register
from app.engine.steps import Params, Part
from app.engine.templates.gradient_family import curve_of, equals, nonzero, number_of, poly
from app.engine.templates.quadratic_family import bracket, floats, pick, text
from app.mathematics.parse import parse_equation, parse_expression
from app.mathematics.poly import Poly, add, derivative, evaluate, from_roots, integral, poly_text, pretty, to_poly
from app.problems.compose import (
    AREA_BETWEEN,
    CURVE_FROM_STATIONARY,
    CURVE_THROUGH,
    FIND_CROSSINGS,
    SIZE_OF_AREA,
    STATIONARY_X,
    chain,
)
from app.problems.spec import Problem
from app.problems.template import ProblemTemplate

FAMILY = "calculus-links"
SCENARIO = "SCN-PRACTICE-CALCULUS-LINKS"


class LinkedTask(ProblemTemplate):
    version = 1
    domain = Domain.CALCULUS
    default_scenario = SCENARIO
    joins_topics = True  # so it may be listed under more than one topic


def factors(r: int, s: int, a: int = 1) -> str:
    lead = {1: "", -1: "-"}.get(a, str(a))
    return lead + "".join("x" if v == 0 else bracket(v) for v in sorted((r, s), key=lambda v: v != 0))


def written(p: Poly) -> str:
    """Like `pretty`, but with x³/3 instead of 1/3x³, which could be read as 1/(3x³)."""
    out = ""
    for d in sorted(p, reverse=True):
        c = p[d]
        body = pretty({d: Fraction(abs(c.numerator))}) + (f"/{c.denominator}" if c.denominator > 1 else "")
        out += (f" {'-' if c < 0 else '+'} " if out else "-" if c < 0 else "") + body
    return out


# --- 1. crossings, then area ----------------------------------------------------------------------------------------

# (size of the leading coefficient, distance between the crossings) for which the area, a·d³/6, is whole.
WHOLE_AREAS = ((1, 6), (2, 3), (3, 2), (3, 4), (6, 1), (6, 2), (6, 3))


class AreaParams(Params):
    pair: int = Field(ge=0, le=len(WHOLE_AREAS) - 1)
    below: int = Field(ge=0, le=1)
    r: int = Field(ge=-5, le=4)

    @property
    def curve(self) -> Poly:
        a, gap = WHOLE_AREAS[self.pair]
        return from_roots(self.r, self.r + gap, leading=a if self.below else -a)


@register
class AreaBetweenCrossings(LinkedTask):
    id = "CALC-MIX-AREA"
    title = "Find the area between a curve and the x-axis"
    spec_refs = ("2.6", "8.3")
    params_model = AreaParams
    parts = (
        Part("crossings", "ALG-02", "Find where the curve crosses", "x-coordinates where the curve meets the x-axis",
             FieldKind.NUMBER_LIST, "What is y on the x-axis?", help="Give both values, separated by commas"),
        Part("area", "CAL-04", "Find the area", "Area", FieldKind.NUMBER,
             "Integrate between the two crossings. An area is never negative."),
    )
    FORMS = ("above_axis", "below_axis")
    ABOVE, BELOW = chain(FIND_CROSSINGS, AREA_BETWEEN), chain(FIND_CROSSINGS, AREA_BETWEEN, SIZE_OF_AREA)

    def sample(self, rng: random.Random, bounds: Bounds) -> AreaParams:
        return AreaParams(**{name: rng.randint(*bounds[name]) for name in bounds})

    def problem(self, p: AreaParams) -> Problem:
        q, (a, gap) = p.curve, WHOLE_AREAS[p.pair]
        left, right = p.r, p.r + gap
        total = integral(q)
        area = Fraction(a * gap**3, 6)
        sign = "below the x-axis here, so the integral is negative and" if p.below else "above the x-axis here, so"
        lead = a if p.below else -a
        return Problem(
            family=FAMILY, task="enclosed_area", form=self.FORMS[p.below], given=(parse_equation(f"y = {poly_text(q)}"),),
            unknowns=("crossings", "area"), constraints=("two whole-number crossings", "whole-number area"),
            built_from="chosen crossings", reasoning=self.BELOW if p.below else self.ABOVE, direction="forward",
            reasoning_type="calculate", representation="equation", scaffolding=1, difficulty=3,
            prompt=f"A curve has equation y = {pretty(q)}. Find where the curve meets the x-axis, and the area of the region "
            "enclosed by the curve and the x-axis.",
            answers={"crossings": [float(left), float(right)], "area": float(area)},
            explanations={
                "crossings": f"On the x-axis y = 0: {pretty(q)} = 0. This is {factors(left, right, lead)} = 0, so x = {left} or "
                             f"x = {right}.",
                "area": f"Integrating gives {written(total)}. At x = {right} this is {text(evaluate(total, right))} and at "
                        f"x = {left} it is {text(evaluate(total, left))}. Subtracting gives "
                        f"{text(evaluate(total, right) - evaluate(total, left))}. The curve is {sign} the area is {area}.",
            },
        )

    def verify(self, p: AreaParams, problem: Problem) -> list[str]:
        q, a = curve_of(problem.given[0]), problem.answers
        found = sorted(equals(q, Fraction(0)))
        if len(found) != 2 or floats(frozenset(found)) != a["crossings"]:
            return [f"the curve crosses at {floats(frozenset(found))}"]
        left, right = found
        # Simpson's rule is exact for a quadratic, and does not use the integral.
        signed = (right - left) / 6 * (evaluate(q, left) + 4 * evaluate(q, (left + right) / 2) + evaluate(q, right))
        return [] if abs(signed) == Fraction(a["area"]) else [f"the area is {abs(signed)}"]


# --- 2. a stationary point, then integration --------------------------------------------------------------------------


class CurveParams(Params):
    a: int = Field(ge=-4, le=4)
    at: int = Field(ge=-5, le=6)
    height: int = Field(ge=-9, le=9)


@register
class CurveFromTurningHeight(LinkedTask):
    """Only the height of the turning point is given, so the student must see that dy/dx also tells them where it is."""

    id = "CALC-MIX-CURVE"
    title = "Find a curve from its gradient and turning point"
    spec_refs = ("7.3", "8.2")
    params_model = CurveParams
    parts = (
        Part("curve", "CAL-10", "Find the equation of the curve", "y =", FieldKind.EXPRESSION,
             "You need one full point on the curve. What does dy/dx tell you about the turning point?",
             help="Give the right-hand side only"),
    )
    constraints = nonzero("a", "at", "height")
    REASONING = chain(STATIONARY_X, CURVE_FROM_STATIONARY)

    def sample(self, rng: random.Random, bounds: Bounds) -> CurveParams:
        return CurveParams(**{name: pick(rng, bounds, name, 0) for name in bounds})

    def problem(self, p: CurveParams) -> Problem:
        slope = poly(2 * p.a, -2 * p.a * p.at)
        q = add(integral(slope), poly(p.a * p.at**2 + p.height))
        kind = "minimum" if p.a > 0 else "maximum"
        partial = evaluate(integral(slope), p.at)
        c = q.get(0, Fraction(0))
        return Problem(
            family=FAMILY, task="curve_from_gradient", form="turning_height",
            given=(parse_equation(f"m = {poly_text(slope)}"), parse_equation(f"y = {p.height}")), unknowns=("curve",),
            constraints=("one turning point", "whole-number coefficients"), built_from="chosen turning point",
            reasoning=self.REASONING, alternatives=(("set_gradient_zero", "write_completed_square"),), direction="backward",
            reasoning_type="construct", representation="equation", difficulty=4,
            prompt=f"A curve has gradient dy/dx = {pretty(slope)}. The y-coordinate of its {kind} point is {p.height}. Find the "
            "equation of the curve.",
            answers={"curve": poly_text(q)},
            explanations={"curve": f"At the {kind} point the gradient is 0: {pretty(slope)} = 0, so x = {p.at} and the point is "
                          f"({p.at}, {p.height}). Integrating, y = {pretty(integral(slope))} + c. At the point this gives "
                          f"{partial} + c = {p.height}, so c = {c}. The curve is y = {pretty(q)}."},
        )

    def verify(self, p: CurveParams, problem: Problem) -> list[str]:
        slope, height = curve_of(problem.given[0]), number_of(problem.given[1])
        q = to_poly(parse_expression(problem.answers["curve"]), "x")
        (x,) = equals(slope, Fraction(0))
        return [] if derivative(q) == slope and evaluate(q, x) == height else ["the curve does not fit both facts"]


# --- 3. integration, then crossings -------------------------------------------------------------------------------------


class CrossParams(Params):
    a: int = Field(ge=1, le=2)
    r: int = Field(ge=-6, le=6)
    s: int = Field(ge=-6, le=6)
    at: int = Field(ge=-4, le=4)


@register
class CrossingsFromGradient(LinkedTask):
    id = "CALC-MIX-CROSS"
    title = "Find where a curve crosses, from its gradient"
    spec_refs = ("2.6", "8.2")
    params_model = CrossParams
    parts = (
        Part("crossings", "CAL-10", "Find where the curve crosses", "x-coordinates where the curve crosses the x-axis",
             FieldKind.NUMBER_LIST, "You need the equation of the curve first. How do you get from a gradient to a curve?",
             help="Give both values, separated by commas"),
    )
    constraints = (
        *nonzero("at"),
        Constraint("two_crossings", "r and s must differ, not be opposite, and be in order", lambda p: p.r < p.s and p.r != -p.s),
        Constraint("point_not_a_crossing", "the given point must not be on the x-axis", lambda p: p.at not in (p.r, p.s)),
    )
    REASONING = chain(CURVE_THROUGH, FIND_CROSSINGS)

    def sample(self, rng: random.Random, bounds: Bounds) -> CrossParams:
        lo, hi = bounds["r"]
        r = rng.randint(lo, hi - 1)
        s = rng.choice([v for v in range(r + 1, hi + 1) if v != -r])
        return CrossParams(a=rng.randint(*bounds["a"]), r=r, s=s, at=pick(rng, bounds, "at", 0, r, s))

    def problem(self, p: CrossParams) -> Problem:
        q = from_roots(p.r, p.s, leading=p.a)
        slope, height = derivative(q), evaluate(q, p.at)
        partial, c = evaluate(integral(slope), p.at), q.get(0, Fraction(0))
        return Problem(
            family=FAMILY, task="crossings_from_gradient", form="point_given",
            given=(parse_equation(f"m = {poly_text(slope)}"), parse_equation(f"x = {p.at}"), parse_equation(f"y = {height}")),
            unknowns=("crossings",), constraints=("two whole-number crossings",), built_from="chosen crossings",
            reasoning=self.REASONING, direction="backward", reasoning_type="calculate", representation="equation", difficulty=3,
            prompt=f"A curve has gradient dy/dx = {pretty(slope)} and passes through the point ({p.at}, {height}). Find the "
            "x-coordinates of the points where the curve crosses the x-axis.",
            answers={"crossings": [float(p.r), float(p.s)]},
            explanations={"crossings": f"Integrating, y = {pretty(integral(slope))} + c. At ({p.at}, {height}) this gives {partial} + c = "
                          f"{height}, so c = {c} and y = {pretty(q)}. On the x-axis y = 0: {factors(p.r, p.s, p.a)} = 0, so "
                          f"x = {p.r} or x = {p.s}."},
        )

    def verify(self, p: CrossParams, problem: Problem) -> list[str]:
        slope, x, y = curve_of(problem.given[0]), number_of(problem.given[1]), number_of(problem.given[2])
        found = floats(frozenset(problem.answers["crossings"]))
        if len(found) != 2:
            return ["two crossings are needed"]
        # The curve with these crossings, scaled to match the leading term of dy/dx, must fit both facts.
        q = from_roots(*map(Fraction, found), leading=slope[1] / 2)
        return [] if derivative(q) == slope and evaluate(q, x) == y else ["the crossings do not fit both facts"]
