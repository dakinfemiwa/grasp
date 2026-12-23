"""Export, deletion and 12-month retention, with two synthetic students."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.core.identity import IdentityUnavailable, get_identity_provider
from app.db.base import Base, aware, utcnow
from app.main import app
from app.models import DeletedIdentity, User
from app.retention import run
from app.workings.questions import generate

BASE = "/api/v1"


class FakeIdentity:
    def __init__(self) -> None:
        self.deleted: list[str] = []
        self.down = False

    def delete_user(self, external_id: str) -> None:
        if self.down:
            raise IdentityUnavailable("down")
        self.deleted.append(external_id)


@pytest.fixture
def identity(client):
    fake = FakeIdentity()
    app.dependency_overrides[get_identity_provider] = lambda: fake
    return fake


def student(make_token: Callable[..., str], name: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token(name)}"}


def work(client, headers) -> None:
    """A wrong line with adaptive practice on, so that every kind of record exists."""
    client.put(f"{BASE}/me/settings", json={"adaptive_enabled": True}, headers=headers)
    seed = next(s for s in range(60) if int(generate(s).start_equation.split("(")[0]) > 1)
    attempt = client.post(f"{BASE}/workings/attempts", json={"seed": seed}, headers=headers).json()
    a, rest = attempt["start_equation"].split("(x ")
    b, c = rest.split(") = ")
    body = {"client_step_id": "s1", "sequence": 1, "workings": {"format": "math", "expression": f"{a}x {b} = {c}"}}
    assert client.post(f"{BASE}/workings/attempts/{attempt['id']}/steps", json=body, headers=headers).status_code == 201
    assert client.post(f"{BASE}/workings/attempts/{attempt['id']}/finish", headers=headers).status_code == 200


def rows(db) -> dict[str, int]:
    return {t.name: db.scalar(select(func.count()).select_from(t)) for t in Base.metadata.sorted_tables}


def test_export_is_complete_private_and_only_your_own(client, make_token, db):
    a, b = student(make_token, "student_a"), student(make_token, "student_b")
    work(client, a)
    assert client.get(f"{BASE}/me/export").status_code == 401
    mine = client.get(f"{BASE}/me/export", headers=a)
    assert mine.status_code == 200
    data = mine.json()
    assert data["working"][0]["lines"] and data["working"][0]["marks"] and data["adaptive_estimates"]["skills"]
    for secret in ("counterexample", "mastery", "probability", "student_a", "external_auth_id"):
        assert secret not in mine.text, secret
    other = client.get(f"{BASE}/me/export", headers=b).json()
    assert other["working"] == [] and other["answers"] == []


def test_deleting_removes_every_row_about_that_student_only(client, make_token, db, identity):
    a, b = student(make_token, "student_a"), student(make_token, "student_b")
    work(client, b)
    others = rows(db)
    work(client, a)
    assert client.request("DELETE", f"{BASE}/me", json={"confirm": "no"}, headers=a).status_code == 422
    assert client.request("DELETE", f"{BASE}/me", json={"confirm": "delete"}, headers=a).status_code == 204
    assert identity.deleted == ["student_a"]
    after = rows(db)
    assert after.pop("deleted_identities") == 1
    others.pop("deleted_identities")
    assert after == others
    # A token that has not yet expired cannot bring the account back.
    assert client.get(f"{BASE}/me", headers=a).status_code == 401
    assert db.scalar(select(func.count()).select_from(User)) == 1


def test_nothing_is_deleted_if_the_sign_in_account_cannot_be(client, make_token, db, identity):
    a = student(make_token, "student_a")
    work(client, a)
    identity.down = True
    before = rows(db)
    assert client.request("DELETE", f"{BASE}/me", json={"confirm": "delete"}, headers=a).status_code == 503
    assert rows(db) == before


@pytest.mark.new_user
def test_you_can_export_and_delete_without_agreeing_to_new_terms(client, make_token, identity):
    a = student(make_token, "student_a")
    assert client.get(f"{BASE}/me/export", headers=a).status_code == 200
    assert client.request("DELETE", f"{BASE}/me", json={"confirm": "delete"}, headers=a).status_code == 204


def test_only_accounts_unused_for_a_year_are_deleted_and_dry_run_changes_nothing(client, make_token, db):
    for name in ("old", "recent"):
        client.get(f"{BASE}/me", headers=student(make_token, name))
    old = db.scalar(select(User).where(User.external_auth_id == "old"))
    old.last_active_at = utcnow() - timedelta(days=366)
    db.commit()
    fake = FakeIdentity()
    assert run(db, fake, really=False) == {"due": 1, "deleted": 0, "failed": 0} and fake.deleted == []
    fake.down = True
    assert run(db, fake, really=True)["failed"] == 1 and db.scalar(select(func.count()).select_from(User)) == 2
    fake.down = False
    assert run(db, fake, really=True)["deleted"] == 1 and fake.deleted == ["old"]
    assert [u.external_auth_id for u in db.scalars(select(User))] == ["recent"]
    run(db, fake, really=True, now=utcnow() + timedelta(days=2))
    assert db.scalar(select(func.count()).select_from(DeletedIdentity)) == 0


def test_using_the_app_resets_the_clock(client, make_token, db):
    headers = student(make_token, "student_a")
    client.get(f"{BASE}/me", headers=headers)
    user = db.scalar(select(User))
    user.last_active_at = utcnow() - timedelta(days=364)
    db.commit()
    client.get(f"{BASE}/me", headers=headers)
    db.refresh(user)
    assert utcnow() - aware(user.last_active_at) < timedelta(minutes=1)
