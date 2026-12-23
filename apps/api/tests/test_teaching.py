from collections.abc import Callable

import pytest
from sqlalchemy import func, select

from app.models import SkillEvidence, StudentSkillState
from app.teaching import load_teaching
from app.workings.questions import generate

BASE = "/api/v1/workings/attempts"


@pytest.fixture
def headers(client, make_token: Callable[..., str]) -> dict[str, str]:
    signed_in = {"Authorization": f"Bearer {make_token()}"}
    client.put("/api/v1/me/settings", json={"adaptive_enabled": True}, headers=signed_in)
    return signed_in


def start(client, headers, seed):
    return client.post(BASE, json={"seed": seed}, headers=headers).json()


def post(client, headers, attempt, seq, text):
    body = {"client_step_id": f"s{seq}", "sequence": seq, "workings": {"format": "math", "expression": text}}
    return client.post(f"{BASE}/{attempt['id']}/steps", json=body, headers=headers).json()


def slip(attempt):
    a, rest = attempt["start_equation"].split("(x ")
    b, c = rest.split(") = ")
    return f"{a}x {b} = {c}"


SEEDS = [s for s in range(60) if int(generate(s).start_equation.split("(")[0]) > 1][:3]


def test_shipped_teaching_content_covers_every_misconception():
    assert len(load_teaching().interventions) == 4


def test_no_help_after_one_slip(client, headers):
    attempt = start(client, headers, SEEDS[0])
    assert post(client, headers, attempt, 1, slip(attempt))["help_available"] is False
    assert client.post(f"{BASE}/{attempt['id']}/help", headers=headers).status_code == 404


def test_help_after_repeated_evidence_and_later_lines_are_assisted(client, headers, db):
    first = start(client, headers, SEEDS[0])
    post(client, headers, first, 1, slip(first))
    second = start(client, headers, SEEDS[1])
    assert post(client, headers, second, 1, slip(second))["help_available"] is True
    body = client.post(f"{BASE}/{second['id']}/help", headers=headers).json()
    assert body["hint"] and body["transfer_family"] == "ALG-EXPAND-LINEAR"
    client.post(f"{BASE}/{second['id']}/help", headers=headers)  # asking twice records once

    before = [(r.skill_id, r.mastery) for r in db.scalars(select(StudentSkillState).order_by(StudentSkillState.skill_id))]
    n = db.scalar(select(func.count()).select_from(SkillEvidence))
    post(client, headers, second, 2, second["start_equation"])
    rows = db.scalars(select(SkillEvidence).order_by(SkillEvidence.id)).all()[n:]
    assert all(r.assisted and not r.learning_opportunity for r in rows)
    assert [(r.skill_id, r.mastery) for r in db.scalars(select(StudentSkillState).order_by(StudentSkillState.skill_id))] == before


def test_drafts_are_not_offered_outside_development(client, headers, monkeypatch):
    from app.teaching import service

    for seed in SEEDS[:2]:
        attempt = start(client, headers, seed)
        post(client, headers, attempt, 1, slip(attempt))
    monkeypatch.setattr(service, "get_settings", lambda: type("S", (), {"environment": "production"})())
    assert client.get(f"{BASE}/{attempt['id']}", headers=headers).json()["help_available"] is False
