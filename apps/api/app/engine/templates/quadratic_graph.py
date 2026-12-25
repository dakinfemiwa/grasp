"""One family, four tasks: a quadratic and its graph, read in both directions.

Turning points and crossings are chosen on whole grid points, so everything asked for can be read exactly. `verify`
rebuilds each curve from the plotted points and works only from that. The graph's table holds the same points, so
nothing here needs eyesight. spec_refs cite Edexcel 1MA1 (A11, A12, A18) and 9MA0 (2.3, 2.7).
"""

import random
from fractions import Fraction
from itertools import permutations

from pydantic import Field

from app.catalogue import Domain
from app.engine.base import Bounds, Constraint, FieldKind
from app.engine.registry import register
from app.engine.steps import Params, Part
from app.engine.templates.quadratic_family import bracket, floats, solutions
from app.mathematics.graph import X_LIMIT, Y_LIMIT, Graph, graph, height
from app.mathematics.parse import parse_equation
from app.mathematics.poly import Poly, add, derivative, evaluate, from_roots, mul, poly_text, pretty, scale, sub, to_poly
from app.mathematics.syntax import Equation
from app.problems.spec import Operation, Problem
from app.problems.template import ProblemTemplate

FAMILY = "quadratic-graph"
SCENARIO = "SCN-PRACTICE-QUADRATIC-GRAPHS"
EDGE = X_LIMIT - 1  # features stay at least one square inside the axes
TOP = Y_LIMIT - 1


def vertex_form(a: int, h: int, k: int) -> Poly:
    """a(x - h)² + k"""
    return add(from_roots(h, h, leading=a), {0: Fraction(k)} if k else {})


def times(a: int) -> str:
    """A multiplier in front of a bracket: 1 -> "", -1 -> "-", 2 -> "2"."""
    return {1: "", -1: "-"}.get(a, str(a))


def printed_vertex_form(a: int, h: int, k: int) -> str:
    return f"{times(a)}{bracket(h)}²" + (f" {'+' if k > 0 else '-'} {abs(k)}" if k else "")


def read_curve(g: Graph) -> Poly:
    """The quadratic through three plotted points. Raises if any other plotted point is not on it."""
    chosen = g.table[:3]
    curve: Poly = {}
    for i, (xi, yi) in enumerate(chosen):
        part: Poly = {0: Fraction(yi)} if yi else {}
        for j, (xj, _) in enumerate(chosen):
            if i != j:
                part = scale(mul(part, from_roots(xj)), Fraction(1, xi - xj))
        curve = add(curve, part)
    if any(height(curve, x) != y for x, y in (*g.table, *g.curve)):
        raise ValueError("the plotted points are not all on one quadratic")
    return curve


def turning_point(q: Poly) -> tuple[Fraction, Fraction]:
    slope = derivative(q)
    x = -slope.get(0, Fraction(0)) / slope[1]
    return x, evaluate(q, x)


def crossings(q: Poly, height: Fraction | int = 0) -> frozenset[Fraction]:
    return solutions(parse_equation(f"{poly_text(q)} = {height}"))


def general_form(q: Poly) -> str:
    """ax² + bx + c with zeros kept, so that a 0 coefficient does not look like a different structure."""
    return " + ".join(f"({q.get(d, 0)}){x}" for d, x in ((2, "x^2"), (1, "x"), (0, "")))


def on_graph(q: Poly) -> Equation:
    """The relationship the picture shows. It is recorded for comparison and never printed."""
    return parse_equation(f"y = {general_form(q)}")


def plotted(x: Fraction | int, y: Fraction | int) -> bool:
    """Whether a point is on a grid corner inside the axes, so that it can be read exactly."""
    return Fraction(x).denominator == Fraction(y).denominator == 1 and abs(x) <= X_LIMIT and abs(y) <= Y_LIMIT


class GraphParams(Params):
    form: int = Field(ge=0, le=2)
    a: int = Field(ge=-3, le=3)
    h: int = Field(ge=-6, le=6)  # x-coordinate of the turning point


class CrossingParams(GraphParams):
    d: int = Field(ge=1, le=3)  # distance from the turning point to each crossing

    @property
    def roots(self) -> tuple[int, int]:
        return self.h - self.d, self.h + self.d

    @property
    def curve(self) -> Poly:
        return from_roots(*self.roots, leading=self.a)

    @property
    def k(self) -> int:
        return -self.a * self.d**2


