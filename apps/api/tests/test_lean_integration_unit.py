"""Lean client, wire format, statement generation and the background kernel check (fake Lean service)."""

import json
from contextlib import nullcontext
from functools import partial

import httpx
import pytest
from sqlalchemy import select

from app.api.v1.workings import get_kernel_runner
from app.main import app
from app.mathematics.lean import UnsupportedForLean, lean_statement
from app.mathematics.parse import parse_equation
from app.mathematics.syntax import MathState
from app.mathematics.wire import WireError, equation_from_wire, equation_to_wire
from app.models import WorkingsVerification
from app.verification import Claim, Status, VerificationRequest, VerificationResult
from app.verification.lean_client import LeanVerifier
from app.workings.kernel import run_kernel_checks
from tests.test_workings_api import BASE, headers, solve_lines, start, step  # noqa: F401 (fixtures)


def req(a="3(x + 2) = 21", b="x + 2 = 7", claim=Claim.EQUIVALENT):
    return VerificationRequest(MathState(parse_equation(a)), MathState(parse_equation(b)), claim)


def ok_body(**over):
    body = {"status": "VERIFIED", "reason_code": "kernel_accepted", "detail": "", "verifier_version": "lean-4.37.1",
            "kernel_checked": True, "latency_ms": 12.5}
    return {**body, **over}


def client_for(handler):
    return LeanVerifier("http://lean", 5, httpx.Client(transport=httpx.MockTransport(handler)))


# --- wire format -----------------------------------------------------------------------------------


def test_wire_round_trip_and_no_lean_source_is_sent():
    sent = {}

    def handler(request: httpx.Request):
        sent.update(json.loads(request.content))
        return httpx.Response(200, json=ok_body())

    assert client_for(handler).verify(req()).status is Status.VERIFIED
    assert set(sent) == {"contract_version", "claim", "domain", "before", "after"}
    assert "theorem" not in json.dumps(sent) and "import" not in json.dumps(sent)
    assert equation_from_wire(sent["before"]) == parse_equation("3(x + 2) = 21")


@pytest.mark.parametrize(
    "bad",
    [
        {"lhs": {"t": "var", "name": "xx"}, "rhs": {"t": "num", "n": 1, "d": 1}},
        {"lhs": {"t": "var", "name": "X"}, "rhs": {"t": "num", "n": 1, "d": 1}},
        {"lhs": {"t": "num", "n": 10**30, "d": 1}, "rhs": {"t": "num", "n": 1, "d": 1}},
        {"lhs": {"t": "num", "n": 1, "d": 0}, "rhs": {"t": "num", "n": 1, "d": 1}},
        {"lhs": {"t": "call", "name": "sorry"}, "rhs": {"t": "num", "n": 1, "d": 1}},
        {"lhs": {"t": "pow", "base": {"t": "var", "name": "x"}, "exp": 99}, "rhs": {"t": "num", "n": 1, "d": 1}},
        {"lhs": {"t": "num", "n": True, "d": 1}, "rhs": {"t": "num", "n": 1, "d": 1}},
        {"lhs": "x", "rhs": "y"},
        "not even a dict",
    ],
)
def test_hostile_wire_payloads_are_rejected(bad):
    with pytest.raises(WireError):
        equation_from_wire(bad)


def test_deeply_nested_or_huge_payloads_are_rejected():
    node = {"t": "num", "n": 1, "d": 1}
    for _ in range(60):
        node = {"t": "neg", "arg": node}
    with pytest.raises(WireError):
        equation_from_wire({"lhs": node, "rhs": {"t": "num", "n": 1, "d": 1}})
    wide = {"t": "num", "n": 1, "d": 1}
    for _ in range(300):
        wide = {"t": "add", "l": {"t": "num", "n": 1, "d": 1}, "r": wide}
    with pytest.raises(WireError):
        equation_from_wire({"lhs": wide, "rhs": wide})


