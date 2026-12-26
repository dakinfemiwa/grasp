"""Mixed practice, and the rule that picks questions once adaptive practice is on (PEDAGOGY.md sections 5 to 9)."""

from collections import Counter

import pytest
from sqlalchemy import select

from app.catalogue import load_catalogue
from app.catalogue.skill_map import SkillMap, check, load_skill_map
from app.catalogue.topics import load_topics
from app.diagnosis import compare
from app.diagnosis.choose import Answered, pick, target_level
from app.engine import generate, get_template
from app.models import Evidence, QuestionInstance
from app.seed import sync_catalogue, sync_topics

BASE = "/api/v1"
LEVELS = [2, 3, 4]


@pytest.fixture
def me(make_token, client, db):
    sync_catalogue(db, load_catalogue())
    sync_topics(db, load_topics())
    return {"Authorization": f"Bearer {make_token('student_a')}"}


def ask(client, me, **body):
    return client.post(f"{BASE}/practice/instances", json=body, headers=me)


def answer(client, db, me, made, *, right=True, **extra):
    expected = db.get(QuestionInstance, made["id"]).expected_answer
    body = {"response": expected if right else {}, **extra}
    r = client.post(f"{BASE}/practice/instances/{made['id']}/attempts", json=body, headers=me)
    assert r.status_code == 201, r.json()
    return r.json()


def run(*rows):
    return [Answered(question=f"q{i}", structure="s", difficulty=d, score=s, helped=h) for i, (d, s, h) in enumerate(rows)]


# --- the rule ----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("history", "level"), [
    ([], 2),
    ([(2, 1.0, False)], 2),
    ([(2, 1.0, False)] * 2, 3),
    ([(2, 1.0, False)] * 4, 3),  # easy questions cannot lead past the next level
    ([(2, 1.0, True)] * 6, 2),  # helped answers never lead up
    ([(2, 1.0, False), (2, 0.6, False), (2, 1.0, False)], 2),  # not two in a row
    ([(2, 1.0, False)] * 2 + [(3, 1.0, False)] * 2, 4),
    ([(2, 1.0, False)] * 2 + [(3, 1.0, False)] * 9, 4),  # no level above the topic's hardest
    ([(2, 1.0, False)] * 2 + [(3, 0.0, False)], 2),
    ([(4, 0.0, False)], 2),  # failing something harder is no reason to go down
])
def test_level_rule(history, level):
    assert target_level(run(*history), LEVELS) == level


def test_repeating_a_question_does_not_raise_the_level():
    same = [Answered("q", "s", 2, 1.0)] * 10
    assert target_level(same, LEVELS) == 2


def test_pick_prefers_the_level_then_the_less_familiar_kind_and_never_an_answered_question():
    t = get_template("CALC-STAT-BUILD")
    questions = [generate(t, s) for s in range(60)]
    assert pick(questions, [], 4).difficulty == 4
    level3 = [q for q in questions if q.difficulty == 3]
    used = level3[0].metadata["fingerprint"]
    assert pick(level3, [Answered("other", used, 3, 1.0)], 3).metadata["fingerprint"] != used
    done = Answered(f"{t.id}:{__import__('json').dumps(level3[0].parameters, sort_keys=True)}", "x", 3, 1.0)
    assert pick(level3[:2], [done], 3) is level3[1]


def test_level_follows_eligible_answers_only_when_opted_in(client, me, db):
    client.put(f"{BASE}/me/settings", json={"adaptive_enabled": True}, headers=me)
    levels = []
    for _ in range(9):
        made = ask(client, me, topic="optimisation").json()
        levels.append(made["difficulty"])
        answer(client, db, me, made)
    assert levels == [2, 2, 3, 3, 4, 4, 5, 5, 5]
    kinds = db.scalars(select(QuestionInstance.problem_metadata)).all()
    assert len({k["fingerprint"] for k in kinds}) >= 6
    # Switching it off makes those answers ineligible, so switching it on again starts afresh
    client.put(f"{BASE}/me/settings", json={"adaptive_enabled": False}, headers=me)
    client.put(f"{BASE}/me/settings", json={"adaptive_enabled": True}, headers=me)
    assert ask(client, me, topic="optimisation").json()["difficulty"] == 2


def test_nothing_is_inferred_when_adaptive_practice_is_off(client, me, monkeypatch):
    def never(*_a, **_k):
        raise AssertionError("history was read without consent")

    monkeypatch.setattr("app.api.v1.practice.choose", never)
    assert ask(client, me, topic="optimisation").status_code == 201


# --- mixed practice ----------------------------------------------------------------------------------------------


def test_mixed_questions_come_from_every_topic_and_do_not_name_the_method(client, me):
    topics = ["integration", "quadratic-equations", "percentages"]
    sources = {t.slug: set(t.sources) for t in load_topics().topics}
    seen = Counter()
    for _ in range(40):
        made = ask(client, me, mix=topics).json()
        assert made["objectives"] == [] and made["scenario"]["title"] == "Mixed practice"
        seen[next(t for t in topics if made["template_id"] in sources[t])] += 1
    assert set(seen) == set(topics)


def test_mixed_answers_are_recorded_as_mixed(client, me, db):
    first = ask(client, me, topic="percentages").json()
    answer(client, db, me, first)
    result = answer(client, db, me, ask(client, me, mix=["integration", "percentages"]).json(), mode="mixed")
    assert result["steps"][0]["objective"]  # named once it has been answered
    assert [e.practice_mode.value for e in db.scalars(select(Evidence).order_by(Evidence.id))] == ["topic", "mixed"]


@pytest.mark.parametrize(("body", "status"), [
    ({"mix": ["integration"]}, 422), ({"mix": ["integration", "percentages"], "topic": "integration"}, 422),
    ({"mix": ["integration", "no-such-topic"]}, 404), ({"mix": ["integration", "linear-equations"]}, 404),
])
def test_unusable_mixes_are_refused(client, me, body, status):
    assert ask(client, me, **body).status_code == status


def test_a_question_that_joins_topics_counts_in_each(client, me, db):
    made = ask(client, me, template_id="CALC-MIX-CURVE", seed=1).json()
    answer(client, db, me, made)
    overview = client.get(f"{BASE}/students/me/overview", headers=me).json()
    assert {t["slug"] for t in overview["topics"] if t["questions"]} == {"differentiation", "integration"}


# --- links and comparisons ---------------------------------------------------------------------------------------


def test_the_skill_map_is_valid_and_rejects_unknown_names():
    assert "CAL-07" in load_skill_map().uses
    with pytest.raises(ValueError, match="unknown objective NO-01"):
        check(SkillMap(version=1, uses={"NO-01": ("arithmetic.negatives",)}))
    with pytest.raises(ValueError, match="unknown skill"):
        check(SkillMap(version=1, uses={"ALG-02": ("no.such",)}))


def test_comparison_shows_what_each_rule_does_with_one_kind_of_question():
    def rate(model, student, questions, varied):
        return compare.secure_rate(model, student, questions, varied=varied, students=300)

    assert rate("count", "knows one kind only", 5, False) > 0.9  # five copies were enough before M6
    assert rate("exposure", "knows one kind only", 5, False) == 0
    assert rate("kinds", "knows one kind only", 30, False) == 0
    assert rate("exposure", "knows every kind", 30, True) > 0.7
