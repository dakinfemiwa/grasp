"""Answers re-derived from the PRINTED question by a separate route (SymPy, test-only).

The engine's own check marks a template's answer with that same template, so a wrong formula would pass it.
Nothing here may call a template's own methods or read its parameters.
"""

import os
import re

import pytest
import sympy as sp
from sympy.parsing.sympy_parser import implicit_multiplication, parse_expr, standard_transformations

from app.engine import generate
from app.engine.registry import latest_templates
from app.engine.steps import StepTemplate

SEEDS = range(int(os.environ.get("ANSWER_SEEDS", "300")))  # raise it for an evaluation run
x, y, n = sp.symbols("x y n")


def read(text: str) -> sp.Expr:
    text = text.replace("²", "**2").replace("³", "**3").replace("^", "**")
    return parse_expr(text, {"x": x, "y": y, "n": n}, (*standard_transformations, implicit_multiplication))


def exact(value: float) -> sp.Rational:
    return sp.Rational(value)  # SymPy treats 7 and 7.0 as different


def same(a, b) -> bool:
    return sp.expand(a - b) == 0


def differentiate(prompt, a):
    curve, at = re.fullmatch(r"A curve has equation y = (.+)\. Find dy/dx .* where x = (-?\d+)\.", prompt).groups()
    slope = sp.diff(read(curve), x)
    return same(read(a["derivative"]), slope) and slope.subs(x, int(at)) == exact(a["gradient"])


def integrate(prompt, a):
    f, top = re.fullmatch(r"Find the indefinite integral of (.+), then .* from x = 1 to x = (\d+)\.", prompt).groups()
    body = a["integral"].removesuffix(" + c")
    return body != a["integral"] and same(sp.diff(read(body), x), read(f)) and sp.integrate(read(f), (x, 1, int(top))) == exact(a["area"])


def logs(prompt, a):
    base, number, base2, target = map(
        int, re.search(r"log base (\d+) of (\d+)\. Then solve (\d+)\^x = (\d+),", prompt).groups()
    )
    rounded = float(f"{float(sp.log(target, base2)):.3g}")
    return base == base2 and base ** int(a["log_value"]) == number and rounded == a["x"]


def arithmetic(prompt, a):
    terms = [int(t) for t in re.search(r"begins ([-\d, ]+)\.", prompt)[1].split(",")]
    count = int(re.search(r"term number (\d+)", prompt)[1])
    assert len({v - u for u, v in zip(terms, terms[1:], strict=False)}) == 1
    listed = [terms[0] + i * (terms[1] - terms[0]) for i in range(count)]
    nth = read(a["nth"])
    return all(nth.subs(n, i + 1) == t for i, t in enumerate(listed)) and (a["term"], a["total"]) == (listed[-1], sum(listed))


def factorise(prompt, a):
    quadratic = read(re.search(r"then solve (.+) = 0\.", prompt)[1])
    return same(read(a["factorised"]), quadratic) and sorted(sp.solve(quadratic, x)) == sorted(map(exact, a["solutions"]))


def simultaneous(prompt, a):
    sides = [e.split(" = ") for e in re.search(r"equations (.+) and (.+)\.", prompt).groups()]
    return sp.solve([read(left) - read(right) for left, right in sides], [x, y]) == {x: exact(a["x"]), y: exact(a["y"])}


def triangle(prompt, a):
    p, q = map(int, re.search(r"PQ = (\d+) cm and QR = (\d+) cm", prompt).groups())
    true = (sp.sqrt(p**2 + q**2), sp.deg(sp.atan(sp.Rational(q, p))))
    return all(abs(float(e) - g) <= 0.0500001 for e, g in zip(true, (a["hypotenuse"], a["angle"]), strict=True))


