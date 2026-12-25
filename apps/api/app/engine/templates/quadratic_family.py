"""One family, five tasks: a quadratic and its roots, worked forwards and backwards.

Every task starts from chosen roots, so answers are clean. `verify` then ignores those roots and works only from the
relationships printed in the question. spec_refs cite Edexcel 1MA1 (A11, A18) and 9MA0 (2.3).
"""

import random
from dataclasses import replace
from fractions import Fraction
from math import gcd

from pydantic import Field

from app.catalogue import Domain
from app.engine.base import Bounds, Constraint, FieldKind
from app.engine.registry import register
from app.engine.steps import Params, Part
from app.mathematics.parse import parse_equation
from app.mathematics.poly import equation_poly, evaluate, from_roots, poly_text, pretty, sub, to_poly
from app.mathematics.syntax import Equation
from app.problems.spec import Operation, Problem
from app.problems.template import ProblemTemplate
from app.verification.exact import solution_set

FAMILY = "quadratic-roots"
SCENARIO = "SCN-PRACTICE-QUADRATICS"


def steps(*names: str) -> tuple[Operation, ...]:
    """A chain: each step uses the one before."""
    return tuple(Operation(n, (i - 1,) if i else ()) for i, n in enumerate(names))


def text(value: Fraction | int) -> str:
    v = Fraction(value)
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def bracket(root: Fraction | int) -> str:
    """The factor with this root: 3 -> (x - 3), 1/2 -> (2x - 1)."""
    r = Fraction(root)
    return f"({poly_text({k: v for k, v in {1: Fraction(r.denominator), 0: Fraction(-r.numerator)}.items() if v})})"


def solutions(*equations: Equation) -> frozenset[Fraction]:
    """Every solution of any of these equations in x, exactly."""
    found: set[Fraction] = set()
    for e in equations:
        s = solution_set(equation_poly(e, "x"))
        if isinstance(s, str):
            return frozenset()
        found |= s
    return frozenset(found)


def floats(values: frozenset[Fraction] | tuple[Fraction, ...]) -> list[float]:
    return [float(v) for v in sorted(values)]


class RootParams(Params):
    form: int = Field(ge=0, le=4)
    r: int = Field(ge=-9, le=9)
    s: int = Field(ge=-9, le=9)
    a: int = Field(ge=-3, le=5)

    @property
    def roots(self) -> tuple[Fraction, Fraction]:
        return Fraction(self.r), Fraction(self.s)


def usable(forms: int) -> tuple[Constraint, ...]:
    return (
        Constraint("known_form", f"form must be below {forms}", lambda p: p.form < forms),
        Constraint("first_root_not_zero", "r must not be 0", lambda p: p.r != 0),
        Constraint("multiplier_not_zero", "a must not be 0", lambda p: p.a != 0),
    )


class QuadraticTask(ProblemTemplate):
    version = 1
    domain = Domain.ALGEBRA
    default_scenario = SCENARIO
    params_model = RootParams


def pick(rng: random.Random, bounds: Bounds, name: str, *without: int) -> int:
    lo, hi = bounds[name]
    return rng.choice([v for v in range(lo, hi + 1) if v not in without])


# --- 1. solve ---------------------------------------------------------------------------------------------------


