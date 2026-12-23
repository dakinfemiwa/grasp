from collections.abc import Callable

import pytest
from sqlalchemy import select

from app.interpretation.benchmark import measure
from app.interpretation.dataset import EVAL_DIR, held_out, synthetic
from app.interpretation.grammar import interpret
from app.mathematics.parse import parse_equation
from app.mathematics.rules import DIVIDE_BOTH, SUBTRACT_BOTH, parse_claimed_reason, propose
from app.models import WorkingsInterpretation

BASE = "/api/v1/workings/attempts"


@pytest.fixture
def headers(make_token: Callable[..., str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token()}"}


@pytest.mark.parametrize(
    ("text", "rule", "argument"),
    [
        ("I divded both sides by three", DIVIDE_BOTH, "3"),
        ("take 6 away", SUBTRACT_BOTH, "6"),
        ("minus 6 from 21", SUBTRACT_BOTH, "6"),
        ("subtract 2x from both sides", SUBTRACT_BOTH, "2x"),
    ],
)
def test_grammar_reads_common_wordings(text, rule, argument):
    result = interpret(text)
    assert result and (result.rule_id, result.argument) == (rule, argument)


@pytest.mark.parametrize("text", ["", "I did not divide by 3", "add 2 then divide by 3", "guessed", "rm -rf /", "__import__"])
def test_grammar_abstains_rather_than_guess(text):
    assert interpret(text) is None


def test_move_across_is_only_resolved_by_the_line_itself():
    context = propose(parse_equation("x+6=21"), parse_equation("x=15"))
    moved = interpret("moved the 6 to the other side", context)
    assert moved and (moved.rule_id, moved.argument) == (SUBTRACT_BOTH, "6")
    assert interpret("moved the 6 to the other side") is None


def test_grammar_meets_its_targets_on_the_synthetic_dev_split():
    m = measure(interpret, synthetic("dev"))
    baseline = measure(lambda text, c: parse_claimed_reason(text), synthetic("dev"))
    assert m["repeatable"] and m["accepted_accuracy"] >= 0.99 and m["false_acceptance"] == 0
    assert m["coverage"] > baseline["coverage"]


def test_blank_held_out_template_contributes_nothing():
    assert held_out(EVAL_DIR / "held_out_template.csv") == []


def test_an_explicit_choice_is_checked_against_what_the_line_did(client, headers, db):
    attempt = client.post(BASE, json={"seed": 1}, headers=headers).json()
    a, rest = attempt["start_equation"].split("(x ")
    b, c = rest.split(") = ")
    line = f"x {b} = {int(c) // int(a)}"

    def post(seq, text, operation):
        body = {"client_step_id": f"s{seq}", "sequence": seq, "workings": {"format": "math", "expression": text},
                "claimed_operation": operation}
        return client.post(f"{BASE}/{attempt['id']}/steps", json=body, headers=headers)

    bad = post(1, line, {"rule_id": DIVIDE_BOTH, "argument": "import os"})
    assert bad.status_code == 422
    body = post(1, line, {"rule_id": SUBTRACT_BOTH, "argument": "99"}).json()
    assert body["claimed_reason_status"] == "inconsistent" and body["verification_status"] == "VERIFIED"
    assert [c["rule_id"] for c in body["candidate_operations"]] in ([DIVIDE_BOTH], [])  # not the claim
    assert "explicit" in db.scalars(select(WorkingsInterpretation.source)).all()