def percent(prompt, a):
    price, rate, reduced, sale = map(
        sp.Rational, re.search(r"costs £(\d+) and .* up by (\d+)%.* costs £(\d+) after a (\d+)%", prompt).groups()
    )
    multiplier = 1 + rate / 100
    new, original = price * multiplier, reduced / (1 - sale / 100)
    printed = {float(v) for v in re.findall(r"\d+(?:\.\d+)?", prompt)}
    return (
        [float(multiplier), float(new), float(original)] == pytest.approx([a["multiplier"], a["new_price"], a["original"]])
        and not {float(new), float(original)} & printed
    )


READERS = {
    "AL-DIFFERENTIATE": differentiate, "AL-INTEGRATE": integrate, "AL-LOGS": logs, "AL-ARITHMETIC": arithmetic,
    "GCSE-FACTORISE": factorise, "GCSE-SIMULTANEOUS": simultaneous, "GCSE-TRIANGLE": triangle, "GCSE-PERCENT": percent,
}
STEPPED = [t for t in latest_templates() if isinstance(t, StepTemplate)]


@pytest.mark.parametrize("template", STEPPED, ids=lambda t: t.id)
def test_answers_agree_with_the_printed_question(template):
    check = READERS[template.id]  # a new step template needs a reader here
    for seed in SEEDS:
        question = generate(template, seed)
        seen = (question.figures,) if question.figures else ()  # a diagram is part of what the student is given
        assert check(question.prompt, question.expected_answer, *seen), (seed, question.prompt, question.expected_answer)


# --- the quadratic family: solved again from the printed words ------------------------------------------------------


def roots_of(expression) -> list:
    return sorted(sp.roots(sp.Poly(expression, x)))


def solve_task(prompt, a):
    left, right = re.fullmatch(r"Solve (.+) = (.+)\.", prompt).groups()
    found = roots_of(read(left) - read(right))
    return len(found) == 2 and found == sorted(map(sp.nsimplify, a["solutions"]))


def build_task(prompt, a):
    given = sorted(sp.Rational(v) for v in re.findall(r"x = (-?\d+(?:/\d+)?)", prompt))
    left, right = a["equation"].split(" = ")
    assert len(given) == (1 if "exactly one" in prompt else 2)
    return roots_of(read(left) - read(right)) == given and sp.degree(read(left), x) == 2


def coefficient_task(prompt, a):
    k = sp.Symbol("k")
    left, known, = re.search(r"equation (.+) = 0, where k .* solution x = (-?\d+)\.", prompt).groups()
    f = parse_expr(left.replace("²", "**2").replace("kx", "k*x"), {"x": x, "k": k},
                   (*standard_transformations, implicit_multiplication))
    (value,) = sp.solve(f.subs(x, int(known)), k)
    others = [r for r in roots_of(f.subs(k, value)) if r != int(known)]
    return value == exact(a["k"]) and others == [exact(a["other"])]


def mistake_task(prompt, a):
    question, rest = re.match(r"A student is solving (.+)\. Here is their working\.\n(.+)\nWhich", prompt, re.S).groups()

    def solved(line):
        found = set()
        for part in line.split(" or "):
            left, right = part.split(" = ")
            found |= set(sp.roots(sp.Poly(read(left) - read(right), x)))
        return found

    before, first = solved(question), None
    for line in rest.split("\n"):
        name, body = line.split(": ", 1)
        if body.startswith("Check"):  # a true statement about numbers, not a step
            assert [read(e.split(" = ")[0].replace("×", "*")) == read(e.split(" = ")[1]) for e in body[7:].split(" and ")] == [True] * 2
            continue
        if solved(body) != before and first is None:
            first = name
        before = solved(body)
    return first == a["line"] and sorted(solved(question)) == sorted(map(exact, a["solutions"]))


def curve_task(prompt, a):
    points = [(int(u), int(v)) for u, v in re.findall(r"\((-?\d+), (-?\d+)\)", prompt)]
    return len(points) == 3 and same(sp.interpolate(points, x), read(a["curve"]))


