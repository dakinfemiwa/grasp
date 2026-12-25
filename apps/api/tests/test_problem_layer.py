"""Exact calculus, problem structure and fingerprints."""

from fractions import Fraction

import pytest
import sympy as sp
from hypothesis import given
from hypothesis import strategies as st

from app.mathematics.parse import parse_equation as eq
from app.mathematics.poly import Unsupported, derivative, evaluate, from_roots, integral, pretty, to_poly
from app.mathematics.parse import parse_expression
from app.problems import Operation, Problem, Similarity, describe, similarity
from app.problems.fingerprint import shape

x = sp.Symbol("x")
fractions = st.fractions(min_value=-20, max_value=20, max_denominator=12)
polys = st.dictionaries(st.integers(0, 3), fractions.filter(bool), max_size=4)


def as_sympy(p):
    return sum((sp.Rational(c.numerator, c.denominator) * x**d for d, c in p.items()), sp.Integer(0))


@given(polys, fractions)
def test_calculus_and_evaluation_agree_with_sympy(p, at):
    s, point = as_sympy(p), sp.Rational(at.numerator, at.denominator)
    assert sp.expand(as_sympy(derivative(p)) - sp.diff(s, x)) == 0
    assert sp.expand(as_sympy(integral(p)) - sp.integrate(s, x)) == 0
    assert sp.Rational(str(evaluate(p, at))) == s.subs(x, point)
    assert derivative(integral(p)) == p


@given(polys)
def test_what_is_printed_reads_back_as_the_same_polynomial(p):
    if all(c.denominator == 1 for c in p.values()):  # "1/2x" is read as (1/2)x too, but questions print whole numbers
        assert to_poly(parse_expression(pretty(p)), "x") == p


@given(fractions, fractions, fractions.filter(bool))
def test_from_roots(r, s, a):
    p = from_roots(r, s, leading=a)
    assert evaluate(p, r) == evaluate(p, s) == 0 and p[2] == a


def test_integrating_beyond_the_supported_degree_is_refused():
    with pytest.raises(Unsupported):
        integral({4: Fraction(1)})


@pytest.mark.parametrize(
    ("a", "b", "alike"),
    [("x^2 + 5x + 6 = 0", "x^2 - x - 12 = 0", True), ("x^2 + 5x + 6 = 0", "6 + 5x + 2x^2 = 0", True),
     ("x^2 + 5x + 6 = 0", "x^2 + 5x = 0", False), ("x^2 + 5x + 6 = 0", "x^2 + 5x = 6", False),
     ("(x + 2)(x - 3) = 0", "(x - 7)(x + 1) = 0", True), ("(x + 2)(x - 3) = 0", "x^2 - x - 6 = 0", False)],
)
def test_shape_ignores_numbers_signs_and_order_only(a, b, alike):
    assert (shape(eq(a)) == shape(eq(b))) is alike


def make(**changes):
    base = dict(
        family="f", task="solve", form="standard", given=(eq("x^2 + 5x + 6 = 0"),), unknowns=("x",), constraints=(),
        built_from="roots", reasoning=(Operation("factorise"), Operation("zero_product", (0,))), direction="forward",
        reasoning_type="calculate", representation="equation", difficulty=2, prompt="p", answers={}, explanations={},
    )
    return describe(Problem(**{**base, **changes}))


@pytest.mark.parametrize(
    ("changes", "level"),
    [({"prompt": "other words"}, Similarity.EXACT), ({"given": (eq("x^2 - x - 12 = 0"),)}, Similarity.NUMERICAL),
     ({"context": "garden"}, Similarity.CONTEXT), ({"representation": "graph_features"}, Similarity.REPRESENTATION),
     ({"direction": "backward"}, Similarity.DIFFERENT), ({"reasoning": (Operation("complete_square"),)}, Similarity.DIFFERENT),
     ({"reasoning": (Operation("factorise"), Operation("zero_product"))}, Similarity.DIFFERENT)],
)
def test_the_five_levels_of_similarity(changes, level):
    assert similarity(make(), make(**changes)) is level


def test_a_reasoning_step_cannot_use_a_later_one():
    with pytest.raises(ValueError, match="earlier"):
        make(reasoning=(Operation("factorise", (1,)), Operation("zero_product")))