def test_wire_round_trip_for_every_node_type():
    eq = parse_equation("x/2 - 3(x + 1)^2 = -4/3")
    assert equation_from_wire(equation_to_wire(eq)) == eq


# --- Lean statement generation -----------------------------------------------------------------------


def test_statement_for_the_brief_example_is_exact():
    s = lean_statement(parse_equation("3(x + 2) = 21"), parse_equation("x + 2 = 7"), "equivalent")
    assert s == (
        "theorem grasp_step (v_x : ℝ) : (((3 : ℝ) * (v_x + (2 : ℝ))) = (21 : ℝ)) ↔ ((v_x + (2 : ℝ)) = (7 : ℝ)) := by\n"
        "  constructor <;> intro h <;> first | linarith | nlinarith [h]\n"
    )


def test_division_by_a_variable_is_refused_because_lean_division_is_total():
    with pytest.raises(UnsupportedForLean) as e:
        lean_statement(parse_equation("x/x = 1"), parse_equation("1 = 1"), "equivalent")
    assert e.value.code == "division_by_non_constant"


def test_constant_division_and_rationals_are_allowed():
    assert "/ (2 : ℝ)" in lean_statement(parse_equation("x/2 = 3"), parse_equation("x = 6"), "equivalent")


def test_statements_contain_only_generated_tokens():
    s = lean_statement(parse_equation("2(x - 1) = -4"), parse_equation("x = -1"), "implies")
    assert "sorry" not in s and "import" not in s and "#" not in s and "axiom" not in s


# --- client policy ----------------------------------------------------------------------------------------


def test_success_is_verified_and_kernel_checked():
    r = client_for(lambda _r: httpx.Response(200, json=ok_body())).verify(req())
    assert (r.status, r.kernel_checked, r.verifier, r.verifier_version) == (Status.VERIFIED, True, "lean", "lean-4.37.1")


def test_a_failed_proof_is_unverified_never_disproved():
    body = ok_body(status="UNVERIFIED", reason_code="proof_not_found", kernel_checked=False)
    assert client_for(lambda _r: httpx.Response(200, json=body)).verify(req()).status is Status.UNVERIFIED


@pytest.mark.parametrize(
    "body",
    [
        ok_body(status="DISPROVED", kernel_checked=False),  # Lean may never disprove
        ok_body(kernel_checked=False),  # VERIFIED must be kernel-checked
        ok_body(status="UNVERIFIED", kernel_checked=True),  # and only VERIFIED may claim it
        ok_body(status="WAT"),
        {"status": "VERIFIED"},
        ["not", "a", "dict"],
    ],
)
def test_contract_violations_are_execution_errors(body):
    r = client_for(lambda _r: httpx.Response(200, json=body)).verify(req())
    assert r.status is Status.EXECUTION_ERROR and r.kernel_checked is False


def test_transport_failures_never_look_like_a_student_error():
    def boom(_r):
        raise httpx.ConnectError("refused")

    def slow(_r):
        raise httpx.ReadTimeout("slow")

    assert client_for(boom).verify(req()).status is Status.EXECUTION_ERROR
    assert client_for(slow).verify(req()).status is Status.TIMEOUT
    assert client_for(lambda _r: httpx.Response(500)).verify(req()).status is Status.EXECUTION_ERROR
    assert client_for(lambda _r: httpx.Response(200, content=b"<html>")).verify(req()).status is Status.EXECUTION_ERROR


# --- background kernel check through the API --------------------------------------------------------------


class FakeLean:
    def __init__(self, status=Status.VERIFIED):
        self.calls = 0
        self.status = status

    def verify(self, request):
        self.calls += 1
        ok = self.status is Status.VERIFIED
        return VerificationResult(self.status, request.claim, "kernel_accepted" if ok else "x", "", "lean", "lean-4.37.1", kernel_checked=ok)


@pytest.fixture
def with_lean(db):
    def install(lean):
        app.dependency_overrides[get_kernel_runner] = lambda: partial(run_kernel_checks, lambda: nullcontext(db), lean)

    yield install
    app.dependency_overrides.pop(get_kernel_runner, None)