READERS |= {
    "QUAD-ROOTS-SOLVE": solve_task, "QUAD-ROOTS-BUILD": build_task, "QUAD-ROOTS-COEFFICIENT": coefficient_task,
    "QUAD-ROOTS-MISTAKE": mistake_task, "QUAD-ROOTS-CURVE": curve_task,
}


# --- quadratic graphs: solved again from the plotted points and the printed words ---------------------------------------


def plotted(graph) -> sp.Expr:
    """The curve through every point of the table, which must also be the curve that is drawn."""
    curve = sp.interpolate(list(graph.table), x)
    assert sp.degree(curve, x) == 2
    assert all(curve.subs(x, sp.Rational(u)) == sp.Rational(v) for u, v in graph.curve[::9])
    return curve


def read_graph(prompt, a, graphs):
    (graph,) = graphs
    curve = plotted(graph)
    (turn,) = sp.solve(sp.diff(curve, x), x)
    points = {(int(a["turning_x"]), int(a["turning_y"])), *((int(r), 0) for r in a["crossings"])}
    return (
        roots_of(curve) == sorted(map(exact, a["crossings"]))
        and (turn, curve.subs(x, turn)) == (exact(a["turning_x"]), exact(a["turning_y"]))
        and points <= set(graph.table)  # so the table alone is enough
    )


def solve_from_graph(prompt, a, graphs):
    (graph,) = graphs
    curve = plotted(graph)
    if height := re.search(r"solve f\(x\) = (-?\d+)\.", prompt):
        level = int(height[1])
        target = curve - level
    else:
        shown, left = re.fullmatch(r"The graph shows y = (.+)\. Use the graph to solve (.+) = 0\.", prompt).groups()
        assert same(read(shown), curve)
        target = read(left)
        level = sp.expand(curve - target)
        assert level.is_number and level != 0
    return roots_of(target) == sorted(map(exact, a["solutions"])) and {(int(s), int(level)) for s in a["solutions"]} <= set(graph.table)


def match_graph(prompt, a, graphs):
    wanted = read(re.fullmatch(r"Which graph shows y = (.+)\?", prompt)[1])
    assert len(graphs) == 4
    return [g.label for g in graphs if same(plotted(g), wanted)] == [a["graph"]]


def graph_equation(prompt, a, graphs):
    (graph,) = graphs
    return same(plotted(graph), read(a["curve"])) and len(graph.table) >= 3


READERS |= {
    "QUAD-GRAPH-READ": read_graph, "QUAD-GRAPH-SOLVE": solve_from_graph, "QUAD-GRAPH-MATCH": match_graph,
    "QUAD-GRAPH-EQUATION": graph_equation,
}


# --- gradients: solved again from the printed words -----------------------------------------------------------------


def printed_curve(prompt, **constants):
    text = re.search(r"y = (.+?)(?:\. |, where)", prompt)[1].replace("²", "**2").replace("³", "**3")
    for name in constants:
        text = text.replace(f"{name}x", f"{name}*x")
    return parse_expr(text, {"x": x, **constants}, (*standard_transformations, implicit_multiplication))


def gradient_at_point(prompt, a):
    curve = printed_curve(prompt)
    if at := re.search(r"where x = (-?\d+)\.", prompt):
        place = int(at[1])
    elif "crosses the y-axis" in prompt:
        place = 0
    else:
        assert "positive x-axis" in prompt
        (place,) = [r for r in roots_of(curve) if r > 0]
    return sp.diff(curve, x).subs(x, place) == exact(a["gradient"])


def where_gradient(prompt, a):
    curve = printed_curve(prompt)
    if line := re.search(r"parallel to the line y = (.+)\.$", prompt):
        gradient = sp.diff(read(line[1]), x)
        assert all(sp.expand(curve - read(line[1])).subs(x, exact(v)) != 0 for v in a["x_values"])  # not the tangent itself
    else:
        gradient = int(re.search(r"gradient of the curve is (-?\d+)\.", prompt)[1])
    return gradient != 0 and roots_of(sp.diff(curve, x) - gradient) == sorted(map(exact, a["x_values"]))


