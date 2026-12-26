"""Structure and marking of the optimisation family and of questions that join topics.
Answers are re-derived in test_independent_answers.py."""

from collections import defaultdict
from dataclasses import replace

import pytest

from app.catalogue.topics import TopicCatalogue
from app.engine import build, generate, get_template
from app.engine.base import InvalidInstance, InvalidParameters
from app.engine.templates.optimisation_family import CARDS
from app.problems.compose import (
    ALLOWED, AREA_BETWEEN, CURVE_THROUGH, FIND_CROSSINGS, SIZE_OF_AREA, STATIONARY_X, CompositionError, Stage, chain,
)

LEVELS = {
    ("OPT-MODEL", "greatest_quadratic"): 2, ("OPT-MODEL", "least_quadratic"): 2, ("OPT-MODEL", "greatest_cubic"): 3,
    ("OPT-FORM", "three_sides"): 3, ("OPT-FORM", "square_ended_cuboid"): 4, ("OPT-BOX", "cut_corners"): 4,
    ("OPT-REVERSE", "unknown_coefficient"): 4, ("OPT-REVERSE", "unknown_length"): 5,
    ("MIX-AREA", "above_axis"): 3, ("MIX-AREA", "below_axis"): 3, ("MIX-CURVE", "turning_height"): 4,
    ("MIX-CROSS", "point_given"): 3,
}
TASKS = sorted({task for task, _ in LEVELS})
SAMPLES = {t: [generate(get_template(f"CALC-{t}"), s) for s in range(300)] for t in TASKS}


def marked(task, params, **response):
    t = get_template(f"CALC-{task}")
    p = t.params_model(**params)
    return {m.step: m.outcome.value for m in t.mark(p, t.slots_model(), t.response_model(**response))}


def test_every_form_appears_at_its_level():
    assert {((t, q.metadata["form"]), q.difficulty) for t, qs in SAMPLES.items() for q in qs} == set(LEVELS.items())


def test_forms_differ_in_reasoning_except_where_only_the_direction_of_the_curve_differs():
    keys = defaultdict(set)
    for task, questions in SAMPLES.items():
        for q in questions:
            keys[task, q.metadata["form"]].add(q.metadata["reasoning_key"])
    assert all(len(v) == 1 for v in keys.values())
    assert keys["OPT-MODEL", "greatest_quadratic"] == keys["OPT-MODEL", "least_quadratic"]
    assert len({k for v in keys.values() for k in v}) == len(LEVELS) - 1


def test_marking():
    pen = dict(form=0, setting=0, size=10)  # 40 m of fencing: A = x(40 - 2x)
    assert marked("OPT-FORM", pen, model="x(40-2x)", x=10, value=200) == dict.fromkeys(("model", "x", "value"), "correct")
    assert marked("OPT-FORM", pen, model="x(20-x)", x=10, value=100) == {"model": "incorrect", "x": "correct", "value": "incorrect"}
    # The solution that is impossible in the situation, and an area left negative
    assert marked("OPT-BOX", dict(card=1, setting=0), x=6, volume=0) == {"x": "incorrect", "volume": "incorrect"}
    below = dict(pair=0, below=1, r=-1)
    assert marked("MIX-AREA", below, crossings=[5, -1], area=-36) == {"crossings": "correct", "area": "incorrect"}
    assert marked("MIX-CURVE", dict(a=4, at=3, height=1), curve="4(x-3)^2 + 1") == {"curve": "correct"}


def test_wrong_answers_are_caught_by_verify():
    for task, questions in SAMPLES.items():
        t = get_template(f"CALC-{task}")
        for q in questions[:20]:
            p = t.params_model(**q.parameters)
            problem = t.problem(p)
            assert t.verify(p, problem) == []
            for name, value in problem.answers.items():
                bad = {"model": "x^2 + 1", "curve": "x^2 + 1", "crossings": [98.0, 99.0]}.get(name, 99.5)
                assert t.verify(p, replace(problem, answers=problem.answers | {name: bad})), (task, name, value)


def test_the_best_cut_really_is_best_for_every_card():
    for card, (long, short, cut) in enumerate(CARDS):
        assert 0 < 2 * cut < short <= long
        assert build(get_template("CALC-OPT-BOX"), dict(card=card, setting=0)).expected_answer["x"] == cut


@pytest.mark.parametrize(("task", "params"), [
    ("OPT-MODEL", dict(form=2, a=1, at=1, gap=4, c=5)),  # the depth would fall below its starting value
    ("OPT-MODEL", dict(form=0, a=1, at=4, gap=0, c=60)),  # never makes a profit
    ("OPT-REVERSE", dict(form=1, setting=0, a=2, at=5, c=0)),  # a is not used
    ("MIX-CROSS", dict(a=1, r=2, s=5, at=2)),  # gives away a crossing
])
def test_unsound_combinations_are_never_served(task, params):
    with pytest.raises((InvalidInstance, InvalidParameters)):
        build(get_template(f"CALC-{task}"), params)


# --- which topics may be joined -----------------------------------------------------------------------------------


def test_only_approved_pairs_can_be_joined():
    assert [op.uses for op in chain(CURVE_THROUGH, FIND_CROSSINGS)][:3] == [(), (0,), (1,)]
    with pytest.raises(CompositionError, match="needs a crossings"):
        chain(STATIONARY_X, AREA_BETWEEN)
    fits = Stage("double_area", "CAL-04", "area", "area", ("double",))
    with pytest.raises(CompositionError, match="not an approved pair"):
        chain(SIZE_OF_AREA, fits)  # the pieces fit, but nobody has approved the pair
    with pytest.raises(CompositionError, match="at least two"):
        chain(FIND_CROSSINGS)


def test_every_approved_pair_is_used_by_a_question():
    used = {"find_crossings", "area_between", "size_of_area", "stationary_x", "curve_from_stationary", "curve_through"}
    assert {name for pair in ALLOWED for name in pair} == used


def test_only_questions_that_join_topics_may_be_in_two():
    def menu(source):
        topic = {"title": "T", "description": "D", "kind": "model", "sources": [source], "levels": ["a_level"]}
        return {"version": 1, "topics": [topic | {"slug": "one"}, topic | {"slug": "two"}]}

    TopicCatalogue.model_validate(menu("CALC-MIX-CURVE"))
    with pytest.raises(ValueError, match="used twice"):
        TopicCatalogue.model_validate(menu("CALC-OPT-BOX"))
