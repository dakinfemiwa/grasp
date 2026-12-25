"""Structure and marking of the gradient family. Answers are re-derived in test_independent_answers.py."""

from collections import defaultdict
from dataclasses import replace

import pytest

from app.engine import build, generate, get_template
from app.engine.base import InvalidInstance, InvalidParameters

FORMS = {"POINT": 3, "WHERE": 3, "COEFFICIENT": 1, "TWO": 1}
SAMPLES = {t: [generate(get_template(f"CALC-GRAD-{t}"), s) for s in range(400)] for t in FORMS}


def marked(task, params, **response):
    t = get_template(f"CALC-GRAD-{task}")
    p = t.params_model(**params)
    return {m.step: m.outcome.value for m in t.mark(p, t.slots_model(), t.response_model(**response))}


def test_each_form_is_one_structure_and_no_two_forms_share_one():
    prints = defaultdict(set)
    for task, questions in SAMPLES.items():
        for q in questions:
            prints[task, q.metadata["form"]].add((q.metadata["fingerprint"], q.metadata["reasoning_key"]))
    assert {task: sum(k[0] == task for k in prints) for task in FORMS} == FORMS
    assert all(len(v) == 1 for v in prints.values())
    assert len({r for v in prints.values() for _, r in v}) == 8


def test_difficulty_follows_the_ideas_needed():
    levels = {(q.metadata["form"], q.difficulty) for questions in SAMPLES.values() for q in questions}
    assert levels == {
        ("expand_first", 2), ("crosses_y_axis", 2), ("crosses_x_axis", 3), ("quadratic_curve", 2), ("cubic_curve", 3),
        ("parallel_to_line", 3), ("one_condition", 3), ("point_and_gradient", 4),
    }


def test_marking():
    where = dict(form=1, r=1, s=3, a=1, b=4, c=2, line=0)  # y = x³ - 6x² + 4x + 2, gradient -5
    assert marked("WHERE", where, x_values=[3, 1]) == {"x_values": "correct"}
    assert marked("WHERE", where, x_values=[3]) == {"x_values": "incorrect"}  # lost a value
    two = dict(a=2, b=-3, c=1, at=2)
    assert marked("TWO", two, a=2, b=3) == {"a": "correct", "b": "incorrect"}


def test_wrong_answers_are_caught_by_verify():
    wrong = {"POINT": {"gradient": 999.0}, "WHERE": {"x_values": [99.0]}, "COEFFICIENT": {"k": 99.0}, "TWO": {"a": 99.0, "b": 1.0}}
    for task, answers in wrong.items():
        t = get_template(f"CALC-GRAD-{task}")
        p = t.params_model(**SAMPLES[task][0].parameters)
        assert t.verify(p, t.problem(p)) == []
        assert t.verify(p, replace(t.problem(p), answers=answers))


@pytest.mark.parametrize(
    ("task", "params"),
    [("COEFFICIENT", dict(a=1, k=2, c=3, d=1, at=0)),  # at x = 0 the gradient says nothing about k
     ("WHERE", dict(form=0, r=1, s=1, a=1, b=-2, c=1, line=0)),  # gradient 0: a stationary point
     ("WHERE", dict(form=2, r=1, s=1, a=1, b=1, c=2, line=1)),  # the line is the tangent
     ("WHERE", dict(form=1, r=1, s=2, a=1, b=1, c=2, line=0)),  # would need a fractional coefficient
     ("POINT", dict(form=2, a=1, b=2, c=1, d=0, at=3))],  # two positive crossings
)
def test_unsound_combinations_are_never_served(task, params):
    with pytest.raises((InvalidInstance, InvalidParameters)):
        build(get_template(f"CALC-GRAD-{task}"), params)
