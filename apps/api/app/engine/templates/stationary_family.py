"""One family, four tasks: stationary points, worked forwards and backwards.

Stationary points are chosen first and the coefficients derived from them. `verify` then works only from the
relationships printed in the question, and classifies by the sign of dy/dx on each side, not by the second derivative
the worked solution uses. spec_refs cite Edexcel 9MA0 (7.1, 7.2, 7.3).
"""

import random
from fractions import Fraction

from pydantic import Field

from app.catalogue import Domain
from app.engine.base import Bounds, Constraint, FieldKind
from app.engine.registry import register
from app.engine.steps import Params, Part, signed
from app.engine.templates.gradient_family import curve_of, equals, nonzero, number_of, poly, with_values
from app.engine.templates.quadratic_family import bracket, floats, pick, steps
from app.mathematics.parse import parse_equation
from app.mathematics.poly import Poly, add, derivative, evaluate, from_roots, poly_text, pretty, to_poly
from app.problems.spec import Operation, Problem
from app.problems.template import ProblemTemplate

FAMILY = "stationary-points"
SCENARIO = "SCN-PRACTICE-STATIONARY"
MAXIMUM, MINIMUM, INFLECTION = NATURES = ("Maximum", "Minimum", "Point of inflection")


def nature(slope: Poly, x: Fraction, near: Fraction = Fraction(1, 2)) -> str:
    """From the sign of dy/dx on each side. Stationary points here are whole numbers, so 1/2 never reaches the next one."""
    before, after = evaluate(slope, x - near), evaluate(slope, x + near)
    if before * after > 0:
        return INFLECTION
    return MAXIMUM if before > 0 else MINIMUM


def pair(first: int, second: int) -> str:
    """pair(9, -3) -> "9a - 3b"."""
    size = "" if abs(second) == 1 else str(abs(second))
    return f"{pretty({1: Fraction(first)}, 'a')} {'+' if second > 0 else '-'} {size}b"


class StationaryTask(ProblemTemplate):
    version = 1
    domain = Domain.CALCULUS
    default_scenario = SCENARIO
    spec_refs = ("7.1", "7.2", "7.3")


# --- 1. the only stationary point -------------------------------------------------------------------------------


class PointParams(Params):
    form: int = Field(ge=0, le=1)
    a: int = Field(ge=-3, le=4)
    at: int = Field(ge=-4, le=5)
    c: int = Field(ge=-9, le=9)

    @property
    def curve(self) -> Poly:
        if self.form == 0:
            return poly(self.a, -2 * self.a * self.at, self.c)
        return add(from_roots(self.at, self.at, self.at, leading=self.a), poly(self.c))  # a(x - at)³ + c