def common(forms: int) -> tuple[Constraint, ...]:
    return (
        Constraint("known_form", f"form must be below {forms}", lambda p: p.form < forms),
        Constraint("multiplier_not_zero", "a must not be 0", lambda p: p.a != 0),
    )


FITS = Constraint(
    "fits_on_the_axes", "crossings and turning point must be inside the axes",
    lambda p: abs(p.h) + p.d <= EDGE and abs(p.k) <= TOP,
)


def choose(rng: random.Random, bounds: Bounds, name: str, lo: int, hi: int, *without: int) -> int:
    low, high = bounds[name]
    return rng.choice([v for v in range(max(lo, low), min(hi, high) + 1) if v not in without])


def crossing_shape(rng: random.Random, bounds: Bounds, *without_h: int) -> dict[str, int]:
    """Choose the distance first, then a multiplier and position that keep the curve on the axes."""
    d = choose(rng, bounds, "d", 1, 3)
    steepest = TOP // d**2
    a = choose(rng, bounds, "a", -steepest, steepest, 0)
    return {"d": d, "a": a, "h": choose(rng, bounds, "h", d - EDGE, EDGE - d, *without_h)}


class GraphTask(ProblemTemplate):
    version = 1
    domain = Domain.ALGEBRA
    default_scenario = SCENARIO


# --- 1. read the features ---------------------------------------------------------------------------------------


@register
class ReadGraph(GraphTask):
    id = "QUAD-GRAPH-READ"
    title = "Read a quadratic graph"
    spec_refs = ("A11", "2.3")
    params_model = CrossingParams
    parts = (
        Part("crossings", "ALG-08", "Read the crossings", "x-values where the curve crosses the x-axis",
             FieldKind.NUMBER_LIST, "On the x-axis, y is 0. Where does the curve meet it?",
             help="Give both, separated by commas"),
        Part("turning_x", "ALG-08", "Read the turning point: x", "Turning point: x-coordinate", FieldKind.NUMBER,
             "The curve is symmetrical, so its turning point is halfway between the crossings."),
        Part("turning_y", "ALG-08", "Read the turning point: y", "Turning point: y-coordinate", FieldKind.NUMBER,
             "Read across from the lowest or highest point of the curve to the y-axis."),
    )
    constraints = (*common(1), FITS)

    def sample(self, rng: random.Random, bounds: Bounds) -> CrossingParams:
        return CrossingParams(form=0, **crossing_shape(rng, bounds))

    def problem(self, p: CrossingParams) -> Problem:
        r, s = p.roots
        kind = "lowest" if p.a > 0 else "highest"
        return Problem(
            family=FAMILY, task="read_features", form="crossings_and_turning_point", given=(on_graph(p.curve),),
            unknowns=("crossings", "turning point"), constraints=("every feature is on a grid corner",),
            built_from="chosen turning point and crossings",
            reasoning=(Operation("read_crossings"), Operation("read_turning_point")),
            alternatives=(("read_crossings", "use_symmetry"),), direction="forward", reasoning_type="calculate",
            representation="graph", scaffolding=1, difficulty=2,
            prompt="The graph shows a quadratic curve. Write down the x-values where it crosses the x-axis, "
            "and the coordinates of its turning point.",
            answers={"crossings": [float(r), float(s)], "turning_x": float(p.h), "turning_y": float(p.k)},
            explanations={
                "crossings": f"The curve meets the x-axis at ({r}, 0) and ({s}, 0), so x = {r} and x = {s}.",
                "turning_x": f"The {kind} point is halfway between the crossings, at x = {p.h}.",
                "turning_y": f"At x = {p.h} the curve is at y = {p.k}, so the turning point is ({p.h}, {p.k}).",
            },
            figures=(graph(p.curve),),
        )

    def verify(self, p: CrossingParams, problem: Problem) -> list[str]:
        q = read_curve(problem.figures[0])
        found, (x, y), a = crossings(q), turning_point(q), problem.answers
        ok = len(found) == 2 and floats(found) == a["crossings"] and (float(x), float(y)) == (a["turning_x"], a["turning_y"])
        return [] if ok and plotted(x, y) and all(plotted(r, 0) for r in found) else ["the features are not the ones plotted"]


# --- 2. solve an equation from the graph --------------------------------------------------------------------------


class HeightParams(GraphParams):
    e: int = Field(ge=1, le=4)  # distance from the turning point to each solution
    c: int = Field(ge=-9, le=9)  # the height at which the curve is read

    @property
    def k(self) -> int:
        return self.c - self.a * self.e**2

    @property
    def curve(self) -> Poly:
        return vertex_form(self.a, self.h, self.k)