@register
class SolveQuadratic(QuadraticTask):
    """Unlike GCSE-FACTORISE, the wording does not say how. (The page still shows the objective, which does: audit F9.)"""

    id = "QUAD-ROOTS-SOLVE"
    title = "Solve a quadratic equation"
    spec_refs = ("A18", "2.3")
    parts = (
        Part("solutions", "ALG-02", "Solve", "Solutions", FieldKind.NUMBER_LIST,
             "Get everything on one side so that the other side is 0. What can you do with the expression?",
             help="Give every solution, separated by commas. Use decimals for fractions"),
    )
    FORMS = ("standard", "rearranged", "leading_coefficient", "common_factor", "difference_of_squares")
    constraints = usable(5)

    def sample(self, rng: random.Random, bounds: Bounds) -> RootParams:
        form = rng.randint(*bounds["form"])
        r, a = pick(rng, bounds, "r", 0), 1
        if form == 2:  # a root of r/a that is a terminating decimal but not a whole number
            a = rng.choice([2, 5])
            r = rng.choice([v for v in range(bounds["r"][0], bounds["r"][1] + 1) if gcd(v, a) == 1])
        s = {3: 0, 4: -r}.get(form)
        return RootParams(form=form, r=r, a=a, s=pick(rng, bounds, "s", 0, r, -r) if s is None else s)

    def problem(self, p: RootParams) -> Problem:
        roots = (Fraction(p.r, p.a), Fraction(p.s))
        q = from_roots(*roots, leading=p.a)
        form = self.FORMS[p.form]
        if form in ("rearranged", "common_factor"):
            left = {2: q[2]}
            equation = f"{pretty(left)} = {pretty(sub(left, q))}"
        else:
            equation = f"{pretty(q)} = 0"
        factors = f"x{bracket(p.r)}" if p.s == 0 else f"{bracket(roots[0])}{bracket(roots[1])}"
        reasoning = {
            "standard": steps("factorise", "zero_product"),
            "rearranged": steps("collect_to_zero", "factorise", "zero_product"),
            "leading_coefficient": steps("factorise_with_leading_coefficient", "zero_product"),
            "common_factor": steps("collect_to_zero", "take_common_factor", "zero_product"),
            "difference_of_squares": steps("factorise_difference_of_squares", "zero_product"),
        }[form]
        start = f"Rearrange to {pretty(q)} = 0. " if len(reasoning) == 3 else ""
        return Problem(
            family=FAMILY, task="solve", form=form, given=(parse_equation(equation),), unknowns=("x",),
            constraints=("two different rational solutions",), built_from="chosen roots", reasoning=reasoning,
            alternatives=(("quadratic_formula",), ("complete_the_square",)), direction="forward",
            reasoning_type="calculate", representation="equation", difficulty=(2, 3, 4, 2, 2)[p.form],
            prompt=f"Solve {equation}.", answers={"solutions": floats(roots)},
            explanations={"solutions": f"{start}{factors} = 0, so x = {text(roots[0])} or x = {text(roots[1])}."},
        )

    def verify(self, p: RootParams, problem: Problem) -> list[str]:
        found = solutions(*problem.given)
        ok = len(found) == 2 and floats(found) == problem.answers["solutions"]
        return [] if ok else [f"the equation has solutions {floats(found)}"]


# --- 2. build an equation from its solutions ----------------------------------------------------------------------


@register
class BuildQuadratic(QuadraticTask):
    id = "QUAD-ROOTS-BUILD"
    title = "Build a quadratic equation from its solutions"
    spec_refs = ("A18", "2.3")
    parts = (
        Part("equation", "ALG-04", "Build the equation", "Quadratic equation", FieldKind.EQUATION,
             "If x = 3 is a solution, which bracket is zero when x = 3?",
             help="Any correct equation is accepted, with or without brackets"),
    )
    FORMS = ("whole_numbers", "fraction", "one_solution")
    constraints = usable(3)

    def sample(self, rng: random.Random, bounds: Bounds) -> RootParams:
        form, r, a = rng.randint(0, 2), pick(rng, bounds, "r", 0), 1
        if form == 1:
            a = rng.choice([2, 3, 4])
            r = rng.choice([v for v in range(bounds["r"][0], bounds["r"][1] + 1) if gcd(v, a) == 1])
        return RootParams(form=form, r=r, a=a, s=r if form == 2 else pick(rng, bounds, "s", 0, r))

    def problem(self, p: RootParams) -> Problem:
        roots = (Fraction(p.r, p.a), Fraction(p.s))
        q = from_roots(*roots, leading=p.a)
        form = self.FORMS[p.form]
        if form == "one_solution":
            prompt = f"A quadratic equation has exactly one solution, x = {text(roots[0])}. Write down a possible equation."
            given = (parse_equation(f"x = {text(roots[0])}"),)
            why = f"The only bracket is {bracket(roots[0])}, so it must appear twice: {bracket(roots[0])}² = 0"
        else:
            prompt = (
                f"A quadratic equation has solutions x = {text(roots[0])} and x = {text(roots[1])}. "
                "Write down a possible equation."
            )
            given = tuple(parse_equation(f"x = {text(r)}") for r in roots)
            why = f"The brackets are {bracket(roots[0])} and {bracket(roots[1])}, so {bracket(roots[0])}{bracket(roots[1])} = 0"
        return Problem(
            family=FAMILY, task="build", form=form, given=given, unknowns=("equation",),
            constraints=("the equation is quadratic", "it has no other solutions"), built_from="chosen roots",
            reasoning={
                "whole_numbers": steps("root_to_factor", "multiply_factors"),
                "fraction": steps("root_to_factor", "clear_fraction", "multiply_factors"),
                "one_solution": steps("root_to_factor", "repeat_factor"),
            }[form],
            alternatives=(("sum_and_product_of_roots",),), direction="backward", reasoning_type="construct",
            representation="roots", difficulty=(3, 4, 3)[p.form], prompt=prompt, answers={"equation": f"{poly_text(q)} = 0"},
            explanations={"equation": f"{why}, which expands to {pretty(q)} = 0. Any multiple of this is also correct."},
        )

    def verify(self, p: RootParams, problem: Problem) -> list[str]:
        wanted, built = solutions(*problem.given), parse_equation(problem.answers["equation"])
        ok = solutions(built) == wanted and max(equation_poly(built, "x")) == 2
        return [] if ok else ["the expected equation does not have exactly the given solutions"]