def gradient_coefficient(prompt, a):
    k = sp.Symbol("k")
    at, gradient = map(int, re.search(r"where x = (-?\d+) is (-?\d+)\.", prompt).groups())
    return sp.solve(sp.diff(printed_curve(prompt, k=k), x).subs(x, at) - gradient, k) == [exact(a["k"])]


def gradient_two(prompt, answer):
    a, b = sp.symbols("a b")
    curve = printed_curve(prompt, a=a, b=b)
    at, height = map(int, re.search(r"point \((-?\d+), (-?\d+)\)", prompt).groups())
    gradient = int(re.search(r"at that point is (-?\d+)\.", prompt)[1])
    found = sp.solve([curve.subs(x, at) - height, sp.diff(curve, x).subs(x, at) - gradient], [a, b])
    return found == {a: exact(answer["a"]), b: exact(answer["b"])}


READERS |= {
    "CALC-GRAD-POINT": gradient_at_point, "CALC-GRAD-WHERE": where_gradient, "CALC-GRAD-COEFFICIENT": gradient_coefficient,
    "CALC-GRAD-TWO": gradient_two,
}


# --- stationary points: solved again from the printed words ---------------------------------------------------------


def kind_of(curve, at):
    """From the first derivative after the first that is not 0 there, so a second derivative of 0 is handled properly."""
    order = next(n for n in range(2, 5) if sp.diff(curve, x, n).subs(x, at) != 0)
    if order % 2:
        return "Point of inflection"
    return "Minimum" if sp.diff(curve, x, order).subs(x, at) > 0 else "Maximum"


def stationary_point(prompt, a):
    curve = printed_curve(prompt)
    (at,) = sp.solveset(sp.diff(curve, x), x, sp.S.Reals)
    return (at, curve.subs(x, at), kind_of(curve, at)) == (exact(a["x"]), exact(a["y"]), a["nature"])


def two_stationary_points(prompt, a):
    curve = printed_curve(prompt)
    points = sorted(sp.solveset(sp.diff(curve, x), x, sp.S.Reals))
    (top,) = [p for p in points if kind_of(curve, p) == "Maximum"]
    assert [kind_of(curve, p) for p in points if p != top] == ["Minimum"]
    return points == sorted(map(exact, a["x_values"])) and (top, curve.subs(x, top)) == (exact(a["max_x"]), exact(a["max_y"]))


def curve_from_stationary(prompt, answer):
    a, b = sp.symbols("a b")
    curve = printed_curve(prompt, a=a, b=b)
    slope = sp.diff(curve, x)
    if two := re.search(r"where x = (-?\d+) and where x = (-?\d+)\.", prompt):
        conditions = [slope.subs(x, int(v)) for v in two.groups()]
    else:
        at, height = map(int, re.search(r"stationary point at \((-?\d+), (-?\d+)\)\.", prompt).groups())
        conditions = [slope.subs(x, at), curve.subs(x, at) - height]
    return sp.solve(conditions, [a, b]) == {a: exact(answer["a"]), b: exact(answer["b"])}


def one_stationary_point(prompt, a):
    assert "exactly one stationary point" in prompt
    k = sp.Symbol("k")
    return sp.solve(sp.discriminant(sp.diff(printed_curve(prompt, k=k), x), x), k) == [exact(a["k"])]


READERS |= {
    "CALC-STAT-POINT": stationary_point, "CALC-STAT-TWO": two_stationary_points, "CALC-STAT-BUILD": curve_from_stationary,
    "CALC-STAT-COUNT": one_stationary_point,
}


# --- greatest and least values: modelled again from the printed words -------------------------------------------------


