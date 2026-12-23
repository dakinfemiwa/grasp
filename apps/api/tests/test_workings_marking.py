"""Marking and finish: acceptance scenarios from the brief (sections 8 and 11)."""

import pytest

from app.api.v1.workings import get_verifier
from app.main import app
from app.workings.questions import generate
from app.workings.rubric import StepEvidence, mark
from tests.test_workings_api import BASE, headers, solve_lines, start, step  # noqa: F401 (fixtures)


@pytest.fixture(autouse=True)
def _reset():
    yield
    app.dependency_overrides.pop(get_verifier, None)


def finish(client, headers, attempt_id):
    return client.post(f"{BASE}/attempts/{attempt_id}/finish", headers=headers)


def run(client, headers, seed, lines, reasons=None):
    attempt = start(client, headers, seed)
    for i, line in enumerate(lines, start=1):
        r = step(client, headers, attempt["id"], i, line, reason=(reasons or {}).get(i))
        assert r.status_code == 201, r.json()
    return attempt


@pytest.mark.parametrize("seed", [1, 2, 3, 7])
@pytest.mark.parametrize("route", ["divide_first", "expand_first"])
def test_either_valid_route_earns_full_marks(client, headers, seed, route):
    attempt = start(client, headers, seed)
    for i, line in enumerate(solve_lines(attempt["start_equation"], seed)[route], start=1):
        step(client, headers, attempt["id"], i, line)
    r = finish(client, headers, attempt["id"])
    assert r.status_code == 200, r.json()
    body = r.json()
    assert (body["marks_awarded"], body["marks_available"]) == (3, 3)
    assert body["correctness"] == "correct" and body["completeness"] == "working_shown"
    assert {c["state"] for c in body["criteria"]} == {"awarded"}
    assert body["unresolved_steps"] == [] and body["locally_valid_after_error"] == []


def test_final_answer_only_gets_limited_credit_and_no_invented_method(client, headers):
    attempt = start(client, headers, 1)
    x0 = int(generate(1).solution)
    step(client, headers, attempt["id"], 1, f"x = {x0}")
    body = finish(client, headers, attempt["id"]).json()
    states = {c["id"]: c["state"] for c in body["criteria"]}
    assert states == {"valid_method": "not_awarded", "working_shown": "not_awarded", "solved": "awarded"}
    assert body["marks_awarded"] == 1
    assert body["correctness"] == "correct" and body["completeness"] == "answer_only"
    assert any("Only the answer was shown" in n for n in body["strategy_notes"])


def test_wrong_first_line_then_locally_valid_lines_are_reported_but_not_marked(client, headers):
    attempt = run(client, headers, 1, ["3x + 2 = 21", "3x = 19", "x = 19/3"])
    body = finish(client, headers, attempt["id"]).json()
    assert body["marks_awarded"] == 0
    assert body["correctness"] == "not_solved"
    assert body["locally_valid_after_error"] == [2, 3]  # valid from the student's own line, not from the original


def test_unsupported_line_is_pending_not_wrong(client, headers):
    attempt = run(client, headers, 1, ["x/x = 1"])
    body = finish(client, headers, attempt["id"]).json()
    assert body["correctness"] == "unresolved"
    assert body["unresolved_steps"] == [1]
    assert {c["state"] for c in body["criteria"]} == {"pending"}
    assert body["marks_awarded"] == 0


@pytest.mark.parametrize("fail", ["boom", "slow"])
def test_checker_outage_leaves_marks_pending_rather_than_zero(client, headers, monkeypatch, fail):
    from tests.test_workings_api import _Boom, _Slow

    monkeypatch.setattr("app.workings.service.VERIFY_TIMEOUT_S", 0.05)
    app.dependency_overrides[get_verifier] = lambda: _Boom() if fail == "boom" else _Slow()
    attempt = run(client, headers, 1, ["x = 1"])
    body = finish(client, headers, attempt["id"]).json()
    assert body["correctness"] == "unresolved" and body["unresolved_steps"] == [1]
    assert all(c["state"] == "pending" for c in body["criteria"])


def test_false_claimed_operation_is_reported_separately_and_costs_no_marks(client, headers):
    attempt = start(client, headers, 1)
    lines = solve_lines(attempt["start_equation"], 1)["divide_first"]
    for i, line in enumerate(lines, start=1):
        step(client, headers, attempt["id"], i, line, reason="add 100 to both sides" if i == 1 else None)
    body = finish(client, headers, attempt["id"]).json()
    assert body["claimed_method_mismatches"] == [1]
    assert body["marks_awarded"] == 3 and body["correctness"] == "correct"


def test_finish_is_idempotent_and_closes_the_attempt(client, headers):
    attempt = start(client, headers, 1)
    for i, line in enumerate(solve_lines(attempt["start_equation"], 1)["divide_first"], start=1):
        step(client, headers, attempt["id"], i, line)
    assert client.get(f"{BASE}/attempts/{attempt['id']}", headers=headers).json()["result"] is None
    first, second = finish(client, headers, attempt["id"]).json(), finish(client, headers, attempt["id"]).json()
    assert first == second
    resumed = client.get(f"{BASE}/attempts/{attempt['id']}", headers=headers).json()
    assert resumed["status"] == "finished" and resumed["result"] == first
    assert step(client, headers, attempt["id"], 3, "x = 1").status_code == 409


def test_result_never_leaks_the_answer_or_counterexamples(client, headers):
    attempt = run(client, headers, 1, ["3x + 2 = 21", "x = 7"])
    body = finish(client, headers, attempt["id"]).json()
    flat = str(body)
    assert f"x = {int(generate(1).solution)}" not in flat and "counterexample" not in flat


def test_another_students_attempt_cannot_be_finished(client, headers, make_token):
    attempt = start(client, headers)
    other = {"Authorization": f"Bearer {make_token(sub='user_other')}"}
    assert finish(client, other, attempt["id"]).status_code == 404
    assert client.post(f"{BASE}/attempts/{attempt['id']}/finish").status_code == 401


def test_marking_is_a_pure_deterministic_function_of_evidence():
    ev = [
        StepEvidence(1, False, "VERIFIED", "VERIFIED", frozenset({"algebra.divide_both"}), "matched", "not_given"),
        StepEvidence(2, True, "VERIFIED", "VERIFIED", frozenset({"algebra.subtract_both"}), "matched", "not_given"),
    ]
    assert mark(ev) == mark(list(reversed(ev)))  # order of input does not matter
    assert mark(ev).marks_awarded == 3
