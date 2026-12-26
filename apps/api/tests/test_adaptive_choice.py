"""Privacy acceptance tests for the adaptive opt-in (two synthetic students)."""

from collections.abc import Callable

import pytest
from sqlalchemy import func, select

from app.diagnosis.consent import INFERRED
from app.diagnosis.rebuild import rebuild
from app.models import User, WorkingsStep
from app.workings.questions import generate

BASE = "/api/v1"
SEEDS = [s for s in range(60) if int(generate(s).start_equation.split("(")[0]) > 1][:4]


@pytest.fixture
def a(make_token: Callable[..., str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token('student_a')}"}


@pytest.fixture
def b(make_token: Callable[..., str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token('student_b')}"}


def choose(client, headers, on: bool):
    return client.put(f"{BASE}/me/settings", json={"adaptive_enabled": on}, headers=headers)


def slip(client, headers, seed) -> dict:
    """One question answered with the first-term-only error."""
    attempt = client.post(f"{BASE}/workings/attempts", json={"seed": seed}, headers=headers).json()
    factor, rest = attempt["start_equation"].split("(x ")
    b_, c = rest.split(") = ")
    body = {"client_step_id": "s1", "sequence": 1, "workings": {"format": "math", "expression": f"{factor}x {b_} = {c}"}}
    r = client.post(f"{BASE}/workings/attempts/{attempt['id']}/steps", json=body, headers=headers)
    assert r.status_code == 201 and r.json()["verification_status"] == "DISPROVED"
    return {"id": attempt["id"], "step": r.json()}


def inferred_rows(db, user_sub: str) -> int:
    user_id = db.scalar(select(User.id).where(User.external_auth_id == user_sub))
    return sum(db.scalar(select(func.count()).select_from(m).where(m.user_id == user_id)) for m in INFERRED)


def test_off_by_default_still_checks_and_marks_but_infers_nothing(client, a, db):
    assert client.get(f"{BASE}/me/settings", headers=a).json()["adaptive_enabled"] is False
    for seed in SEEDS[:2]:
        attempt = slip(client, a, seed)
        assert attempt["step"]["help_available"] is False
        assert client.post(f"{BASE}/workings/attempts/{attempt['id']}/help", headers=a).status_code == 404
        assert client.post(f"{BASE}/workings/attempts/{attempt['id']}/finish", headers=a).status_code == 200
    summary = client.get(f"{BASE}/students/me/knowledge", headers=a).json()
    assert summary["enabled"] is False and summary["skills"] == [] and summary["worth_checking"] == []
    assert client.post(f"{BASE}/diagnosis/next", headers=a).status_code == 403
    assert inferred_rows(db, "student_a") == 0


def test_turning_on_does_not_reach_back_into_earlier_work(client, a, db):
    slip(client, a, SEEDS[0])
    choose(client, a, True)
    assert rebuild(db)[0] == 0 and inferred_rows(db, "student_a") == 0
    slip(client, a, SEEDS[1])
    assert inferred_rows(db, "student_a") > 0


def test_turning_off_erases_inferences_for_that_student_only_and_nothing_brings_them_back(client, a, b, db):
    for headers in (a, b):
        choose(client, headers, True)
        for seed in SEEDS[:2]:
            slip(client, headers, seed)
    others = inferred_rows(db, "student_b")
    lines = db.scalar(select(func.count()).select_from(WorkingsStep))
    assert choose(client, a, False).json()["adaptive_enabled"] is False
    assert inferred_rows(db, "student_a") == 0 and inferred_rows(db, "student_b") == others
    assert db.scalar(select(func.count()).select_from(WorkingsStep)) == lines  # the work itself is kept
    rebuild(db)
    choose(client, a, True)
    rebuild(db)
    assert inferred_rows(db, "student_a") == 0


def test_the_choice_is_recorded_and_only_the_owner_can_make_it(client, a, db):
    assert client.put(f"{BASE}/me/settings", json={"adaptive_enabled": True}).status_code == 401
    assert client.put(f"{BASE}/me/settings", json={"adaptive_enabled": True, "user_id": 1}, headers=a).status_code == 422
    choose(client, a, True)
    user = db.scalar(select(User).where(User.external_auth_id == "student_a"))
    assert user.adaptive_enabled and user.adaptive_changed_at and user.adaptive_notice_version == "adaptive-2"