# --- 3. find an unknown coefficient -------------------------------------------------------------------------------


@register
class FindCoefficient(QuadraticTask):
    id = "QUAD-ROOTS-COEFFICIENT"
    title = "Use a known solution to find a coefficient"
    spec_refs = ("A18", "2.3")
    parts = (
        Part("k", "ALG-05", "Find k", "Value of k", FieldKind.NUMBER,
             "The solution makes the equation true. What happens when you substitute it for x?"),
        Part("other", "ALG-02", "Find the other solution", "The other solution", FieldKind.NUMBER,
             "Put your value of k into the equation, then solve it."),
    )
    FORMS = ("coefficient_of_x", "constant_term")
    constraints = usable(2)

    def sample(self, rng: random.Random, bounds: Bounds) -> RootParams:
        r = pick(rng, bounds, "r", 0)
        return RootParams(form=rng.randint(0, 1), r=r, s=pick(rng, bounds, "s", 0, r, -r), a=1)

    def _template(self, p: RootParams) -> tuple[str, Fraction]:
        q = from_roots(*p.roots)
        if p.form == 0:
            return f"x² + kx {'+' if q[0] > 0 else '-'} {text(abs(q[0]))} = 0", q[1]
        return f"{pretty({2: q[2], 1: q[1]})} + k = 0", q[0]

    def problem(self, p: RootParams) -> Problem:
        equation, k = self._template(p)
        q = from_roots(*p.roots)
        return Problem(
            family=FAMILY, task="find_coefficient", form=self.FORMS[p.form],
            given=(parse_equation(equation.replace("kx", "k*x")), parse_equation(f"x = {p.r}")), unknowns=("k", "other solution"),
            constraints=("two different whole-number solutions", "k is not 0"), built_from="chosen roots",
            reasoning=(Operation("substitute_root"), Operation("solve_linear", (0,)), Operation("factorise", (1,)),
                       Operation("zero_product", (2,))),
            alternatives=(("sum_and_product_of_roots",),), direction="backward", reasoning_type="find_unknown",
            representation="equation", scaffolding=1, difficulty=3,
            prompt=f"The equation {equation}, where k is a constant, has a solution x = {p.r}. "
            "Find the value of k and the other solution.",
            answers={"k": float(k), "other": float(p.s)},
            explanations={
                "k": f"Substituting x = {p.r} into {equation} and solving for k gives k = {text(k)}.",
                "other": f"The equation is {pretty(q)} = 0, or {bracket(p.r)}{bracket(p.s)} = 0, so the other solution is x = {p.s}.",
            },
        )

    def verify(self, p: RootParams, problem: Problem) -> list[str]:
        k, equation = Fraction(problem.answers["k"]), self._template(p)[0]
        filled = parse_equation(equation.replace("k", f"({text(k)})"))
        known = solutions(problem.given[1])
        ok = solutions(filled) == known | {Fraction(problem.answers["other"])} and len(solutions(filled)) == 2
        # k appears once and to the first power, multiplied by a non-zero known value, so no other k can work.
        return [] if ok and equation.count("k") == 1 and 0 not in known else ["k does not give the stated solutions"]


# --- 4. find the mistake --------------------------------------------------------------------------------------------