def lean_rows(db):
    return list(db.scalars(select(WorkingsVerification).where(WorkingsVerification.verifier == "lean")))


def test_lines_are_upgraded_to_kernel_checked_in_the_background(client, headers, db, with_lean):
    lean = FakeLean()
    with_lean(lean)
    attempt = start(client, headers, 1)
    first = step(client, headers, attempt["id"], 1, solve_lines(attempt["start_equation"], 1)["divide_first"][0]).json()
    assert first["kernel_checked"] is False  # the student's answer did not wait for Lean
    resumed = client.get(f"{BASE}/attempts/{attempt['id']}", headers=headers).json()["steps"][0]
    assert resumed["kernel_checked"] is True and resumed["verified_by"] == "python-exact"
    assert len(lean_rows(db)) == 2 and lean.calls == 1  # first line: transition == original, one Lean call


def test_second_line_checks_both_transition_and_original(client, headers, db, with_lean):
    lean = FakeLean()
    with_lean(lean)
    attempt = start(client, headers, 1)
    for i, line in enumerate(solve_lines(attempt["start_equation"], 1)["divide_first"], start=1):
        step(client, headers, attempt["id"], i, line)
    assert lean.calls == 3 and len(lean_rows(db)) == 4


def test_lines_the_fast_checker_did_not_verify_are_not_sent_to_lean(client, headers, db, with_lean):
    lean = FakeLean()
    with_lean(lean)
    attempt = start(client, headers, 1)
    step(client, headers, attempt["id"], 1, "3x + 2 = 21")  # DISPROVED by the exact verifier
    assert lean.calls == 0 and lean_rows(db) == []


def test_lean_failure_changes_nothing_for_the_student_or_the_marks(client, headers, db, with_lean):
    with_lean(FakeLean(Status.UNVERIFIED))
    attempt = start(client, headers, 1)
    for i, line in enumerate(solve_lines(attempt["start_equation"], 1)["divide_first"], start=1):
        step(client, headers, attempt["id"], i, line)
    result = client.post(f"{BASE}/attempts/{attempt['id']}/finish", headers=headers).json()
    assert result["marks_awarded"] == 3 and result["correctness"] == "correct"
    steps = client.get(f"{BASE}/attempts/{attempt['id']}", headers=headers).json()["steps"]
    assert [s["verification_status"] for s in steps] == ["VERIFIED", "VERIFIED"]
    assert [s["kernel_checked"] for s in steps] == [False, False]
    assert len(lean_rows(db)) >= 2  # stored for diagnostics only


def test_kernel_check_is_idempotent(client, headers, db):
    attempt = start(client, headers, 1)
    s = step(client, headers, attempt["id"], 1, solve_lines(attempt["start_equation"], 1)["divide_first"][0]).json()
    from app.models import WorkingsStep

    step_id = db.scalar(select(WorkingsStep.id).where(WorkingsStep.client_step_id == "s1"))
    lean = FakeLean()
    first = run_kernel_checks(lambda: nullcontext(db), lean, step_id)
    again = run_kernel_checks(lambda: nullcontext(db), lean, step_id)
    assert (first, again) == (2, 0) and lean.calls == 1 and s["sequence"] == 1


def test_a_crashing_runner_never_breaks_the_request(client, headers, db):
    class Boom:
        def verify(self, request):
            raise RuntimeError("lean exploded")

    app.dependency_overrides[get_kernel_runner] = lambda: partial(run_kernel_checks, lambda: nullcontext(db), Boom())
    try:
        attempt = start(client, headers, 1)
        r = step(client, headers, attempt["id"], 1, solve_lines(attempt["start_equation"], 1)["divide_first"][0])
        assert r.status_code == 201 and r.json()["verification_status"] == "VERIFIED"
    finally:
        app.dependency_overrides.pop(get_kernel_runner, None)