def optimum(f, low, high, *, greatest=True):
    """(x, value) from the stationary points inside the range and both ends; fails unless exactly one is best."""
    inside = [v for v in sp.solveset(sp.diff(f, x), x, sp.S.Reals) if low < v < high]
    values = {v: f.subs(x, v) for v in (*inside, sp.Rational(low), sp.Rational(high))}
    target = (max if greatest else min)(values.values())
    (place,) = [v for v, height in values.items() if height == target]
    assert place in inside
    return place, target


def optimise_model(prompt, a):
    curve = printed_curve(prompt)
    end = re.search(r"0 ≤ x ≤ (\d+)", prompt)
    greatest = "as small as possible" not in prompt
    assert greatest != ("cost" in prompt)
    return optimum(curve, 0, int(end[1]) if end else 1000, greatest=greatest) == (exact(a["x"]), exact(a["value"]))


def optimise_formed(prompt, a):
    if fence := re.search(r"uses (\d+) m of", prompt):
        assert "only the other three sides" in prompt
        total = int(fence[1])
        model, high = x * (total - 2 * x), sp.Rational(total, 2)
    else:
        total = int(re.search(r"square end is (\d+) cm", prompt)[1])
        assert "cuboid with square ends of side x cm" in prompt
        model, high = x**2 * (total - 4 * x), sp.Rational(total, 4)
    return same(read(a["model"]), model) and optimum(model, 0, high) == (exact(a["x"]), exact(a["value"]))


def open_box(prompt, a):
    if square := re.search(r"with sides of (\d+) cm", prompt):
        long = short = int(square[1])
    else:
        long, short = map(int, re.search(r"(\d+) cm long and (\d+) cm wide", prompt).groups())
    volume = sp.expand(x * (long - 2 * x) * (short - 2 * x))
    return optimum(volume, 0, sp.Rational(short, 2)) == (exact(a["x"]), exact(a["volume"]))


def reverse_optimum(prompt, a):
    k = sp.Symbol("k", positive=True)
    known = int(re.search(r"(?:profit is £|can be made is )(\d+)", prompt)[1])
    model = printed_curve(prompt, k=k) if "profit" in prompt else x * (k - 2 * x)
    (at,) = sp.solve(sp.diff(model, x), x)
    assert at.subs(k, 1) > 0
    return sp.solve(model.subs(x, at) - known, k) == [exact(a["k"])]


READERS |= {
    "CALC-OPT-MODEL": optimise_model, "CALC-OPT-FORM": optimise_formed, "CALC-OPT-BOX": open_box,
    "CALC-OPT-REVERSE": reverse_optimum,
}


# --- questions that join topics ---------------------------------------------------------------------------------------


def area_between(prompt, a):
    curve = printed_curve(prompt)
    left, right = roots_of(curve)
    return [left, right] == sorted(map(exact, a["crossings"])) and abs(sp.integrate(curve, (x, left, right))) == exact(a["area"])


def printed_slope(prompt):
    return read(re.search(r"dy/dx = (.+?)(?:\. | and passes)", prompt)[1])


def curve_from_turning_height(prompt, a):
    kind, height = re.search(r"y-coordinate of its (\w+) point is (-?\d+)\.", prompt).groups()
    curve, slope = read(a["curve"]), printed_slope(prompt)
    (at,) = sp.solve(slope, x)
    return same(sp.diff(curve, x), slope) and curve.subs(x, at) == int(height) and kind_of(curve, at).lower() == kind


def crossings_from_gradient(prompt, a):
    at, height = map(int, re.search(r"point \((-?\d+), (-?\d+)\)", prompt).groups())
    area = sp.integrate(printed_slope(prompt), x)
    return roots_of(area - area.subs(x, at) + height) == sorted(map(exact, a["crossings"]))


READERS |= {
    "CALC-MIX-AREA": area_between, "CALC-MIX-CURVE": curve_from_turning_height, "CALC-MIX-CROSS": crossings_from_gradient,
}