@register
class FindTheMistake(QuadraticTask):
    id = "QUAD-ROOTS-MISTAKE"
    title = "Find the mistake in a solution"
    spec_refs = ("A18", "2.3")
    LINES = ("Line 1", "Line 2", "Line 3")
    parts = (
        Part("line", "ALG-06", "Find the mistake", "The first mistake is in", FieldKind.CHOICE,
             "Check each line against the one before it. Does it have exactly the same solutions?", options=LINES),
        Part("solutions", "ALG-02", "Solve it correctly", "Correct solutions", FieldKind.NUMBER_LIST,
             "Start again from the last correct line.", help="Give every solution, separated by commas"),
    )
    FORMS = ("sign_of_root", "divided_by_x", "product_not_zero", "wrong_factor_signs")
    constraints = usable(4)

    def sample(self, rng: random.Random, bounds: Bounds) -> RootParams:
        form = rng.randint(0, 3)
        if form == 1:  # a·x² = a·r·x, with r positive to keep the check line readable
            return RootParams(form=form, r=rng.randint(2, bounds["r"][1]), s=0, a=rng.randint(2, bounds["a"][1]))
        r = pick(rng, bounds, "r", 0)
        return RootParams(form=form, r=r, s=pick(rng, bounds, "s", 0, r, -r), a=1)

    def _working(self, p: RootParams) -> tuple[str, list[tuple[str, tuple[str, ...]]], str]:
        """(equation, [(line as printed, its equations; empty for a remark)], what went wrong)"""
        q = from_roots(*p.roots)
        r, s = p.roots
        factors = f"{bracket(r)}{bracket(s)}"

        def either(*equations: str) -> tuple[str, tuple[str, ...]]:
            return " or ".join(equations), equations

        def zero(root: Fraction) -> str:
            return f"{bracket(root)[1:-1]} = 0"

        match self.FORMS[p.form]:
            case "sign_of_root":
                return f"{pretty(q)} = 0", [
                    either(f"{factors} = 0"), either(zero(r), zero(s)), either(f"x = {-p.r}", f"x = {-p.s}"),
                ], f"{zero(r)} gives x = {p.r}, not x = {-p.r}. The signs of both solutions are wrong."
            case "divided_by_x":
                a, k = p.a, p.r
                return f"{a}x² = {a * k}x", [
                    either(f"x² = {k}x"), either(f"x = {k}"),
                    (f"Check: {a} × {k}² = {a * k * k} and {a * k} × {k} = {a * k * k}", ()),
                ], "Dividing by x is only allowed if x is not 0, and x = 0 is a solution. The check cannot reveal a missing solution."
            case "product_not_zero":
                c, b = -q[0], q[1]
                inner = bracket(-b)
                return f"{pretty({2: q[2], 1: b})} = {text(c)}", [
                    either(f"x{inner} = {text(c)}"), either(f"x = {text(c)}", f"{inner[1:-1]} = {text(c)}"),
                    either(f"x = {text(c)}", f"x = {text(c - b)}"),
                ], f"A product can be split into two equations only when it equals 0, not {text(c)}."
            case _:
                return f"{pretty(q)} = 0", [
                    either(f"{bracket(-r)}{bracket(-s)} = 0"), either(zero(-r), zero(-s)), either(f"x = {-p.r}", f"x = {-p.s}"),
                ], f"The numbers multiply to {text(q[0])}, but the x terms add to {pretty({1: -q[1]})} instead of {pretty({1: q[1]})}."

    def problem(self, p: RootParams) -> Problem:
        equation, lines, why = self._working(p)
        form = self.FORMS[p.form]
        first_wrong = {"sign_of_root": 3, "divided_by_x": 2, "product_not_zero": 2, "wrong_factor_signs": 1}[form]
        r, s = p.roots
        factors = f"x{bracket(r)}" if s == 0 else f"{bracket(r)}{bracket(s)}"
        printed = "\n".join(f"{name}: {line}" for name, (line, _) in zip(self.LINES, lines, strict=True))
        return Problem(
            family=FAMILY, task="find_mistake", form=form,
            given=(parse_equation(equation), *(parse_equation(e) for _, es in lines for e in es)),
            unknowns=("mistaken line", "x"), constraints=("exactly one line does not follow from the line before",),
            built_from="chosen roots and a chosen mistake",
            reasoning=(Operation("compare_lines"), Operation(f"recognise_{form}", (0,)), Operation("correct_and_solve", (1,))),
            alternatives=(("solve_first", "compare_answers"),), direction="backward", reasoning_type="find_error",
            representation="worked_solution", scaffolding=1, difficulty=3,
            prompt=f"A student is solving {equation}. Here is their working.\n{printed}\n"
            "Which line contains the first mistake, and what are the correct solutions?",
            answers={"line": self.LINES[first_wrong - 1], "solutions": floats((r, s))},
            explanations={"line": f"{self.LINES[first_wrong - 1]}. {why}",
                          "solutions": f"{factors} = 0, so x = {text(r)} or x = {text(s)}."},
        )

    def verify(self, p: RootParams, problem: Problem) -> list[str]:
        equation, lines, _ = self._working(p)
        true = previous = solutions(parse_equation(equation))
        broken = []
        for name, (_, equations) in zip(self.LINES, lines, strict=True):
            now = solutions(*(parse_equation(e) for e in equations)) if equations else previous
            if now != previous:
                broken.append(name)
            previous = now
        wrong = [] if broken == [problem.answers["line"]] else [f"lines that do not follow: {broken}"]
        return wrong + ([] if floats(true) == problem.answers["solutions"] else ["wrong solutions"])


