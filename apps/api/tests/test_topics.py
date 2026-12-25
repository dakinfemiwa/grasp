from collections.abc import Callable

import pytest
from sqlalchemy import select

from app.catalogue.topics import TopicCatalogue, load_topics
from app.models import Topic
from app.seed import sync_topics
from app.services.overview import confidence_label
from app.workings.questions import generate

BASE = "/api/v1"


@pytest.fixture
def me(make_token: Callable[..., str], db) -> dict[str, str]:
    sync_topics(db, load_topics())
    return {"Authorization": f"Bearer {make_token('student_a')}"}


def solve(client, headers, seed: int) -> None:
    attempt = client.post(f"{BASE}/workings/attempts", json={"seed": seed}, headers=headers).json()
    q = generate(seed)
    a, rest = q.start_equation.split("(x ")
    b_, c = rest.split(") = ")
    b = int(b_.replace(" ", ""))
    line = f"x = {(int(c) - int(a) * b) // int(a)}"
    body = {"client_step_id": "s1", "sequence": 1, "workings": {"format": "math", "expression": line}}
    r = client.post(f"{BASE}/workings/attempts/{attempt['id']}/steps", json=body, headers=headers)
    assert r.status_code == 201 and r.json()["verification_status"] == "VERIFIED", r.json()


def linear(client, headers) -> dict:
    overview = client.get(f"{BASE}/students/me/overview", headers=headers).json()
    return next(t for t in overview["topics"] if t["slug"] == "linear-equations")


def test_sync_is_idempotent_and_follows_the_file(db):
    catalogue = load_topics()
    sync_topics(db, catalogue)
    sync_topics(db, catalogue.model_copy(update={"topics": catalogue.topics[:2]}))
    assert [t.slug for t in db.scalars(select(Topic).order_by(Topic.position))] == [t.slug for t in catalogue.topics[:2]]


def test_unknown_sources_are_rejected():
    with pytest.raises(ValueError, match="unknown template"):
        TopicCatalogue.model_validate(
            {"version": 1, "topics": [{"slug": "x", "title": "X", "description": "X", "kind": "model", "sources": ["NO"], "levels": ["gcse"]}]}
        )


def test_menu_needs_sign_in_and_lists_topics_in_order(client, me):
    assert client.get(f"{BASE}/topics").status_code == 401
    assert [t["slug"] for t in client.get(f"{BASE}/topics", headers=me).json()][0] == "percentages"


def test_confidence_exists_only_for_answers_given_while_adaptive_practice_is_on(client, me):
    for seed in range(5):
        solve(client, me, seed)
    assert linear(client, me)["questions"] == 5 and linear(client, me)["confidence"] is None
    client.put(f"{BASE}/me/settings", json={"adaptive_enabled": True}, headers=me)
    assert linear(client, me)["confidence"] == "not_enough"  # earlier answers are not reached back for
    for seed in range(5, 18):  # one full result, then twelve at a third
        assert linear(client, me)["confidence"] == "not_enough"
        solve(client, me, seed)
    assert linear(client, me)["confidence"] == "secure"
    client.put(f"{BASE}/me/settings", json={"adaptive_enabled": False}, headers=me)
    client.put(f"{BASE}/me/settings", json={"adaptive_enabled": True}, headers=me)
    assert linear(client, me)["confidence"] == "not_enough"
    assert client.get(f"{BASE}/students/me/overview", headers=me).json()["recent"] == ["linear-equations"]


def test_labels():
    assert confidence_label([(1.0, 1.0)] * 4) == "not_enough"
    assert confidence_label([(1.0, 1.0)] * 4 + [(0.0, 1.0)]) == "secure"
    assert confidence_label([(0.0, 1.0)] * 10 + [(0.5, 1.0)] * 10) == "developing"


def test_level_focus_is_saved_on_its_own_and_every_topic_has_a_level(client, me):
    assert client.get(f"{BASE}/students/me/overview", headers=me).json()["level_focus"] == "all"
    r = client.put(f"{BASE}/me/settings", json={"level_focus": "gcse"}, headers=me)
    assert r.status_code == 200 and r.json()["level_focus"] == "gcse" and r.json()["adaptive_enabled"] is False
    overview = client.get(f"{BASE}/students/me/overview", headers=me).json()
    assert overview["level_focus"] == "gcse" and all(t["levels"] for t in overview["topics"])
    assert client.put(f"{BASE}/me/settings", json={"level_focus": "degree"}, headers=me).status_code == 422

