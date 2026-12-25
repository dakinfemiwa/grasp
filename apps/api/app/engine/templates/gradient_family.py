"""One family, four tasks: the gradient of a curve, worked forwards and backwards.

Answers are chosen first and the coefficients derived from them. `verify` then works only from the relationships
printed in the question. A gradient of 0 is left out: that is a stationary point, which is a family of its own.
Difficulty counts the ideas to connect. spec_refs cite Edexcel 9MA0 (7.2, 7.3).
"""

import random
from fractions import Fraction

from pydantic import Field

from app.catalogue import Domain
from app.engine.base import Bounds, Constraint, FieldKind
from app.engine.registry import register
from app.engine.steps import Params, Part
from app.engine.templates.quadratic_family import bracket, floats, pick, solutions, steps
from app.mathematics.parse import parse_equation
from app.mathematics.poly import Poly, derivative, evaluate, from_roots, mul, poly_text, pretty, to_poly
from app.mathematics.syntax import Add, Div, Equation, Expr, Mul, Neg, Num, Pow, Var
from app.problems.spec import Operation, Problem
from app.problems.template import ProblemTemplate

FAMILY = "curve-gradient"
SCENARIO = "SCN-PRACTICE-GRADIENTS"


def poly(*coefficients: int) -> Poly:
    """Highest power first: poly(2, 0, -1) -> 2x² - 1."""
    return {d: Fraction(c) for d, c in enumerate(reversed(coefficients)) if c}


def curve_of(e: Equation) -> Poly:
    return to_poly(e.rhs, "x")


def number_of(e: Equation) -> Fraction:
    """The value stated by an equation such as m = 5."""
    return evaluate(to_poly(e.rhs, "x"), 0)


def with_values(e: Expr, values: dict[str, Fraction]) -> Expr:
    """The expression with its unknown constants replaced by numbers."""
    if isinstance(e, Var):
        return Num(values[e.name]) if e.name in values else e
    if isinstance(e, (Add, Mul, Div)):
        return type(e)(with_values(e.left, values), with_values(e.right, values))
    if isinstance(e, Neg):
        return Neg(with_values(e.arg, values))
    return Pow(with_values(e.base, values), e.exp) if isinstance(e, Pow) else e


def equals(p: Poly, value: Fraction) -> frozenset[Fraction]:
    return solutions(parse_equation(f"{poly_text(p)} = {value}"))


def nonzero(*names: str) -> tuple[Constraint, ...]:
    return tuple(Constraint(f"{n}_not_zero", f"{n} must not be 0", lambda p, n=n: getattr(p, n) != 0) for n in names)


class GradientTask(ProblemTemplate):
    version = 1
    domain = Domain.CALCULUS
    default_scenario = SCENARIO
    spec_refs = ("7.2", "7.3")


# --- 1. the gradient at a point that has to be worked out -------------------------------------------------------


class PointParams(Params):
    form: int = Field(ge=0, le=2)
    a: int = Field(ge=1, le=4)
    b: int = Field(ge=-6, le=6)
    c: int = Field(ge=-9, le=9)
    d: int = Field(ge=-9, le=9)
    at: int = Field(ge=-4, le=6)


