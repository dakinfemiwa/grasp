from collections.abc import Callable

import pytest

from app.workings.questions import EXPAND_LINEAR, EXPAND_NEGATIVE, EXPAND_NUMERIC, FAMILY_IDS, generate

BASE = "/api/v1/workings"


@pytest.fixture
def headers(make_token: Callable[..., str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token()}"}


def start(client, headers, family, seed=3):
    r = client.post(f"{BASE}/attempts", json={"family_id": family, "seed": seed}, headers=headers)
    assert r.status_code == 201, r.json()
    return r.json()


def step(client, headers, attempt_id, text, seq=1):
    body = {"client_step_id": f"s{seq}", "sequence": seq, "workings": {"format": "math", "expression": text}}
    r = client.post(f"{BASE}/attempts/{attempt_id}/steps", json=body, headers=headers)
    assert r.status_code == 201, r.json()
    return r.json()


@pytest.mark.parametrize("family", FAMILY_IDS)
def test_every_family_generates_deterministically_across_seeds(family):
    for seed in range(100):
        assert generate(seed, family) == generate(seed, family)


@pytest.mark.parametrize("family", [EXPAND_LINEAR, EXPAND_NEGATIVE, EXPAND_NUMERIC])
def test_the_misconception_signature_is_disproved_and_not_read_as_an_operation(client, headers, family):
    attempt = start(client, headers, family)
    assert attempt["kind"] == "expand"
    wrong = generate(3, family).signatures["algebra.expand.first_term_only"]
    body = step(client, headers, attempt["id"], wrong)
    assert body["verification_status"] == "DISPROVED"
    assert body["candidate_operations"] == []  # not "subtract 4 from both sides"


def test_correct_expansion_is_verified_credited_and_marked(client, headers):
    attempt = start(client, headers, EXPAND_LINEAR)
    a, rest = attempt["start_equation"].split("(x ")
    b = int(rest.rstrip(")").replace(" ", ""))
    body = step(client, headers, attempt["id"], f"{a}x {'+' if b > 0 else '-'} {abs(int(a) * b)}")
    assert body["verification_status"] == "VERIFIED" and body["goal_reached"] and body["next_action"] == "done"
    assert [c["rule_id"] for c in body["candidate_operations"]] == ["algebra.expand_brackets"]
    result = client.post(f"{BASE}/attempts/{attempt['id']}/finish", headers=headers).json()
    assert (result["marks_awarded"], result["marks_available"], result["rubric_id"]) == (1, 1, "ALG-EXPAND-MARKS")


def test_numeric_question_is_not_finished_until_it_is_a_number(client, headers):
    attempt = start(client, headers, EXPAND_NUMERIC)
    q = attempt["start_equation"]  # a(b + c)
    a, rest = q.split("(")
    b, c = (int(v) for v in rest.rstrip(")").split("+"))
    partial = step(client, headers, attempt["id"], f"{a}*{b} + {a}*{c}")
    assert partial["verification_status"] == "VERIFIED" and not partial["goal_reached"]
    assert step(client, headers, attempt["id"], str(int(a) * (b + c)), seq=2)["goal_reached"]
