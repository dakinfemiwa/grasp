"""Structure and marking of the stationary points family. Answers are re-derived in test_independent_answers.py."""

from collections import defaultdict
from dataclasses import replace

import pytest

from app.engine import build, generate, get_template
from app.engine.base import InvalidInstance, InvalidParameters

FORMS = {"POINT": 2, "TWO": 1, "BUILD": 3, "COUNT": 1}
SAMPLES = {t: [generate(get_template(f"CALC-STAT-{t}"), s) for s in range(400)] for t in FORMS}


def marked(task, params, **response):
    t = get_template(f"CALC-STAT-{task}")
    p = t.params_model(**params)
    return {m.step: m.outcome.value for m in t.mark(p, t.slots_model(), t.response_model(**response))}


def test_each_form_has_its_own_reasoning():
    prints = defaultdict(set)
    for task, questions in SAMPLES.items():
        for q in questions:
            prints[task, q.metadata["form"]].add((q.metadata["fingerprint"], q.metadata["reasoning_key"]))
    assert {task: sum(k[0] == task for k in prints) for task in FORMS} == FORMS
    # A cubic with no x term or no x² term looks different (common factor, difference of squares) but is solved the same way.
    assert {k: len(v) for k, v in prints.items() if len(v) != 1} == {("TWO", "cubic_curve"): 3}
    assert all(len({r for _, r in v}) == 1 for v in prints.values())
    assert len({r for v in prints.values() for _, r in v}) == 7


def test_difficulty_follows_the_ideas_needed():
    levels = {(q.metadata["form"], q.difficulty) for questions in SAMPLES.values() for q in questions}
    assert levels == {
        ("quadratic_curve", 2), ("repeated_root", 3), ("cubic_curve", 3), ("one_unknown_at_a_time", 3),
        ("two_stationary_values", 3), ("point_and_stationary", 4), ("exactly_one", 4),
    }


def test_every_kind_of_point_appears_and_the_maximum_is_not_always_on_the_left():
    assert {q.expected_answer["nature"] for q in SAMPLES["POINT"]} == {"Maximum", "Minimum", "Point of inflection"}
    assert {q.expected_answer["max_x"] == min(q.expected_answer["x_values"]) for q in SAMPLES["TWO"]} == {True, False}


def test_marking():
    cube = dict(form=1, a=1, at=2, c=3)  # y = (x - 2)³ + 3
    assert marked("POINT", cube, x=2, y=3, nature="Minimum") == {"x": "correct", "y": "correct", "nature": "incorrect"}
    two = dict(a=1, r=1, s=3, c=2)  # y = x³ - 6x² + 9x + 2: maximum (1, 6), minimum (3, 2)
    assert marked("TWO", two, x_values=[3, 1], max_x=1, max_y=6) == dict.fromkeys(("x_values", "max_x", "max_y"), "correct")
    # The minimum given instead: the stationary points still count
    assert marked("TWO", two, x_values=[1, 3], max_x=3, max_y=2) == {
        "x_values": "correct", "max_x": "incorrect", "max_y": "incorrect"}


def test_wrong_answers_are_caught_by_verify():
    for task, questions in SAMPLES.items():
        t = get_template(f"CALC-STAT-{task}")
        for q in questions[:20]:
            p = t.params_model(**q.parameters)
            problem = t.problem(p)
            assert t.verify(p, problem) == []
            for name, value in problem.answers.items():
                bad = {"nature": "Maximum" if value != "Maximum" else "Minimum", "x_values": [99.0]}.get(name, 99.0)
                assert t.verify(p, replace(problem, answers=problem.answers | {name: bad})), (task, name)


@pytest.mark.parametrize(
    ("task", "params"),
    [("TWO", dict(a=1, r=2, s=2, c=1)),  # one point, not a maximum and a minimum
     ("TWO", dict(a=1, r=1, s=2, c=1)),  # would need a fractional coefficient
     ("BUILD", dict(form=0, lead=1, r=0, s=0, c=1)),  # a would be 0
     ("BUILD", dict(form=1, lead=1, r=2, s=2, c=1)),  # the same fact twice does not fix a and b
     ("COUNT", dict(a=1, r=0, c=1))],  # k would be 0
)
def test_unsound_combinations_are_never_served(task, params):
    with pytest.raises((InvalidInstance, InvalidParameters)):
        build(get_template(f"CALC-STAT-{task}"), params)
