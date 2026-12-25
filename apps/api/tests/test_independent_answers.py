"""Answers re-derived from the PRINTED question by a separate route (SymPy, test-only).

The engine's own check marks a template's answer with that same template, so a wrong formula would pass it.
Nothing here may call a template's own methods or read its parameters.
"""

import re

import pytest
import sympy as sp
from sympy.parsing.sympy_parser import implicit_multiplication, parse_expr, standard_transformations

from app.engine import generate
from app.engine.registry import latest_templates
from app.engine.steps import StepTemplate

SEEDS = range(300)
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
        assert check(question.prompt, question.expected_answer), (seed, question.prompt, question.expected_answer)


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
