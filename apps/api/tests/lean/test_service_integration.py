"""Against the REAL Lean service. Skipped unless LEAN_SERVICE_URL is set.

Run inside the compose network (the service is not reachable from the host):
  docker compose --profile lean up -d --build lean
  docker compose --profile lean run --rm --no-deps -v ./apps/api:/app -e LEAN_SERVICE_URL=http://lean:8080 api \
      python -m pytest tests/lean -q
"""

import os
import statistics

import httpx
import pytest

from app.mathematics.parse import parse_equation
from app.mathematics.syntax import MathState
from app.mathematics.wire import equation_to_wire
from app.verification import Claim, Status, VerificationRequest
from app.verification.lean_client import LeanVerifier

URL = os.environ.get("LEAN_SERVICE_URL")
pytestmark = [pytest.mark.lean, pytest.mark.skipif(not URL, reason="LEAN_SERVICE_URL not set")]


@pytest.fixture(scope="module")
def lean() -> LeanVerifier:
    return LeanVerifier(URL, timeout_s=60)


def check(lean, a, b, claim=Claim.EQUIVALENT):
    return lean.verify(VerificationRequest(MathState(parse_equation(a)), MathState(parse_equation(b)), claim))


def test_service_is_healthy():
    assert httpx.get(f"{URL}/health", timeout=10).json()["status"] == "ok"


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("3(x + 2) = 21", "x + 2 = 7"),  # divide both sides by 3
        ("x + 2 = 7", "x = 5"),  # subtract 2
        ("3(x + 2) = 21", "3x + 6 = 21"),  # expand
        ("3x + 6 = 21", "3x = 15"),
        ("3x = 15", "x = 5"),
        ("x/2 - 1 = 3", "x = 8"),
    ],
)
def test_valid_transitions_are_kernel_verified(lean, a, b):
    r = check(lean, a, b)
    assert (r.status, r.kernel_checked, r.verifier) == (Status.VERIFIED, True, "lean"), r


def test_a_non_equivalent_step_is_never_verified_and_never_disproved(lean):
    r = check(lean, "3(x + 2) = 21", "3x + 2 = 21")
    assert r.status is Status.UNVERIFIED and r.kernel_checked is False


def test_squaring_is_not_an_equivalence_but_is_an_implication(lean):
    assert check(lean, "x^2 = 9", "x = 3").status is Status.UNVERIFIED  # x = -3 is a counterexample
    assert check(lean, "x = 3", "x^2 = 9", Claim.IMPLIES).status is Status.VERIFIED


def test_division_by_a_variable_is_refused(lean):
    r = check(lean, "x/x = 1", "1 = 1")
    assert r.status is Status.UNVERIFIED and r.reason_code == "division_by_non_constant"


def test_results_are_repeatable(lean):
    outcomes = {(check(lean, "3(x + 2) = 21", "x + 2 = 7").status) for _ in range(5)}
    assert outcomes == {Status.VERIFIED}


def test_hostile_payloads_are_rejected_without_executing_anything():
    ok = {"t": "num", "n": 1, "d": 1}
    bad = [
        {"contract_version": 1, "claim": "equivalent", "domain": "real",
         "before": {"lhs": {"t": "var", "name": "x) := by sorry --"}, "rhs": ok}, "after": {"lhs": ok, "rhs": ok}},
        {"contract_version": 1, "claim": "equivalent", "domain": "real", "before": "theorem t : True := trivial", "after": {}},
        {"contract_version": 99, "claim": "equivalent", "domain": "real"},
    ]
    for body in bad:
        r = httpx.post(f"{URL}/verify", json=body, timeout=30)
        assert r.status_code == 400 and r.json()["status"] == "EXECUTION_ERROR"
    assert httpx.post(f"{URL}/verify", content=b"x" * 100_000, timeout=30).status_code == 413
    assert httpx.post(f"{URL}/verify", content=b"not json", timeout=30).status_code == 400


def test_latency_is_reported_for_the_record(lean):
    times = [check(lean, "3(x + 2) = 21", "x + 2 = 7").latency_ms for _ in range(5)]
    print(f"lean proof latency ms: median={statistics.median(times):.0f} max={max(times):.0f}")
    assert max(times) < 30_000