# --- 5. find a curve from its features -------------------------------------------------------------------------------


class CurveParams(RootParams):
    t: int = Field(ge=-5, le=5)  # x-coordinate of the extra point; 0 is the y-intercept


@register
class CurveFromRoots(QuadraticTask):
    id = "QUAD-ROOTS-CURVE"
    title = "Find a quadratic curve from where it crosses the axes"
    spec_refs = ("A11", "2.3")
    params_model = CurveParams
    parts = (
        Part("curve", "ALG-07", "Find the equation", "y =", FieldKind.EXPRESSION,
             "The x-axis crossings give two brackets. What must they be multiplied by to fit the other point?",
             help="Any equivalent form is accepted"),
    )
    FORMS = ("y_intercept", "another_point")
    constraints = usable(2)

    def sample(self, rng: random.Random, bounds: Bounds) -> CurveParams:
        form = rng.randint(0, 1)
        r = pick(rng, bounds, "r", 0)
        s = pick(rng, bounds, "s", 0, r)
        # a = 1 is left out: the extra point has to be needed.
        a = rng.choice([v for v in range(bounds["a"][0], 4) if v not in (0, 1)])
        return CurveParams(form=form, r=r, s=s, a=a, t=pick(rng, bounds, "t", 0, r, s) if form else 0)

    def problem(self, p: CurveParams) -> Problem:
        q = from_roots(*p.roots, leading=p.a)
        y = evaluate(q, p.t)
        r, s = sorted((p.r, p.s))
        where = f"passes through ({p.t}, {text(y)})" if p.form else f"crosses the y-axis at (0, {text(y)})"
        product = evaluate(from_roots(*p.roots), p.t)
        return Problem(
            family=FAMILY, task="find_curve", form=self.FORMS[p.form],
            given=tuple(parse_equation(e) for e in (f"x = {r}", f"x = {s}", f"x = {p.t}", f"y = {text(y)}")),
            unknowns=("curve",), constraints=("the extra point is not on the x-axis", "the multiplier is not 1"),
            built_from="chosen roots and multiplier",
            reasoning=(Operation("root_to_factor"),
                       Operation("read_intercept" if p.form == 0 else "substitute_point"),
                       Operation("find_multiplier", (0, 1)), Operation("multiply_factors", (0, 2))),
            alternatives=(("three_simultaneous_equations",),), direction="backward", reasoning_type="construct",
            representation="graph_features", difficulty=4,
            prompt=f"A quadratic curve crosses the x-axis at ({r}, 0) and ({s}, 0), and {where}. Find the equation of the curve.",
            answers={"curve": poly_text(q)},
            explanations={
                "curve": f"The crossings give y = a{bracket(r)}{bracket(s)}. At x = {p.t}, {pretty({1: product}, 'a')} = {text(y)}{'' if product == 1 else f', so a = {p.a}'}. "
                f"The curve is y = {p.a if p.a != -1 else '-'}{bracket(r)}{bracket(s)} = {pretty(q)}."
            },
        )

    def verify(self, p: CurveParams, problem: Problem) -> list[str]:
        r, s, t, y = (next(iter(solution_set(equation_poly(e, "y" if i == 3 else "x")))) for i, e in enumerate(problem.given))
        curve = to_poly(parse_equation(f"y = {problem.answers['curve']}").rhs, "x")
        fits = [evaluate(curve, x) for x in (r, s, t)] == [0, 0, y]
        # Three points with different x-values fix a quadratic, so a curve that fits is the only one.
        return [] if fits and len({r, s, t}) == 3 and y != 0 and max(curve) == 2 else ["the curve does not fit the given points"]


@register
class CurveFromRootsV2(CurveFromRoots):
    """v1 was rated 4. It connects two ideas, brackets and then the multiplier, which makes it a 3."""

    version = 2

    def problem(self, p: CurveParams) -> Problem:
        return replace(super().problem(p), difficulty=3)
