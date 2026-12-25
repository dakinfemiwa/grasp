"""Structure, marking and serving of the quadratic graph family. Answers are re-derived in test_independent_answers.py."""

from collections import defaultdict
from dataclasses import replace

import pytest

from app.engine import build, generate, get_template
from app.engine.base import InvalidInstance, InvalidParameters
from app.engine.templates.quadratic_graph import read_curve
from app.mathematics.graph import graph
from app.mathematics.poly import from_roots
from app.problems import Similarity, similarity

FORMS = {"READ": 1, "SOLVE": 2, "MATCH": 3, "EQUATION": 2}
SAMPLES = {t: [generate(get_template(f"QUAD-GRAPH-{t}"), s) for s in range(400)] for t in FORMS}


def marked(task, params, **response):
    t = get_template(f"QUAD-GRAPH-{task}")
    p = t.params_model(**params)
    return {m.step: m.outcome.value for m in t.mark(p, t.slots_model(), t.response_model(**response))}


def test_each_form_is_one_structure_and_no_two_forms_share_one():
    prints = defaultdict(set)
    for task, questions in SAMPLES.items():
        for q in questions:  # includes curves with a zero coefficient, which must not look like a new structure
            prints[task, q.metadata["form"]].add((q.metadata["fingerprint"], q.metadata["reasoning_key"]))
    assert {task: sum(k[0] == task for k in prints) for task in FORMS} == FORMS
    assert all(len(v) == 1 for v in prints.values())
    assert len(set.union(*prints.values())) == len({r for v in prints.values() for _, r in v}) == 8


def test_a_number_in_front_of_a_bracket_does_not_change_the_structure():
    made = [build(get_template("QUAD-GRAPH-MATCH"), dict(form=1, a=a, h=3, d=1, order=0)).metadata for a in (1, -1, 2)]
    assert {similarity(made[0], m) for m in made[1:]} == {Similarity.NUMERICAL}


def test_every_graph_is_readable():
    for questions in SAMPLES.values():
        for q in questions:
            for g in q.figures:
                assert all(abs(x) <= 8 and abs(y) <= 10 for x, y in g.table) and len(g.table) >= 3
                assert g.curve[0][0] < g.table[0][0] or g.curve[0][0] == -8


def test_a_wrong_drawing_is_caught():
    t = get_template("QUAD-GRAPH-READ")
    p = t.params_model(form=0, a=1, h=1, d=2)
    problem = t.problem(p)
    assert t.verify(p, problem) == []
    assert t.verify(p, replace(problem, figures=(graph(from_roots(-2, 3)),)))
    bent = replace(problem.figures[0], curve=((0.0, 0.0), *problem.figures[0].curve[1:]))
    with pytest.raises(ValueError):
        read_curve(bent)


def test_the_four_graphs_test_signs_and_shape():
    q = build(get_template("QUAD-GRAPH-MATCH"), dict(form=0, a=1, h=2, d=1, order=0))
    assert [read_curve(g) for g in q.figures] == [
        from_roots(1, 3), from_roots(-1, -3), from_roots(1, 3, leading=-1), from_roots(-1, -3, leading=-1),
    ]
    assert q.prompt == "Which graph shows y = (x - 1)(x - 3)?" and q.expected_answer == {"graph": "Graph A"}
    answers = [q.expected_answer["graph"] for q in SAMPLES["MATCH"]]
    assert all(answers.count(f"Graph {c}") > 60 for c in "ABCD")  # the position gives nothing away


def test_marking():
    read = dict(form=0, a=1, h=1, d=2)
    assert marked("READ", read, crossings=[3, -1], turning_x=1, turning_y=4) == {
        "crossings": "correct", "turning_x": "correct", "turning_y": "incorrect"}
    solve = dict(form=0, a=1, h=1, e=3, c=5)
    assert marked("SOLVE", solve, solutions=[4, -2]) == {"solutions": "correct"}
    assert marked("SOLVE", solve, solutions=[3, -1]) == {"solutions": "incorrect"}  # read at height 0
    curve = dict(form=1, a=2, h=1, d=0, lift=3)
    for right in ("2(x-1)^2 + 3", "2x^2 - 4x + 5"):
        assert marked("EQUATION", curve, curve=right) == {"curve": "correct"}
    assert marked("EQUATION", curve, curve="(x-1)^2 + 3") == {"curve": "incorrect"}


def test_finding_the_equation_is_harder_only_when_a_multiplier_is_needed():
    levels = {(q.parameters["a"] == 1, q.difficulty) for q in SAMPLES["EQUATION"]}
    assert levels == {(True, 2), (False, 3)}


@pytest.mark.parametrize(
    ("task", "params"),
    [("MATCH", dict(form=0, a=1, h=0, d=2, order=0)),  # two of the graphs would be the same
     ("READ", dict(form=0, a=3, h=0, d=3)),  # turning point off the axes
     ("SOLVE", dict(form=0, a=1, h=0, e=2, c=0)),  # that is reading crossings, a different question
     ("EQUATION", dict(form=1, a=1, h=0, d=0, lift=-4))],  # it does cross the x-axis
)
def test_unsound_combinations_are_never_served(task, params):
    with pytest.raises((InvalidInstance, InvalidParameters)):
        build(get_template(f"QUAD-GRAPH-{task}"), params)


def test_the_topic_serves_graphs_without_giving_the_equation_away(client, db, make_token):
    from app.catalogue import load_catalogue
    from app.catalogue.topics import load_topics
    from app.seed import sync_catalogue, sync_topics

    sync_catalogue(db, load_catalogue())
    sync_topics(db, load_topics())
    me = {"Authorization": f"Bearer {make_token('student_a')}"}
    seen, last = set(), None
    for _ in range(30):
        r = client.post("/api/v1/practice/instances", json={"topic": "quadratic-graphs", "avoid_template_id": last}, headers=me)
        assert r.status_code == 201, r.json()
        body = r.json()
        last = body["template_id"]
        seen.add(last)
        assert len(body["figures"]) == (4 if last == "QUAD-GRAPH-MATCH" else 1)
        assert set(body["figures"][0]) == {"label", "x_range", "y_range", "curve", "table"}
        again = client.get(f"/api/v1/practice/instances/{body['id']}", headers=me).json()
        assert again["figures"] == body["figures"]  # rebuilt from the stored parameters
    assert seen == {f"QUAD-GRAPH-{t}" for t in FORMS}
    other = client.post("/api/v1/practice/instances", json={"template_id": "GCSE-PERCENT"}, headers=me).json()
    assert other["figures"] == []