@register
class StationaryPoint(StationaryTask):
    id = "CALC-STAT-POINT"
    title = "Find and classify a stationary point"
    params_model = PointParams
    parts = (
        Part("x", "CAL-07", "Find x", "x-coordinate", FieldKind.NUMBER, "What is the gradient at a stationary point?"),
        Part("y", "CAL-07", "Find y", "y-coordinate", FieldKind.NUMBER,
             "The point is on the curve. Which equation gives you y?"),
        Part("nature", "CAL-08", "Decide which kind it is", "Type of stationary point", FieldKind.CHOICE,
             "What does the gradient do just before and just after the point?", options=NATURES),
    )
    FORMS = ("quadratic_curve", "repeated_root")
    constraints = (
        *nonzero("a", "at", "c"),
        Constraint("small_cubic", "a cubic must keep small coefficients",
                   lambda p: p.form == 0 or (abs(p.a) <= 2 and abs(p.at) <= 3)),
        Constraint("has_constant_term", "the curve must not pass through the origin", lambda p: 0 in p.curve),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> PointParams:
        if rng.randint(*bounds["form"]) == 0:
            return PointParams(form=0, a=pick(rng, bounds, "a", 0), at=pick(rng, bounds, "at", 0), c=pick(rng, bounds, "c", 0))
        a, at = pick(rng, bounds, "a", -3, 0, 3, 4), pick(rng, bounds, "at", -4, 0, 4, 5)
        return PointParams(form=1, a=a, at=at, c=pick(rng, bounds, "c", 0, a * at**3))

    def problem(self, p: PointParams) -> Problem:
        form, q = self.FORMS[p.form], p.curve
        slope = derivative(q)
        second = derivative(slope)
        y = evaluate(q, p.at)
        if form == "quadratic_curve":
            size = second[0]
            kind = MINIMUM if size > 0 else MAXIMUM
            solve = f"So x = {p.at}."
            why = f"d²y/dx² = {size}, which is {'positive' if size > 0 else 'negative'}, so the point is a {kind.lower()}."
            reasoning = (Operation("differentiate"), Operation("set_gradient_zero", (0,)), Operation("solve_linear", (1,)),
                         Operation("substitute_in_curve", (2,)), Operation("second_derivative_test", (0, 2)))
            others: tuple[tuple[str, ...], ...] = (("complete_square", "read_turning_point"),)
        else:
            kind = INFLECTION
            factor = f"{3 * p.a}{bracket(p.at)}²"
            solve = f"This is {factor} = 0, so x = {p.at}."
            why = (f"d²y/dx² = {pretty(second)}, which is 0 at x = {p.at}, so it does not decide. Look at the gradient "
                   f"instead: dy/dx = {factor} is {'positive' if p.a > 0 else 'negative'} on both sides of x = {p.at}, "
                   "so the point is a point of inflection.")
            reasoning = (Operation("differentiate"), Operation("set_gradient_zero", (0,)), Operation("factorise", (1,)),
                         Operation("zero_product", (2,)), Operation("substitute_in_curve", (3,)),
                         Operation("second_derivative_test", (0, 3)), Operation("sign_of_gradient_each_side", (0, 3, 5)))
            others = ()
        return Problem(
            family=FAMILY, task="find_and_classify", form=form, given=(parse_equation(f"y = {poly_text(q)}"),),
            unknowns=("x", "y", "nature"), constraints=("exactly one stationary point", "whole-number coordinates"),
            built_from="chosen stationary point", reasoning=reasoning, alternatives=others, direction="forward",
            reasoning_type="calculate", representation="equation", scaffolding=1, difficulty=(2, 3)[p.form],
            prompt=f"A curve has equation y = {pretty(q)}. The curve has one stationary point. Find its coordinates, and "
            "decide whether it is a maximum, a minimum or a point of inflection.",
            answers={"x": float(p.at), "y": float(y), "nature": kind},
            explanations={
                "x": f"Differentiating, dy/dx = {pretty(slope)}. At a stationary point the gradient is 0: "
                     f"{pretty(slope)} = 0. {solve}",
                "y": f"Substitute x = {p.at} into the equation of the curve: y = {y}.",
                "nature": why,
            },
        )

    def verify(self, p: PointParams, problem: Problem) -> list[str]:
        q = curve_of(problem.given[0])
        found = equals(derivative(q), Fraction(0))
        a = problem.answers
        if floats(found) != [a["x"]]:
            return [f"the stationary points are at {floats(found)}"]
        (x,) = found
        right = float(evaluate(q, x)) == a["y"] and nature(derivative(q), x) == a["nature"]
        return [] if right else ["the point or its type is wrong"]


# --- 2. a maximum and a minimum ---------------------------------------------------------------------------------


class TwoPointParams(Params):
    a: int = Field(ge=-2, le=2)
    r: int = Field(ge=-3, le=4)
    s: int = Field(ge=-3, le=4)
    c: int = Field(ge=-9, le=9)

    @property
    def curve(self) -> Poly:
        # dy/dx = 3a(x - r)(x - s)
        return poly(self.a, -3 * self.a * (self.r + self.s) // 2, 3 * self.a * self.r * self.s, self.c)


@register
class TwoStationaryPoints(StationaryTask):
    """The leading coefficient may be negative, so "the maximum is on the left" is not a safe shortcut."""

    id = "CALC-STAT-TWO"
    title = "Find the stationary points of a cubic curve"
    params_model = TwoPointParams
    parts = (
        Part("x_values", "CAL-07", "Find the stationary points", "x-coordinates of both stationary points",
             FieldKind.NUMBER_LIST, "What is the gradient at a stationary point? Solve the equation that gives you.",
             help="Give both values, separated by commas"),
        Part("max_x", "CAL-08", "Decide which is the maximum", "x-coordinate of the maximum point", FieldKind.NUMBER,
             "Test each point. Is the gradient going from positive to negative, or from negative to positive?"),
        Part("max_y", "CAL-07", "Find y at the maximum", "y-coordinate of the maximum point", FieldKind.NUMBER,
             "The point is on the curve. Which equation gives you y?"),
    )
    constraints = (
        *nonzero("a", "c"),
        Constraint("two_points", "r and s must be different", lambda p: p.r != p.s),
        Constraint("whole_coefficients", "a(r + s) must be even", lambda p: p.a * (p.r + p.s) % 2 == 0),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> TwoPointParams:
        a, r = pick(rng, bounds, "a", 0), pick(rng, bounds, "r")
        lo, hi = bounds["s"]
        s = rng.choice([v for v in range(lo, hi + 1) if v != r and a * (r + v) % 2 == 0])
        return TwoPointParams(a=a, r=r, s=s, c=pick(rng, bounds, "c", 0))

    def problem(self, p: TwoPointParams) -> Problem:
        q = p.curve
        slope = derivative(q)
        second = derivative(slope)
        low, high = sorted((p.r, p.s))
        top, bottom = (low, high) if p.a > 0 else (high, low)
        y = evaluate(q, top)
        factors = "".join("x" if v == 0 else bracket(v) for v in sorted((low, high), key=lambda v: v != 0))
        return Problem(
            family=FAMILY, task="maximum_and_minimum", form="cubic_curve", given=(parse_equation(f"y = {poly_text(q)}"),),
            unknowns=("x_values", "max_x", "max_y"), constraints=("one maximum and one minimum", "whole-number coordinates"),
            built_from="chosen stationary points",
            reasoning=(Operation("differentiate"), Operation("set_gradient_zero", (0,)), Operation("factorise", (1,)),
                       Operation("zero_product", (2,)), Operation("second_derivative_test", (0, 3)),
                       Operation("choose_solution", (3, 4)), Operation("substitute_in_curve", (5,))),
            alternatives=(("differentiate", "set_gradient_zero", "quadratic_formula", "sign_of_gradient_each_side",
                           "choose_solution", "substitute_in_curve"),),
            direction="forward", reasoning_type="calculate", representation="equation", scaffolding=1, difficulty=3,
            prompt=f"A curve has equation y = {pretty(q)}. The curve has one maximum point and one minimum point. Find the "
            "x-coordinates of both points, and the coordinates of the maximum point.",
            answers={"x_values": [float(low), float(high)], "max_x": float(top), "max_y": float(y)},
            explanations={
                "x_values": f"Differentiating, dy/dx = {pretty(slope)}. At a stationary point the gradient is 0: "
                            f"{pretty(slope)} = 0. This is {3 * p.a}{factors} = 0, so x = {low} or x = {high}.",
                "max_x": f"d²y/dx² = {pretty(second)}. At x = {top} this is {evaluate(second, top)}, which is negative, so "
                         f"this is the maximum. At x = {bottom} it is {evaluate(second, bottom)}, which is positive, so that "
                         "is the minimum.",
                "max_y": f"Substitute x = {top} into the equation of the curve: y = {y}.",
            },
        )

    def verify(self, p: TwoPointParams, problem: Problem) -> list[str]:
        q, a = curve_of(problem.given[0]), problem.answers
        slope = derivative(q)
        found = equals(slope, Fraction(0))
        tops = [x for x in found if nature(slope, x) == MAXIMUM]
        if len(found) != 2 or len(tops) != 1 or floats(found) != a["x_values"]:
            return [f"the stationary points are at {floats(found)}"]
        return [] if (float(tops[0]), float(evaluate(q, tops[0]))) == (a["max_x"], a["max_y"]) else ["the maximum is wrong"]


# --- 3. build a curve from its stationary points ----------------------------------------------------------------


class BuildParams(Params):
    form: int = Field(ge=0, le=2)
    lead: int = Field(ge=-3, le=4)
    r: int = Field(ge=-4, le=5)
    s: int = Field(ge=-4, le=5)
    c: int = Field(ge=-9, le=9)

    @property
    def unknowns(self) -> tuple[int, int]:
        """The values of a and b."""
        if self.form == 0:  # x² + ax + b
            return -2 * self.r, self.c
        if self.form == 1:  # x³ + ax² + bx + c
            return -3 * (self.r + self.s) // 2, 3 * self.r * self.s
        return self.lead, -2 * self.lead * self.r  # ax² + bx + c


@register
class BuildFromStationary(StationaryTask):
    id = "CALC-STAT-BUILD"
    title = "Find a curve from its stationary points"
    params_model = BuildParams
    parts = (
        Part("a", "CAL-06", "Find a", "Value of a", FieldKind.NUMBER,
             "Each fact about the curve gives an equation. What does \"stationary\" tell you about dy/dx?"),
        Part("b", "CAL-06", "Find b", "Value of b", FieldKind.NUMBER,
             "Put your value of a into an equation that contains b."),
    )
    FORMS = ("one_unknown_at_a_time", "two_stationary_values", "point_and_stationary")
    constraints = (
        *nonzero("lead", "r", "s", "c"),
        Constraint("lead_only_when_used", "lead must be 1 unless it is unknown", lambda p: p.form == 2 or p.lead == 1),
        Constraint("second_point_only_when_used", "s must equal r unless two points are given",
                   lambda p: p.form == 1 or p.s == p.r),
        Constraint("two_different_points", "two points must be different and give whole, non-zero coefficients",
                   lambda p: p.form != 1 or (p.r != p.s and p.r != -p.s and (p.r + p.s) % 2 == 0)),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> BuildParams:
        form, r, c = rng.randint(*bounds["form"]), pick(rng, bounds, "r", 0), pick(rng, bounds, "c", 0)
        lo, hi = bounds["s"]
        s = rng.choice([v for v in range(lo, hi + 1) if v not in (0, r, -r) and (r + v) % 2 == 0]) if form == 1 else r
        return BuildParams(form=form, lead=pick(rng, bounds, "lead", 0) if form == 2 else 1, r=r, s=s, c=c)

    def problem(self, p: BuildParams) -> Problem:
        form, (a, b), r = self.FORMS[p.form], p.unknowns, p.r
        if form == "two_stationary_values":
            low, high = sorted((p.r, p.s))
            printed = f"x³ + ax² + bx {signed(p.c)}"
            condition = f"The curve has stationary points where x = {low} and where x = {high}."
            given = (parse_equation(f"x = {low}"), parse_equation(f"x = {high}"))
            reasoning = (Operation("differentiate_with_constant"), Operation("set_gradient_zero", (0,)),
                         Operation("substitute_x", (1,)), Operation("substitute_x", (1,)),
                         Operation("solve_simultaneous", (2, 3)))
            others: tuple[tuple[str, ...], ...] = (("build_from_roots", "compare_coefficients"),)
            first = f"{pair(2 * low, 1)} = {-3 * low**2}"
            explain_a = (f"Differentiating, dy/dx = 3x² + 2ax + b, and this is 0 at both points. At x = {low} this gives "
                         f"{first}. At x = {high} it gives {pair(2 * high, 1)} = {-3 * high**2}. Solving these together "
                         f"gives a = {a}.")
            explain_b = f"Substituting a = {a} into {first} gives b = {b}."
        else:
            if form == "one_unknown_at_a_time":
                printed, y = "x² + ax + b", evaluate(poly(1, a, b), r)
                reasoning = steps("differentiate_with_constant", "set_gradient_zero", "substitute_x", "solve_linear",
                                  "substitute_point", "solve_linear")
                others = (("complete_square", "compare_coefficients"),)
                explain_a = (f"Differentiating, dy/dx = 2x + a. The gradient is 0 at x = {r}, so {2 * r} + a = 0 and "
                             f"a = {a}.")
                explain_b = f"The point ({r}, {y}) is on the curve, so {r * r} {signed(a * r)} + b = {y} and b = {b}."
            else:
                printed, y = f"ax² + bx {signed(p.c)}", evaluate(poly(a, b, p.c), r)
                reasoning = (Operation("substitute_point"), Operation("differentiate_with_constant"),
                             Operation("set_gradient_zero", (1,)), Operation("substitute_x", (2,)),
                             Operation("solve_simultaneous", (0, 3)))
                others = (("complete_square", "substitute_point", "solve_linear"),)
                second = f"{pair(2 * r, 1)} = 0"
                explain_a = (f"The point gives {pair(r * r, r)} = {y - p.c}. Differentiating, dy/dx = 2ax + b, which is 0 at "
                             f"x = {r}, so {second}. Solving these together gives a = {a}.")
                explain_b = f"Substituting a = {a} into {second} gives b = {b}."
            condition = f"The curve has a stationary point at ({r}, {y})."
            given = (parse_equation(f"x = {r}"), parse_equation(f"y = {y}"))
        curve = parse_equation(f"y = {printed.replace('ax', 'a*x').replace('bx', 'b*x')}")
        return Problem(
            family=FAMILY, task="build_curve", form=form, given=(curve, *given), unknowns=("a", "b"),
            constraints=("a and b are not 0", "no stationary point on the y-axis"), built_from="chosen stationary points",
            reasoning=reasoning, alternatives=others, direction="backward", reasoning_type="construct",
            representation="equation", scaffolding=0, difficulty=(3, 3, 4)[p.form],
            prompt=f"A curve has equation y = {printed}, where a and b are constants. {condition} Find the values of a and b.",
            answers={"a": float(a), "b": float(b)}, explanations={"a": explain_a, "b": explain_b},
        )

    def verify(self, p: BuildParams, problem: Problem) -> list[str]:
        curve, first, second = problem.given
        q = to_poly(with_values(curve.rhs, {n: Fraction(problem.answers[n]) for n in ("a", "b")}), "x")
        slope, x = derivative(q), number_of(first)
        if p.form == 1:
            other = number_of(second)
            # Two different x-values give two independent equations, so a and b are fixed.
            fits = x != other and evaluate(slope, x) == evaluate(slope, other) == 0
        else:
            fits = x != 0 and evaluate(slope, x) == 0 and evaluate(q, x) == number_of(second)
        return [] if fits else ["a and b do not give the stated stationary points"]


# --- 4. a condition on how many there are -----------------------------------------------------------------------


class CountParams(Params):
    a: int = Field(ge=1, le=3)
    r: int = Field(ge=-3, le=3)
    c: int = Field(ge=-9, le=9)


@register
class OneStationaryPoint(StationaryTask):
    """The method is hidden: nothing in the question says that a repeated root is what matters."""

    id = "CALC-STAT-COUNT"
    title = "Use the number of stationary points"
    params_model = CountParams
    parts = (
        Part("k", "CAL-06", "Find k", "Value of k", FieldKind.NUMBER,
             "Write down the equation that the stationary points satisfy. How many solutions must it have?"),
    )
    constraints = nonzero("r", "c")

    def sample(self, rng: random.Random, bounds: Bounds) -> CountParams:
        return CountParams(a=rng.randint(*bounds["a"]), r=pick(rng, bounds, "r", 0), c=pick(rng, bounds, "c", 0))

    def problem(self, p: CountParams) -> Problem:
        # dy/dx = 3a(x - r)²
        square, middle, k = 3 * p.a, -6 * p.a * p.r, 3 * p.a * p.r**2
        printed = f"{pretty(poly(p.a, middle // 2, 0, 0))} + kx {signed(p.c)}"
        return Problem(
            family=FAMILY, task="number_of_points", form="exactly_one",
            given=(parse_equation(f"y = {printed.replace('kx', 'k*x')}"),), unknowns=("k",),
            constraints=("exactly one stationary point", "k is not 0"), built_from="chosen repeated root",
            reasoning=steps("differentiate_with_constant", "set_gradient_zero", "require_repeated_root", "discriminant_zero",
                            "solve_linear"),
            alternatives=(("differentiate_with_constant", "complete_square", "compare_coefficients"),),
            direction="backward", reasoning_type="find_unknown", representation="equation", difficulty=4,
            prompt=f"A curve has equation y = {printed}, where k is a constant. The curve has exactly one stationary point. "
            "Find the value of k.",
            answers={"k": float(k)},
            explanations={"k": f"Differentiating, dy/dx = {pretty(poly(square, middle, 0))} + k. Stationary points are where "
                          "this is 0. There is exactly one, so this quadratic equation has a repeated root and its "
                          f"discriminant is 0: {middle**2} - {4 * square}k = 0. So k = {k}."},
        )

    def verify(self, p: CountParams, problem: Problem) -> list[str]:
        def discriminant(k: Fraction) -> Fraction:
            d = derivative(to_poly(with_values(problem.given[0].rhs, {"k": k}), "x"))
            return d.get(1, Fraction(0)) ** 2 - 4 * d[2] * d.get(0, Fraction(0))

        k = Fraction(problem.answers["k"])
        # The discriminant changes with k at a steady, non-zero rate, so no other value of k can work.
        return [] if discriminant(k) == 0 != discriminant(k + 1) else ["k does not give exactly one stationary point"]