@register
class SolveFromGraph(GraphTask):
    id = "QUAD-GRAPH-SOLVE"
    title = "Solve an equation using a graph"
    spec_refs = ("A11", "A18", "2.3")
    params_model = HeightParams
    parts = (
        Part("solutions", "ALG-09", "Solve using the graph", "Solutions", FieldKind.NUMBER_LIST,
             "Which height on the graph does the equation ask about? Find every point of the curve at that height.",
             help="Give every solution, separated by commas"),
    )
    FORMS = ("given_height", "rearrange_to_match")
    constraints = (
        *common(2),
        Constraint("height_not_zero", "c must not be 0", lambda p: p.c != 0),
        Constraint("fits_on_the_axes", "solutions and turning point must be inside the axes",
                   lambda p: abs(p.h) + p.e <= EDGE and abs(p.k) <= TOP),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> HeightParams:
        form, e = rng.randint(0, 1), choose(rng, bounds, "e", 1, 4)
        steepest = 2 * TOP // e**2  # the curve may run from the bottom of the axes to the top
        a = choose(rng, bounds, "a", -steepest, steepest, 0)
        rise = a * e**2
        return HeightParams(form=form, a=a, e=e, h=choose(rng, bounds, "h", e - EDGE, EDGE - e),
                            c=choose(rng, bounds, "c", max(-TOP, rise - TOP), min(TOP, rise + TOP), 0))

    def problem(self, p: HeightParams) -> Problem:
        q, form = p.curve, self.FORMS[p.form]
        r, s = p.h - p.e, p.h + p.e
        read = f"The curve is at height {p.c} at ({r}, {p.c}) and ({s}, {p.c}), so x = {r} or x = {s}."
        if form == "given_height":
            prompt = f"The graph shows y = f(x). Use the graph to solve f(x) = {p.c}."
            given = (on_graph(q), parse_equation(f"y = {p.c}"))
            why = f"f(x) = {p.c} asks where y is {p.c}. {read}"
            reasoning = (Operation("equation_to_height"), Operation("read_at_height", (0,)))
        else:
            left = sub(q, {0: Fraction(p.c)})
            prompt = f"The graph shows y = {pretty(q)}. Use the graph to solve {pretty(left)} = 0."
            given = (on_graph(q), parse_equation(f"{general_form(left)} = 0"))
            change = f"Add {p.c} to" if p.c > 0 else f"Subtract {-p.c} from"
            why = f"{change} both sides: {pretty(q)} = {p.c}. The left side is now the curve. {read}"
            reasoning = (Operation("rearrange_to_known_curve"), Operation("equation_to_height", (0,)),
                         Operation("read_at_height", (1,)))
        return Problem(
            family=FAMILY, task="solve_from_graph", form=form, given=given, unknowns=("x",),
            constraints=("both solutions are on grid corners", "the height is not 0"),
            built_from="chosen turning point, solutions and height", reasoning=reasoning,
            alternatives=() if p.form == 0 else (("factorise", "zero_product"),), direction="forward",
            reasoning_type="calculate", representation="graph", difficulty=(2, 4)[p.form], prompt=prompt,
            answers={"solutions": [float(r), float(s)]}, explanations={"solutions": why}, figures=(graph(q),),
        )

    def verify(self, p: HeightParams, problem: Problem) -> list[str]:
        q, asked = read_curve(problem.figures[0]), problem.given[1]
        if p.form == 0:
            level = evaluate(to_poly(asked.rhs, "x"), 0)
            found = crossings(q, level)
        else:
            gap = sub(q, to_poly(asked.lhs, "x"))  # must be a constant, or the graph would be no help
            if set(gap) != {0}:
                return ["the equation does not match the graph"]
            level, found = gap[0], solutions(asked)
        ok = len(found) == 2 and floats(found) == problem.answers["solutions"] and level != 0
        return [] if ok and all(plotted(x, level) for x in found) else [f"the graph gives {floats(found)}"]


# --- 3. match an equation to its graph ------------------------------------------------------------------------------


class MatchParams(CrossingParams):
    order: int = Field(ge=0, le=23)  # which way round the four graphs are


@register
class MatchGraph(GraphTask):
    """The other three graphs are the usual slips: signs of the crossings, which way up, and both."""

    id = "QUAD-GRAPH-MATCH"
    title = "Match a quadratic equation to its graph"
    spec_refs = ("A11", "A12", "2.3", "2.7")
    params_model = MatchParams
    LABELS = ("Graph A", "Graph B", "Graph C", "Graph D")
    parts = (
        Part("graph", "ALG-10", "Match the graph", "The matching graph", FieldKind.CHOICE,
             "First decide which way up the curve is. Then find one point it must pass through.", options=LABELS),
    )
    FORMS = ("factorised", "completed_square", "expanded")
    constraints = (
        *common(3), FITS,
        Constraint("graphs_differ", "h must not be 0, or two graphs would be the same", lambda p: p.h != 0),
        Constraint("crossings_not_zero", "the curve must not pass through the origin", lambda p: abs(p.h) != p.d),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> MatchParams:
        shape = crossing_shape(rng, bounds, 0)
        if abs(shape["h"]) == shape["d"]:  # through the origin: move one square further out, or in if there is no room
            further = shape["h"] + (1 if shape["h"] > 0 else -1)
            shape["h"] = further if abs(further) + shape["d"] <= EDGE else 2 * shape["h"] - further
        return MatchParams(form=rng.randint(0, 2), order=rng.randint(*bounds["order"]), **shape)

    def problem(self, p: MatchParams) -> Problem:
        r, s = p.roots
        form = self.FORMS[p.form]
        right = {
            "factorised": f"{times(p.a)}{bracket(r)}{bracket(s)}",
            "completed_square": printed_vertex_form(p.a, p.h, p.k),
            "expanded": pretty(p.curve),
        }[form]
        curves = (p.curve, from_roots(-r, -s, leading=p.a), scale(p.curve, Fraction(-1)), from_roots(-r, -s, leading=-p.a))
        order = list(permutations(range(4)))[p.order]
        answer = self.LABELS[order.index(0)]
        opens = f"The x² term is {'positive' if p.a > 0 else 'negative'}, so the curve has a {'lowest' if p.a > 0 else 'highest'} point."
        crossing = f"y = 0 when x = {r} or x = {s}"
        finish = {
            "factorised": f"{crossing}, so it crosses the x-axis there.",
            "completed_square": f"The bracket is 0 when x = {p.h}, so the turning point is ({p.h}, {p.k}).",
            "expanded": f"It factorises to {times(p.a)}{bracket(r)}{bracket(s)}, so {crossing}.",
        }[form]
        locate = {
            "factorised": ("zero_product", "match_crossings"),
            "completed_square": ("turning_point_from_square", "match_turning_point"),
            "expanded": ("factorise", "zero_product", "match_crossings"),
        }[form]
        chain = tuple(Operation(name, (i,) if i else ()) for i, name in enumerate(locate))
        last = chain[-1]
        reasoning = (Operation("shape_from_leading_sign"), *chain[:-1], Operation(last.name, (0, *last.uses)))
        return Problem(
            family=FAMILY, task="match_graph", form=form, given=(parse_equation(f"y = {right}"),), unknowns=("graph",),
            constraints=("exactly one graph matches",), built_from="chosen crossings and three usual slips",
            reasoning=reasoning, alternatives=(("substitute_values", "compare_points"),), direction="forward",
            reasoning_type="match", representation="graph", difficulty=(2, 3, 3)[p.form],
            prompt=f"Which graph shows y = {right}?", answers={"graph": answer},
            explanations={"graph": f"{opens} {finish} That is {answer}."},
            figures=tuple(graph(curves[i], label) for i, label in zip(order, self.LABELS, strict=True)),
        )

    def verify(self, p: MatchParams, problem: Problem) -> list[str]:
        wanted = to_poly(problem.given[0].rhs, "x")
        matching = [g.label for g in problem.figures if read_curve(g) == wanted]
        different = len({g.table for g in problem.figures}) == len(self.LABELS)
        return [] if matching == [problem.answers["graph"]] and different else [f"matching graphs: {matching}"]


# --- 4. find the equation from the graph -----------------------------------------------------------------------------


class EquationParams(GraphParams):
    d: int = Field(ge=0, le=3)  # 0 when the curve does not cross the x-axis
    lift: int = Field(ge=-8, le=8)  # height of the turning point; only used when d is 0

    @property
    def k(self) -> int:
        return -self.a * self.d**2 if self.d else self.lift


@register
class EquationFromGraph(GraphTask):
    id = "QUAD-GRAPH-EQUATION"
    title = "Find the equation of a quadratic graph"
    spec_refs = ("A11", "A12", "2.3", "2.7")
    params_model = EquationParams
    parts = (
        Part("curve", "ALG-07", "Find the equation", "y =", FieldKind.EXPRESSION,
             "Which points can you read exactly? Write the form they give you, then use one more point to find the multiplier.",
             help="Any equivalent form is accepted"),
    )
    FORMS = ("from_crossings", "from_turning_point")
    constraints = (
        *common(2), FITS,
        Constraint("form_fits_curve", "only a curve with crossings can use them", lambda p: (p.form == 0) == (p.d > 0)),
        Constraint("no_unused_height", "lift must be 0 when there are crossings", lambda p: not (p.d and p.lift)),
        Constraint("no_crossings", "without crossings, the curve must stay on one side of the x-axis",
                   lambda p: p.d > 0 or p.a * p.lift > 0),
        Constraint("next_point_fits", "the point beside the turning point must be inside the axes",
                   lambda p: p.d > 0 or abs(p.lift + p.a) <= TOP),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> EquationParams:
        if rng.randint(0, 1) == 0:
            d = choose(rng, bounds, "d", 1, 3)
            steepest = TOP // d**2
            a = choose(rng, bounds, "a", -steepest, steepest, 0)
            return EquationParams(form=0, d=d, a=a, lift=0, h=choose(rng, bounds, "h", d - EDGE, EDGE - d))
        a = choose(rng, bounds, "a", -3, 3, 0)
        size = rng.randint(1, TOP - abs(a))
        return EquationParams(form=1, d=0, a=a, lift=size if a > 0 else -size, h=choose(rng, bounds, "h", -6, 6))

    def problem(self, p: EquationParams) -> Problem:
        form, q = self.FORMS[p.form], vertex_form(p.a, p.h, p.k)
        if form == "from_crossings":
            r, s = p.h - p.d, p.h + p.d
            tidy = f"{times(p.a)}{bracket(r)}{bracket(s)}"
            why = (f"The curve crosses the x-axis at {r} and {s}, so y = a{bracket(r)}{bracket(s)}. "
                   f"It passes through ({p.h}, {p.k}), so {pretty({1: Fraction(-p.d**2)}, 'a')} = {p.k} and a = {p.a}.")
            reasoning = (Operation("read_crossings"), Operation("root_to_factor", (0,)), Operation("read_point"),
                         Operation("find_multiplier", (1, 2)), Operation("write_equation", (1, 3)))
        else:
            tidy = printed_vertex_form(p.a, p.h, p.k)
            general = printed_vertex_form(1, p.h, p.k)
            why = (f"The turning point is ({p.h}, {p.k}), so y = a{general}. It passes through "
                   f"({p.h + 1}, {p.k + p.a}), so a {'+' if p.k > 0 else '-'} {abs(p.k)} = {p.k + p.a} and a = {p.a}.")
            reasoning = (Operation("read_turning_point"), Operation("turning_point_to_square", (0,)), Operation("read_point"),
                         Operation("find_multiplier", (1, 2)), Operation("write_equation", (1, 3)))
        return Problem(
            family=FAMILY, task="find_equation", form=form, given=(on_graph(q),), unknowns=("curve",),
            constraints=("the curve crosses the x-axis twice" if p.d else "the curve does not cross the x-axis",),
            built_from="chosen turning point and multiplier", reasoning=reasoning,
            alternatives=(("three_simultaneous_equations",),), direction="backward", reasoning_type="construct",
            representation="graph",
            difficulty=2 if p.a == 1 else 3,  # one idea (features to brackets), or two (then the multiplier)
            prompt="The graph shows a quadratic curve. Find the equation of the curve.",
            answers={"curve": poly_text(q)},
            explanations={"curve": f"{why} The curve is y = {tidy}" + ("." if tidy == pretty(q) else f" = {pretty(q)}.")},
            figures=(graph(q),),
        )

    def verify(self, p: EquationParams, problem: Problem) -> list[str]:
        q = read_curve(problem.figures[0])
        answer = to_poly(parse_equation(f"y = {problem.answers['curve']}").rhs, "x")
        readable = plotted(*turning_point(q)) and len(problem.figures[0].table) >= 3
        crossing_count = 2 if problem.form == "from_crossings" else 0
        return [] if q == answer and readable and len(crossings(q)) == crossing_count else ["the equation does not fit the graph"]
