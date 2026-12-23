from collections.abc import Callable
from datetime import date

import pytest
from sqlalchemy import select

from app.core.agreement import AGREEMENT_VERSION, age_on
from app.models import User

pytestmark = pytest.mark.new_user  # accounts here have agreed to nothing yet
BASE = "/api/v1"


@pytest.fixture
def me(make_token: Callable[..., str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token('newcomer')}"}


def agree(client, headers, born="2008-05-01", terms=True, privacy=True):
    body = {"date_of_birth": born, "accept_terms": terms, "privacy_read": privacy}
    return client.post(f"{BASE}/me/agreement", json=body, headers=headers)


def years_ago(n: int) -> str:
    today = date.today()
    return date(today.year - n, 1, 1).isoformat()


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/topics"),
        ("get", "/students/me/overview"),
        ("get", "/me/settings"),
        ("get", "/templates"),
        ("post", "/workings/attempts"),
        ("post", "/practice/instances"),
        ("post", "/diagnosis/next"),
    ],
)
def test_no_service_before_agreement(client, me, method, path):
    r = client.request(method, f"{BASE}{path}", json={} if method == "post" else None, headers=me)
    assert r.status_code == 403 and r.json()["error"]["code"] == "AGREEMENT_REQUIRED", r.json()


def test_agreeing_opens_the_service_and_records_no_date_of_birth(client, me, db):
    assert client.get(f"{BASE}/me/agreement", headers=me).json() == {
        "required": True, "age_required": True, "version": AGREEMENT_VERSION,
    }
    assert agree(client, me).json()["required"] is False
    assert client.get(f"{BASE}/me/settings", headers=me).status_code == 200
    user = db.scalar(select(User).where(User.external_auth_id == "newcomer"))
    assert user.agreement_version == AGREEMENT_VERSION and user.agreed_at and user.age_confirmed_at
    assert not any("birth" in c.name for c in User.__table__.columns)


@pytest.mark.parametrize("terms,privacy", [(False, True), (True, False)])
def test_both_boxes_are_required(client, me, terms, privacy):
    assert agree(client, me, terms=terms, privacy=privacy).status_code == 422


def test_under_thirteens_are_refused_and_nothing_is_recorded(client, me, db):
    r = agree(client, me, born=years_ago(9))
    assert r.status_code == 403 and r.json()["error"]["code"] == "UNDER_AGE"
    user = db.scalar(select(User).where(User.external_auth_id == "newcomer"))
    assert user.agreed_at is None and user.age_confirmed_at is None


def test_a_date_of_birth_is_needed_the_first_time(client, me):
    body = {"accept_terms": True, "privacy_read": True}
    assert client.post(f"{BASE}/me/agreement", json=body, headers=me).status_code == 422


def test_thirteenth_birthday():
    assert age_on(date(2013, 6, 15), date(2026, 6, 14)) == 12
    assert age_on(date(2013, 6, 15), date(2026, 6, 15)) == 13
