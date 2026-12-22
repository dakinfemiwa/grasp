from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.workings import get_verifier
from app.main import app
from app.models import WorkingsInterpretation, WorkingsStep, WorkingsVerification
from app.verification import Claim, Status, VerificationRequest, VerificationResult
from app.workings.questions import generate

BASE = "/api/v1/workings"


@pytest.fixture
def headers(make_token: Callable[..., str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token()}"}


@pytest.fixture(autouse=True)
def _reset_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.pop(get_verifier, None)


def start(client: TestClient, headers: dict[str, str], seed: int = 1) -> dict:
    r = client.post(f"{BASE}/attempts", json={"seed": seed}, headers=headers)
    assert r.status_code == 201, r.json()
    return r.json()


def step(client, headers, attempt_id, seq, text, reason=None, sid=None):
    body = {"client_step_id": sid or f"s{seq}", "sequence": seq, "workings": {"format": "math", "expression": text}}
    if reason:
        body["claimed_reason"] = reason
    return client.post(f"{BASE}/attempts/{attempt_id}/steps", json=body, headers=headers)


def solve_lines(equation_text: str, seed: int) -> dict[str, list[str]]:
    """Two verified routes for the generated question, derived from its own numbers."""
    q = generate(seed)
    a, rest = q.start_equation.split("(", 1)
    inner, c = rest.split(")")
    c = int(c.split("=")[1])
    b = int(inner.replace(" ", "").replace("x", "") or 0)
    x0 = int(q.solution)
    expanded = f"{a}x {'+' if int(a) * b >= 0 else '-'} {abs(int(a) * b)} = {c}"
    return {
        "divide_first": [f"x {'+' if b >= 0 else '-'} {abs(b)} = {c // int(a)}", f"x = {x0}"],
        "expand_first": [expanded, f"{a}x = {c - int(a) * b}", f"x = {x0}"],
    }


# --- the brief's two routes ------------------------------------------------------------------


@pytest.mark.parametrize("seed", [1, 2, 3, 7, 11])
@pytest.mark.parametrize("route", ["divide_first", "expand_first"])
def test_both_solution_routes_are_verified_and_solve_the_question(client, headers, seed, route):
    attempt = start(client, headers, seed)
    for i, line in enumerate(solve_lines(attempt["start_equation"], seed)[route], start=1):
        r = step(client, headers, attempt["id"], i, line)
        assert r.status_code == 201, r.json()
        body = r.json()
        assert body["verification_status"] == "VERIFIED"
        assert body["consistent_with_original"] == "yes"
        assert body["kernel_checked"] is False and body["verified_by"] == "python-exact"
    assert body["goal_reached"] is True and body["next_action"] == "done"


def test_demonstrated_operations_are_attributed_from_the_lines_alone(client, headers):
    attempt = start(client, headers, 1)
    lines = solve_lines(attempt["start_equation"], 1)["expand_first"]
    expand = step(client, headers, attempt["id"], 1, lines[0]).json()
    assert expand["interpretation_status"] == "matched"
    assert [c["rule_id"] for c in expand["candidate_operations"]] == ["algebra.expand_brackets"]
    # No claimed reason was given, so nothing is credited beyond what the line itself shows.
    assert expand["claimed_reason_status"] == "not_given"
    divide = step(client, headers, attempt["id"], 2, lines[1]).json()
    assert [c["rule_id"] for c in divide["candidate_operations"]] == ["algebra.subtract_both"]


def test_claimed_reason_checked_separately_from_validity(client, headers):
    attempt = start(client, headers, 1)
    line = solve_lines(attempt["start_equation"], 1)["divide_first"][0]
    ok = step(client, headers, attempt["id"], 1, line, reason="divide both sides by 1")
    assert ok.json()["verification_status"] == "VERIFIED"  # line is valid...
    assert ok.json()["claimed_reason_status"] == "inconsistent"  # ...but the stated operation is not what was done


# --- wrong and unsupported lines ---------------------------------------------------------------


def test_wrong_line_is_disproved_without_leaking_the_answer(client, headers):
    attempt = start(client, headers, 1)
    q = generate(1)
    wrong = q.start_equation.replace("(", "").replace(")", "")  # drops the brackets: not equivalent
    body = step(client, headers, attempt["id"], 1, wrong).json()
    assert body["verification_status"] == "DISPROVED"
    assert body["next_action"] == "revise_step"
    assert str(int(q.solution)) not in body["mathematical_feedback"]
    assert "counterexample" not in body


def test_later_valid_step_after_a_wrong_line_is_locally_valid_but_off_the_original(client, headers):
    attempt = start(client, headers, 1)
    step(client, headers, attempt["id"], 1, "3x + 2 = 21")
    r = step(client, headers, attempt["id"], 2, "3x = 19").json()
    assert r["verification_status"] == "VERIFIED"  # valid from the student's own previous line
    assert r["consistent_with_original"] == "no"  # not retroactive verification of the original path
    assert r["goal_reached"] is False


def test_unsupported_step_is_unverified_not_wrong(client, headers):
    attempt = start(client, headers, 1)
    r = step(client, headers, attempt["id"], 1, "x/x = 1").json()
    assert r["verification_status"] == "UNVERIFIED"
    assert r["next_action"] == "continue"


@pytest.mark.parametrize("text", ["theorem t : 1 = 1 := by sorry", "import Mathlib", "x = \\alpha", "x=", ""])
def test_unreadable_lines_are_rejected_and_not_stored(client, headers, db: Session, text):
    attempt = start(client, headers)
    r = step(client, headers, attempt["id"], 1, text)
    assert r.status_code == 422
    assert db.scalar(select(func.count()).select_from(WorkingsStep)) == 0


def test_raw_lean_payloads_are_rejected(client, headers):
    attempt = start(client, headers)
    url = f"{BASE}/attempts/{attempt['id']}/steps"
    base = {"client_step_id": "a", "sequence": 1}
    for body in (
        {**base, "workings": {"format": "lean", "expression": "theorem x : True := trivial"}},
        {**base, "workings": {"format": "math", "expression": "x=1"}, "lean_source": "import Mathlib"},
        {**base, "workings": {"format": "math", "expression": "x=1", "lean": "by sorry"}},
    ):
        assert client.post(url, json=body, headers=headers).status_code == 422


# --- idempotency and ordering -------------------------------------------------------------------


def test_duplicate_submit_is_one_logical_step(client, headers, db: Session):
    attempt = start(client, headers, 1)
    line = solve_lines(attempt["start_equation"], 1)["divide_first"][0]
    first = step(client, headers, attempt["id"], 1, line, sid="same")
    second = step(client, headers, attempt["id"], 1, line, sid="same")
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json() == second.json()
    assert db.scalar(select(func.count()).select_from(WorkingsStep)) == 1
    assert db.scalar(select(func.count()).select_from(WorkingsVerification)) == 2  # transition + original, once
    assert db.scalar(select(func.count()).select_from(WorkingsInterpretation)) >= 1


def test_reusing_a_step_id_for_different_content_conflicts(client, headers):
    attempt = start(client, headers)
    step(client, headers, attempt["id"], 1, "x = 1", sid="k")
    assert step(client, headers, attempt["id"], 1, "x = 2", sid="k").status_code == 409


def test_sequence_must_follow_on(client, headers):
    attempt = start(client, headers)
    assert step(client, headers, attempt["id"], 2, "x = 1").status_code == 409
    assert step(client, headers, attempt["id"], 1, "x = 1").status_code == 201
    assert step(client, headers, attempt["id"], 1, "x = 1", sid="other").status_code == 409


def test_resume_returns_stored_workings(client, headers):
    attempt = start(client, headers, 1)
    for i, line in enumerate(solve_lines(attempt["start_equation"], 1)["expand_first"], start=1):
        step(client, headers, attempt["id"], i, line)
    resumed = client.get(f"{BASE}/attempts/{attempt['id']}", headers=headers).json()
    assert [s["sequence"] for s in resumed["steps"]] == [1, 2, 3]
    assert resumed["steps"][-1]["goal_reached"] is True


# --- access control ------------------------------------------------------------------------------


def test_another_students_attempt_is_not_found(client, headers, make_token):
    attempt = start(client, headers)
    other = {"Authorization": f"Bearer {make_token(sub='user_other')}"}
    assert client.get(f"{BASE}/attempts/{attempt['id']}", headers=other).status_code == 404
    assert step(client, other, attempt["id"], 1, "x = 1").status_code == 404


@pytest.mark.parametrize(("method", "path"), [("post", "/attempts"), ("get", "/attempts/1"), ("post", "/attempts/1/steps")])
def test_authentication_required(client, method, path):
    assert getattr(client, method)(BASE + path).status_code == 401


def test_attempt_response_never_contains_the_answer(client, headers):
    attempt = start(client, headers, 1)
    q = generate(1)
    flat = str(attempt)
    assert "solution" not in flat and "expected" not in flat
    assert f"x = {int(q.solution)}" not in flat


# --- verifier failure handling ----------------------------------------------------------------------


class _Boom:
    def verify(self, request):
        raise RuntimeError("lean exploded")


class _Garbage:
    def verify(self, request):
        return {"status": "VERIFIED"}  # not a VerificationResult


class _Slow:
    def verify(self, request):
        import time

        time.sleep(0.5)
        return VerificationResult(Status.VERIFIED, Claim.EQUIVALENT, "x", "x", "slow", "1")


@pytest.mark.parametrize(
    ("verifier", "expected"),
    [(_Boom(), "EXECUTION_ERROR"), (_Garbage(), "EXECUTION_ERROR"), (_Slow(), "TIMEOUT")],
)
def test_verifier_failures_are_pending_not_wrong_and_nothing_crashes(client, headers, monkeypatch, verifier, expected):
    monkeypatch.setattr("app.workings.service.VERIFY_TIMEOUT_S", 0.05)
    app.dependency_overrides[get_verifier] = lambda: verifier
    attempt = start(client, headers)
    r = step(client, headers, attempt["id"], 1, "x = 1")
    assert r.status_code == 201
    body = r.json()
    assert body["verification_status"] == expected
    assert body["next_action"] == "retry_later"
    assert body["consistent_with_original"] == "unknown"
    assert body["goal_reached"] is False
    assert "wrong" in body["mathematical_feedback"] and "not" in body["mathematical_feedback"]


def test_generated_questions_are_deterministic_and_all_verified():
    seen = set()
    for seed in range(300):
        q = generate(seed)  # self-checks with the verifier; raises on an invalid question
        assert generate(seed).start_equation == q.start_equation
        seen.add(q.start_equation)
    assert len(seen) > 100