@register
class GradientAtPoint(GradientTask):
    """AL-DIFFERENTIATE already asks for dy/dx and then a value. Here something else has to come first."""

    id = "CALC-GRAD-POINT"
    title = "Find the gradient at a point on a curve"
    params_model = PointParams
    parts = (
        Part("gradient", "CAL-02", "Find the gradient", "Gradient", FieldKind.NUMBER,
             "You need two things: dy/dx, and the x-value of the point."),
    )
    FORMS = ("expand_first", "crosses_y_axis", "crosses_x_axis")
    constraints = (
        *nonzero("b", "c"),
        Constraint("root_is_positive", "the curve must cross the x-axis once on each side of 0",
                   lambda p: p.form != 2 or (p.a == 1 and p.at > 0 and p.b < 0 and p.at != -p.b)),
        Constraint("no_unused_values", "values the question does not use must be 0",
                   lambda p: {0: p.d == 0, 1: p.at == 0 and p.d != 0, 2: p.d == 0 and p.c == 1}[p.form]),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> PointParams:
        form = rng.randint(*bounds["form"])
        if form == 0:  # (ax + b)(x + c)
            return PointParams(form=0, a=rng.randint(*bounds["a"]), b=pick(rng, bounds, "b", 0), c=pick(rng, bounds, "c", 0),
                               d=0, at=pick(rng, bounds, "at", 0))
        if form == 1:  # ax³ + bx² + cx + d
            return PointParams(form=1, a=rng.randint(*bounds["a"]), b=pick(rng, bounds, "b", 0), c=pick(rng, bounds, "c", 0),
                               d=pick(rng, bounds, "d", 0), at=0)
        root = rng.randint(1, bounds["at"][1])  # (x - root)(x - b), with b negative
        other = rng.choice([v for v in range(bounds["b"][0], 0) if v != -root])
        return PointParams(form=2, a=1, b=other, c=1, d=0, at=root)

    def problem(self, p: PointParams) -> Problem:
        form = self.FORMS[p.form]
        if form == "expand_first":
            first = f"({pretty(poly(p.a, p.b))})"
            printed = f"{first}{bracket(-p.c)}"
            q = mul(poly(p.a, p.b), poly(1, p.c))
            prompt = f"A curve has equation y = {printed}. Find the gradient of the curve where x = {p.at}."
            where: tuple[Equation, ...] = (parse_equation(f"x = {p.at}"),)
            before = f"Expand first: y = {pretty(q)}."
            reasoning = steps("expand_brackets", "differentiate", "substitute_x")
            others: tuple[tuple[str, ...], ...] = (("product_rule", "substitute_x"),)
        elif form == "crosses_y_axis":
            q = poly(p.a, p.b, p.c, p.d)
            printed = pretty(q)
            prompt = f"A curve has equation y = {printed}. Find the gradient of the curve at the point where it crosses the y-axis."
            where = (parse_equation("x = 0"),)
            before = "On the y-axis, x = 0."
            reasoning = (Operation("locate_axis_point"), Operation("differentiate"), Operation("substitute_x", (0, 1)))
            others = ()
        else:
            q = from_roots(p.at, p.b)
            printed = pretty(q)
            prompt = (f"A curve has equation y = {printed}. Find the gradient of the curve at the point where it "
                      "crosses the positive x-axis.")
            where = (parse_equation("y = 0"),)
            before = f"On the x-axis, {bracket(p.at)}{bracket(p.b)} = 0. The positive solution is x = {p.at}."
            reasoning = (Operation("factorise"), Operation("zero_product", (0,)), Operation("choose_solution", (1,)),
                         Operation("differentiate"), Operation("substitute_x", (2, 3)))
            others = (("quadratic_formula", "differentiate", "substitute_x"),)
        slope = derivative(q)
        value = evaluate(slope, p.at)
        return Problem(
            family=FAMILY, task="gradient_at_point", form=form, given=(parse_equation(f"y = {printed}"), *where),
            unknowns=("gradient",), constraints=("exactly one point is described",), built_from="chosen coefficients or crossings",
            reasoning=reasoning, alternatives=others, direction="forward", reasoning_type="calculate",
            representation="equation", difficulty=(2, 2, 3)[p.form], prompt=prompt, answers={"gradient": float(value)},
            explanations={"gradient": f"{before} Differentiating, dy/dx = {pretty(slope)}. At x = {p.at}, the gradient is {value}."},
        )

    def verify(self, p: PointParams, problem: Problem) -> list[str]:
        q, place = curve_of(problem.given[0]), problem.given[1]
        points = {number_of(place)} if p.form < 2 else {r for r in equals(q, Fraction(0)) if r > 0}
        found = [evaluate(derivative(q), x) for x in points]
        return [] if found == [Fraction(problem.answers["gradient"])] else [f"the gradient is {found}"]


# --- 2. where the gradient has a given value --------------------------------------------------------------------


class WhereParams(Params):
    form: int = Field(ge=0, le=2)
    r: int = Field(ge=-5, le=6)
    s: int = Field(ge=-5, le=6)
    a: int = Field(ge=1, le=4)
    b: int = Field(ge=-9, le=9)
    c: int = Field(ge=-9, le=9)
    line: int = Field(ge=-9, le=9)

    @property
    def curve(self) -> Poly:
        if self.form != 1:
            return poly(self.a, self.b, self.c)
        # dy/dx - m = 3(x - r)(x - s), so the x² coefficient is fixed by the answers
        return poly(1, -3 * (self.r + self.s) // 2, self.b, self.c)

    @property
    def m(self) -> int:
        return self.b - 3 * self.r * self.s if self.form == 1 else 2 * self.a * self.r + self.b


@register
class WhereGradient(GradientTask):
    id = "CALC-GRAD-WHERE"
    title = "Find where a curve has a given gradient"
    params_model = WhereParams
    parts = (
        Part("x_values", "CAL-05", "Find where", "Values of x", FieldKind.NUMBER_LIST,
             "dy/dx gives the gradient at any x. What must it be equal to here?",
             help="Give every value, separated by commas"),
    )
    FORMS = ("quadratic_curve", "cubic_curve", "parallel_to_line")
    constraints = (
        *nonzero("b", "c", "m"),
        Constraint("one_or_two_values", "a cubic needs two different values that give whole coefficients",
                   lambda p: p.s == p.r if p.form != 1 else p.r != p.s and p.r != -p.s and (p.r + p.s) % 2 == 0 and p.a == 1),
        Constraint("line_only_when_used", "line must be 0 unless a line is given", lambda p: (p.form == 2) == (p.line != 0)),
        Constraint("line_is_not_the_tangent", "the given line must not touch the curve at the answer",
                   lambda p: p.form != 2 or evaluate(p.curve, p.r) != p.m * p.r + p.line),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> WhereParams:
        form, r = rng.randint(*bounds["form"]), pick(rng, bounds, "r")
        c = pick(rng, bounds, "c", 0)
        if form == 1:
            s = rng.choice([v for v in range(bounds["s"][0], bounds["s"][1] + 1) if v not in (r, -r) and (v - r) % 2 == 0])
            return WhereParams(form=1, r=r, s=s, a=1, b=pick(rng, bounds, "b", 0, 3 * r * s), c=c, line=0)
        a = rng.randint(*bounds["a"])
        b = pick(rng, bounds, "b", 0, -2 * a * r)
        # The tangent at x = r meets the y-axis at c - ar².
        line = pick(rng, bounds, "line", 0, c - a * r * r) if form == 2 else 0
        return WhereParams(form=form, r=r, s=r, a=a, b=b, c=c, line=line)

    def problem(self, p: WhereParams) -> Problem:
        form, q, m = self.FORMS[p.form], p.curve, p.m
        slope = derivative(q)
        prompt = f"A curve has equation y = {pretty(q)}. "
        condition, start = parse_equation(f"m = {m}"), ""
        solve = steps("differentiate", "set_equal_to_gradient", "solve_linear")
        if form == "parallel_to_line":
            line = pretty(poly(m, p.line))
            prompt += f"Find every value of x at which the tangent to the curve is parallel to the line y = {line}."
            condition = parse_equation(f"y = {poly_text(poly(m, p.line))}")
            start = f"Parallel lines have the same gradient, and the line y = {line} has gradient {m}. "
            solve = (Operation("gradient_of_line"), Operation("differentiate"),
                     Operation("set_equal_to_gradient", (0, 1)), Operation("solve_linear", (2,)))
        else:
            prompt += f"Find every value of x at which the gradient of the curve is {m}."
        if form == "cubic_curve":
            solve = steps("differentiate", "set_equal_to_gradient", "collect_to_zero", "factorise", "zero_product")
            low, high = sorted((p.r, p.s))
            finish = f"This is 3{bracket(low)}{bracket(high)} = 0, so x = {low} or x = {high}."
        else:
            finish = f"So x = {p.r}."
        return Problem(
            family=FAMILY, task="where_gradient", form=form, given=(parse_equation(f"y = {poly_text(q)}"), condition),
            unknowns=("x",), constraints=("whole-number answers", "the gradient is not 0"),
            built_from="chosen x-values", reasoning=solve, direction="backward", reasoning_type="calculate",
            representation="equation", difficulty=(2, 3, 3)[p.form], prompt=prompt,
            answers={"x_values": sorted({float(p.r), float(p.s)})},
            explanations={"x_values": f"{start}Differentiating, dy/dx = {pretty(slope)}. Set this equal to {m}: "
                          f"{pretty(slope)} = {m}. {finish}"},
        )

    def verify(self, p: WhereParams, problem: Problem) -> list[str]:
        q, condition = curve_of(problem.given[0]), problem.given[1]
        line = to_poly(condition.rhs, "x")
        wanted = line.get(1, Fraction(0)) if p.form == 2 else number_of(condition)
        found = equals(derivative(q), wanted)
        if p.form == 2 and any(evaluate(q, x) == evaluate(line, x) for x in found):
            return ["the line is itself the tangent, so it is not parallel to it"]
        return [] if floats(found) == problem.answers["x_values"] and wanted else [f"the values are {floats(found)}"]


# --- 3. one unknown coefficient ---------------------------------------------------------------------------------


class CoefficientParams(Params):
    a: int = Field(ge=1, le=3)
    k: int = Field(ge=-7, le=7)
    c: int = Field(ge=-9, le=9)
    d: int = Field(ge=-9, le=9)
    at: int = Field(ge=-3, le=4)


@register
class CoefficientFromGradient(GradientTask):
    id = "CALC-GRAD-COEFFICIENT"
    title = "Use a gradient to find a coefficient"
    params_model = CoefficientParams
    parts = (
        Part("k", "CAL-06", "Find k", "Value of k", FieldKind.NUMBER,
             "Differentiate as usual, treating k as a number. What do you know about dy/dx?"),
    )
    constraints = nonzero("k", "c", "d", "at")

    def sample(self, rng: random.Random, bounds: Bounds) -> CoefficientParams:
        return CoefficientParams(a=rng.randint(*bounds["a"]), **{n: pick(rng, bounds, n, 0) for n in ("k", "c", "d", "at")})

    def _printed(self, p: CoefficientParams) -> str:
        tail = "".join(f" {'+' if v > 0 else '-'} {pretty({power: Fraction(abs(v))})}" for v, power in ((p.c, 1), (p.d, 0)))
        return f"{pretty(poly(p.a, 0, 0, 0))} + kx²{tail}"

    def problem(self, p: CoefficientParams) -> Problem:
        printed = self._printed(p)
        m = evaluate(derivative(poly(p.a, p.k, p.c, p.d)), p.at)
        known = 3 * p.a * p.at**2 + p.c
        slope = f"{3 * p.a}x² + 2kx {'+' if p.c > 0 else '-'} {abs(p.c)}"
        left = pretty({1: Fraction(2 * p.at)}, "k") + (f" {'+' if known > 0 else '-'} {abs(known)}" if known else "")
        return Problem(
            family=FAMILY, task="find_coefficient", form="one_condition",
            given=(parse_equation(f"y = {printed.replace('kx', 'k*x')}"), parse_equation(f"x = {p.at}"), parse_equation(f"m = {m}")),
            unknowns=("k",), constraints=("k is not 0", "the point is not on the y-axis"), built_from="chosen k",
            reasoning=steps("differentiate_with_constant", "substitute_x", "set_equal_to_gradient", "solve_linear"),
            direction="backward", reasoning_type="find_unknown", representation="equation", difficulty=3,
            prompt=f"A curve has equation y = {printed}, where k is a constant. The gradient of the curve where "
            f"x = {p.at} is {m}. Find the value of k.",
            answers={"k": float(p.k)},
            explanations={"k": f"Differentiating, dy/dx = {slope}. At x = {p.at} this is {left}, which must equal {m}. So k = {p.k}."},
        )

    def verify(self, p: CoefficientParams, problem: Problem) -> list[str]:
        at, m = number_of(problem.given[1]), number_of(problem.given[2])

        def gradient(k: float) -> Fraction:
            return evaluate(derivative(to_poly(with_values(problem.given[0].rhs, {"k": Fraction(k)}), "x")), at)

        k = problem.answers["k"]
        # The gradient changes with k at a steady, non-zero rate, so no other value of k can work.
        return [] if gradient(k) == m and gradient(k + 1) != m else ["k does not give the stated gradient"]


# --- 4. two unknown coefficients --------------------------------------------------------------------------------


class TwoParams(Params):
    a: int = Field(ge=-4, le=5)
    b: int = Field(ge=-9, le=9)
    c: int = Field(ge=-9, le=9)
    at: int = Field(ge=-3, le=4)


@register
class TwoCoefficients(GradientTask):
    id = "CALC-GRAD-TWO"
    title = "Use a point and a gradient to find a curve"
    params_model = TwoParams
    parts = (
        Part("a", "CAL-06", "Find a", "Value of a", FieldKind.NUMBER,
             "The point gives one equation in a and b. The gradient there gives another."),
        Part("b", "CAL-06", "Find b", "Value of b", FieldKind.NUMBER,
             "Put your value of a into one of your two equations."),
    )
    constraints = nonzero("a", "b", "c", "at")

    def sample(self, rng: random.Random, bounds: Bounds) -> TwoParams:
        return TwoParams(**{n: pick(rng, bounds, n, 0) for n in ("a", "b", "c", "at")})

    def problem(self, p: TwoParams) -> Problem:
        q = poly(p.a, p.b, p.c)
        y, m = evaluate(q, p.at), evaluate(derivative(q), p.at)
        printed = f"ax² + bx {'+' if p.c > 0 else '-'} {abs(p.c)}"

        def pair(first: int, second: int) -> str:
            size = "" if abs(second) == 1 else str(abs(second))
            return f"{pretty({1: Fraction(first)}, 'a')} {'+' if second > 0 else '-'} {size}b"

        return Problem(
            family=FAMILY, task="find_two_coefficients", form="point_and_gradient",
            given=(parse_equation(f"y = {printed.replace('ax', 'a*x').replace('bx', 'b*x')}"), parse_equation(f"x = {p.at}"),
                   parse_equation(f"y = {y}"), parse_equation(f"m = {m}")),
            unknowns=("a", "b"), constraints=("a and b are not 0", "the point is not on the y-axis"), built_from="chosen a and b",
            reasoning=(Operation("substitute_point"), Operation("differentiate_with_constant"), Operation("substitute_x", (1,)),
                       Operation("set_equal_to_gradient", (2,)), Operation("solve_simultaneous", (0, 3))),
            direction="backward", reasoning_type="find_unknown", representation="equation", scaffolding=1, difficulty=4,
            prompt=f"The curve y = {printed}, where a and b are constants, passes through the point ({p.at}, {y}). "
            f"The gradient of the curve at that point is {m}. Find the values of a and b.",
            answers={"a": float(p.a), "b": float(p.b)},
            explanations={
                "a": f"The point gives {pair(p.at**2, p.at)} = {y - p.c}. Differentiating, dy/dx = 2ax + b, so the gradient "
                f"gives {pair(2 * p.at, 1)} = {m}. Solving these together gives a = {p.a}.",
                "b": f"Substituting a = {p.a} into {pair(2 * p.at, 1)} = {m} gives b = {p.b}.",
            },
        )

    def verify(self, p: TwoParams, problem: Problem) -> list[str]:
        curve, at, y, m = problem.given
        x = number_of(at)
        q = to_poly(with_values(curve.rhs, {n: Fraction(problem.answers[n]) for n in ("a", "b")}), "x")
        fits = evaluate(q, x) == number_of(y) and evaluate(derivative(q), x) == number_of(m)
        # The two conditions are independent whenever x is not 0, so they fix a and b.
        return [] if fits and x != 0 else ["a and b do not fit the point and the gradient"]
