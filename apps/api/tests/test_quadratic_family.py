"""Marking, structure and serving of the quadratic family. Answers are re-derived in test_independent_answers.py."""

from collections import defaultdict

import pytest

from app.engine import build, generate, get_template
from app.engine.base import InvalidInstance, InvalidParameters
from app.models import QuestionInstance
from app.problems import Similarity, similarity

FORMS = {"SOLVE": 5, "BUILD": 3, "COEFFICIENT": 2, "MISTAKE": 4, "CURVE": 2}
SAMPLES = {t: [generate(get_template(f"QUAD-ROOTS-{t}"), s) for s in range(300)] for t in FORMS}


def marked(task, params, **response):
    t = get_template(f"QUAD-ROOTS-{task}")
    p = t.params_model(**params)
    return {m.step: m.outcome.value for m in t.mark(p, t.slots_model(), t.response_model(**response))}


@pytest.mark.parametrize("task", FORMS)
def test_each_form_has_one_fingerprint_whatever_the_numbers(task):
    prints = defaultdict(set)
    for q in SAMPLES[task]:
        prints[q.metadata["form"]].add(q.metadata["fingerprint"])
    assert len(prints) == FORMS[task] and all(len(v) == 1 for v in prints.values())


def test_every_form_in_the_family_is_a_different_structure():
    first = {(t, q.metadata["form"]): q.metadata for t, qs in SAMPLES.items() for q in qs}
    assert len({m["fingerprint"] for m in first.values()}) == sum(FORMS.values()) == 16
    # Finding k takes the same reasoning wherever k sits in the equation.
    assert len({m["reasoning_key"] for m in first.values()}) == 15


def test_similarity_between_real_questions():
    a, b, *_ = [q.metadata for q in SAMPLES["SOLVE"] if q.metadata["form"] == "standard"]
    assert similarity(a, a) is Similarity.EXACT
    assert similarity(a, b) is Similarity.NUMERICAL
    assert similarity(a, SAMPLES["BUILD"][0].metadata) is Similarity.DIFFERENT


@pytest.mark.parametrize("answer", ["x^2 - x - 6 = 0", "(x-3)(x+2)=0", "2x^2 = 2x + 12", "0 = (3-x)(x+2)", "x² − x − 6 = 0"])
def test_any_correct_equation_is_accepted(answer):
    assert marked("BUILD", dict(form=0, r=3, s=-2, a=1), equation=answer) == {"equation": "correct"}


@pytest.mark.parametrize("answer", ["(x+3)(x-2)=0", "x = 3", "x^2 - x - 6", "(x-3)(x+2)(x-1)=0", "0 = 0", "y = x"])
def test_wrong_equations_are_not_accepted(answer):
    assert marked("BUILD", dict(form=0, r=3, s=-2, a=1), equation=answer) == {"equation": "incorrect"}


def test_curve_marking():
    p = dict(form=0, r=-2, s=3, a=2, t=0)
    for right in ("2(x+2)(x-3)", "2x^2 - 2x - 12", "(2x+4)(x-3)"):
        assert marked("CURVE", p, curve=right) == {"curve": "correct"}
    assert marked("CURVE", p, curve="(x+2)(x-3)") == {"curve": "incorrect"}  # forgot the multiplier


def test_a_lost_solution_is_not_accepted():
    assert marked("SOLVE", dict(form=3, r=6, s=0, a=1), solutions=[6]) == {"solutions": "incorrect"}
    assert marked("SOLVE", dict(form=3, r=6, s=0, a=1), solutions=[0, 6]) == {"solutions": "correct"}


def test_finding_the_mistake_and_solving_are_marked_separately():
    p = dict(form=1, r=3, s=0, a=3)
    assert marked("MISTAKE", p, line="Line 2", solutions=[3]) == {"line": "correct", "solutions": "incorrect"}
    assert marked("MISTAKE", p, line="Line 3", solutions=[0, 3]) == {"line": "incorrect", "solutions": "correct"}


@pytest.mark.parametrize(
    ("task", "params"),
    [("SOLVE", dict(form=0, r=3, s=3, a=1)),  # one solution, not two
     ("MISTAKE", dict(form=0, r=3, s=-3, a=1)),  # swapping both signs changes nothing, so there is no mistake
     ("CURVE", dict(form=1, r=3, s=-2, a=2, t=3)),  # the extra point is on the x-axis
     ("COEFFICIENT", dict(form=0, r=0, s=4, a=1))],  # k could be anything
)
def test_unsound_combinations_are_never_served(task, params):
    with pytest.raises((InvalidInstance, InvalidParameters)):
        build(get_template(f"QUAD-ROOTS-{task}"), params)


def test_a_topic_serves_all_its_question_types_and_stores_their_structure(client, db, make_token):
    from app.catalogue import load_catalogue
    from app.catalogue.topics import load_topics
    from app.seed import sync_catalogue, sync_topics

    sync_catalogue(db, load_catalogue())
    sync_topics(db, load_topics())
    me = {"Authorization": f"Bearer {make_token('student_a')}"}
    seen, last = set(), None
    for _ in range(40):
        r = client.post("/api/v1/practice/instances", json={"topic": "quadratic-equations", "avoid_template_id": last}, headers=me)
        assert r.status_code == 201, r.json()
        assert r.json()["template_id"] != last
        last = r.json()["template_id"]
        seen.add(last)
        assert "metadata" not in r.json()  # names the method, so it stays on the server
        assert db.get(QuestionInstance, r.json()["id"]).problem_metadata["family"] == "quadratic-roots"
    assert seen == {f"QUAD-ROOTS-{t}" for t in FORMS}
    assert client.post("/api/v1/practice/instances", json={"topic": "nope"}, headers=me).status_code == 404


def test_varied_questions_reach_a_label_sooner_than_similar_ones(client, db, make_token):
    from app.catalogue import load_catalogue
    from app.catalogue.topics import load_topics
    from app.seed import sync_catalogue, sync_topics

    sync_catalogue(db, load_catalogue())
    sync_topics(db, load_topics())

    def questions_needed(student, picks):
        me = {"Authorization": f"Bearer {make_token(student)}"}
        client.put("/api/v1/me/settings", json={"adaptive_enabled": True}, headers=me)
        for n, (task, seed) in enumerate(picks, start=1):
            q = generate(get_template(task), seed)
            made = client.post("/api/v1/practice/instances", json={"template_id": task, "seed": seed}, headers=me).json()
            client.post(f"/api/v1/practice/instances/{made['id']}/attempts", json={"response": q.expected_answer}, headers=me)
            topics = client.get("/api/v1/students/me/overview", headers=me).json()["topics"]
            if next(t for t in topics if t["slug"] == "quadratic-equations")["confidence"] == "secure":
                return n
        return None

    same_kind = [("QUAD-ROOTS-SOLVE", s) for s in range(300) if SAMPLES["SOLVE"][s].metadata["form"] == "standard"]
    assert questions_needed("varied", [(f"QUAD-ROOTS-{t}", 1) for t in FORMS]) == 5
    assert questions_needed("similar", same_kind[:15]) == 13


def test_the_diversity_report_runs(capsys):
    from app.problems.report import main

    main(["--count", "20"])
    assert "structures" in capsys.readouterr().out
