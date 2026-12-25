"""Similar, repeated and helped work raises an estimate much more slowly (PEDAGOGY.md sections 3, 6 and 9)."""

import secrets

import pytest
from sqlalchemy import select

from app.api.v1 import practice, workings
from app.catalogue import load_catalogue
from app.catalogue.topics import load_topics
from app.diagnosis.exposure import HELPED, REPEAT, SIMILAR, Exposure
from app.engine import generate, get_template
from app.models import StudentSkillState
from app.seed import sync_catalogue, sync_topics
from app.workings.questions import generate as workings_question

BASE = "/api/v1"


@pytest.fixture
def me(make_token, client, db):
    sync_catalogue(db, load_catalogue())
    sync_topics(db, load_topics())
    headers = {"Authorization": f"Bearer {make_token('student_a')}"}
    client.put(f"{BASE}/me/settings", json={"adaptive_enabled": True}, headers=headers)
    return headers


def topic(client, me, slug):
    return next(t for t in client.get(f"{BASE}/students/me/overview", headers=me).json()["topics"] if t["slug"] == slug)


def answer(client, me, seed, *, hints=(), response=None):
    made = client.post(f"{BASE}/practice/instances", json={"template_id": "AL-DIFFERENTIATE", "seed": seed}, headers=me).json()
    body = {"response": generate(get_template("AL-DIFFERENTIATE"), seed).expected_answer if response is None else response,
            "hints_used": list(hints)}
    r = client.post(f"{BASE}/practice/instances/{made['id']}/attempts", json=body, headers=me)
    assert r.status_code == 201, r.json()


def solve_in_two_lines(client, me, seed):
    q = workings_question(seed)
    factor, rest = q.start_equation.split("(")
    inner, total = rest.split(") = ")
    attempt = client.post(f"{BASE}/workings/attempts", json={"seed": seed}, headers=me).json()
    for i, line in enumerate((f"{inner} = {int(total) // int(factor)}", f"x = {q.solution}"), start=1):
        body = {"client_step_id": f"s{i}", "sequence": i, "workings": {"format": "math", "expression": line}}
        assert client.post(f"{BASE}/workings/attempts/{attempt['id']}/steps", json=body, headers=me).status_code == 201


def skills(client, me):
    return {s["id"]: (s["status"], s["evidence_count"]) for s in client.get(f"{BASE}/students/me/knowledge", headers=me).json()["skills"]}


def test_weights_shrink_with_similarity_and_repeats_are_bounded():
    e = Exposure()
    assert e.weigh("q1", "solve") == 1.0
    assert e.weigh("q2", "solve") == SIMILAR  # same kind, new numbers
    assert e.weigh("q3", "build") == 1.0  # a different kind
    assert sum(e.weigh("q1", "solve") for _ in range(1000)) <= REPEAT / (1 - REPEAT) + 1e-9
    helped = Exposure()
    assert helped.weigh("q1", "solve", helped=True) == HELPED
    assert helped.weigh("q2", "solve") == 1.0  # the first unaided answer still counts in full


def test_copying_the_solution_never_reaches_a_label(client, me):
    answer(client, me, 3, response={})
    for _ in range(25):
        answer(client, me, 3)
    t = topic(client, me, "differentiation")
    assert (t["questions"], t["confidence"]) == (1, "not_enough")
    counts = {o["id"]: o for o in client.get(f"{BASE}/practice/evidence/summary", headers=me).json()["objectives"]}
    assert (counts["CAL-01"]["correct"], counts["CAL-01"]["missing"]) == (0, 1)


def test_similar_questions_raise_confidence_slowly(client, me):
    labels = []
    for seed in range(13):
        answer(client, me, seed)
        labels.append(topic(client, me, "differentiation")["confidence"])
    assert labels == ["not_enough"] * 12 + ["secure"]


def test_hinted_answers_count_for_less(client, me):
    for seed in range(20):
        answer(client, me, seed, hints=["derivative"])
    t = topic(client, me, "differentiation")
    assert (t["questions"], t["confidence"]) == (20, "not_enough")


def test_repeating_one_equation_moves_skills_a_little_but_never_to_secure(client, me, db):
    def state():
        return {s.skill_id: s for s in db.scalars(select(StudentSkillState).execution_options(populate_existing=True))}

    solve_in_two_lines(client, me, 1)
    once = {k: (s.mastery, s.effective_evidence) for k, s in state().items()}
    solve_in_two_lines(client, me, 1)
    twice = {k: (s.mastery, s.effective_evidence) for k, s in state().items()}
    for k, (mastery, effective) in once.items():
        assert mastery < twice[k][0] and twice[k][1] == pytest.approx(effective * (1 + REPEAT))
    for _ in range(10):
        solve_in_two_lines(client, me, 1)
    assert {status for status, _ in skills(client, me).values()} == {"not_enough_evidence"}
    for seed in range(2, 9):  # different equations of the same kind do get there
        solve_in_two_lines(client, me, seed)
    assert skills(client, me)["algebra.solve.add_subtract"][0] == "secure"


def test_a_question_just_answered_is_not_given_again(client, me, monkeypatch):
    answer(client, me, 3)
    seeds = iter([3, 3, 4])
    monkeypatch.setattr(practice.secrets, "randbelow", lambda _: next(seeds))
    made = client.post(f"{BASE}/practice/instances", json={"template_id": "AL-DIFFERENTIATE"}, headers=me).json()
    assert made["prompt"] == generate(get_template("AL-DIFFERENTIATE"), 4).prompt


def test_an_equation_just_opened_is_not_given_again(client, me, monkeypatch):
    client.post(f"{BASE}/workings/attempts", json={"seed": 1}, headers=me)
    seeds = iter([1, 2])
    monkeypatch.setattr(workings.secrets, "randbelow", lambda _: next(seeds))
    made = client.post(f"{BASE}/workings/attempts", json={}, headers=me).json()
    assert made["start_equation"] == workings_question(2).start_equation


def test_running_out_of_new_questions_repeats_rather_than_fails(client, me, monkeypatch):
    answer(client, me, 3)
    monkeypatch.setattr(secrets, "randbelow", lambda _: 3)
    assert client.post(f"{BASE}/practice/instances", json={"template_id": "AL-DIFFERENTIATE"}, headers=me).status_code == 201


def test_new_questions_use_the_latest_version_and_old_ones_still_open(client, me, db):
    from app.services.practice import get_or_create_instance

    old = get_or_create_instance(db, generate(get_template("GCSE-PERCENT", 1), 1))
    assert client.get(f"{BASE}/practice/instances/{old.id}", headers=me).json()["template_version"] == 1
    new = client.post(f"{BASE}/practice/instances", json={"template_id": "GCSE-PERCENT"}, headers=me).json()
    assert new["template_version"] == 2
    listed = [t["id"] for t in client.get(f"{BASE}/templates", headers=me).json()]
    assert len(listed) == len(set(listed)) and "GCSE-PERCENT" in listed
