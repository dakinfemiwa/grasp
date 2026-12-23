"""M3: evidence, belief updates, probe choice, and the brief's acceptance scenarios for diagnosis."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.diagnosis import bkt, misconceptions
from app.diagnosis.detectors import (
    DIVIDE_ONE_TERM,
    FIRST_TERM_ONLY,
    ONE_SIDE_ONLY,
    SIGN_ON_TRANSPOSING,
    detect,
)
from app.diagnosis.rebuild import rebuild
from app.diagnosis.select import information_gain, score_probes
from app.knowledge import get_knowledge
from app.knowledge.schema import BktParams, Likelihood
from app.mathematics.parse import parse_equation
from app.models import (
    DiagnosticDecision,
    LearningEvent,
    MisconceptionEvidence,
    SkillEvidence,
    StudentMisconceptionState,
    StudentSkillState,
    WorkingsAttempt,
)

BASE = "/api/v1"
PARAMS = BktParams(p0=0.4, learn=0.2, slip=0.1, guess=0.2)


@pytest.fixture
def headers(client: TestClient, make_token: Callable[..., str]) -> dict[str, str]:
    signed_in = {"Authorization": f"Bearer {make_token()}"}
    opt_in(client, signed_in)
    return signed_in


def opt_in(client: TestClient, headers: dict[str, str], on: bool = True) -> None:
    r = client.put(f"{BASE}/me/settings", json={"adaptive_enabled": on}, headers=headers)
    assert r.status_code == 200, r.json()


def start(client, headers, seed=1, family=None) -> dict:
    body = {"seed": seed, **({"family_id": family} if family else {})}
    r = client.post(f"{BASE}/workings/attempts", json=body, headers=headers)
    assert r.status_code == 201, r.json()
    return r.json()


def step(client, headers, attempt_id, seq, text, sid=None) -> dict:
    body = {"client_step_id": sid or f"s{seq}", "sequence": seq, "workings": {"format": "math", "expression": text}}
    r = client.post(f"{BASE}/workings/attempts/{attempt_id}/steps", json=body, headers=headers)
    assert r.status_code in (200, 201), r.json()
    return r.json()


def numbers(attempt) -> tuple[int, int, int]:
    """a, b, c of a(x + b) = c."""
    a, rest = attempt["start_equation"].split("(x ")
    b, c = rest.split(") = ")
    return int(a), int(b.replace(" ", "")), int(c)


def first_term_only_line(attempt) -> str:
    a, b, c = numbers(attempt)
    return f"{a}x {'+' if b > 0 else '-'} {abs(b)} = {c}"


def probability(db: Session, mid: str) -> float | None:
    return db.scalar(select(StudentMisconceptionState.probability).where(StudentMisconceptionState.misconception_id == mid))


def count(db: Session, model) -> int:
    return db.scalar(select(func.count()).select_from(model))


def seeds_with_expanding(n: int) -> list[int]:
    from app.workings.questions import generate

    return [s for s in range(60) if int(generate(s).start_equation.split("(")[0]) > 1][:n]


# --- the model itself ----------------------------------------------------------------------------


def test_bkt_uses_the_brief_formulas():
    p, s, g = 0.4, 0.1, 0.2
    assert bkt.posterior(p, True, s, g) == pytest.approx(p * (1 - s) / (p * (1 - s) + (1 - p) * g))
    assert bkt.posterior(p, False, s, g) == pytest.approx(p * s / (p * s + (1 - p) * (1 - g)))
    after = bkt.posterior(p, True, s, g)
    assert bkt.update(p, True, PARAMS, learn=True) == pytest.approx(after + (1 - after) * PARAMS.learn)


@pytest.mark.parametrize("p", [0.0, 1.0, 0.5])
@pytest.mark.parametrize("correct", [True, False])
def test_bkt_stays_inside_bounds(p, correct):
    for _ in range(50):
        p = bkt.update(p, correct, PARAMS, learn=True)
        assert bkt.FLOOR <= p <= bkt.CEILING


def test_weak_evidence_moves_less_than_full_evidence():
    assert 0.4 < bkt.update(0.4, True, PARAMS, strength=0.3) < bkt.update(0.4, True, PARAMS)


def test_one_match_raises_and_a_correct_answer_lowers_a_misconception():
    assert misconceptions.update(0.1, "matches") > 0.5
    assert misconceptions.update(0.1, "correct") < 0.1


def test_an_uninformative_question_has_no_information_gain():
    same = Likelihood(correct=0.5, matches=0.2, other_wrong=0.3)
    assert information_gain(0.3, same, same) == pytest.approx(0.0, abs=1e-12)
    assert information_gain(0.3, misconceptions.GENERIC_HELD, misconceptions.GENERIC_NOT_HELD) > 0


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ("3(x+2)=21", "3x+2=21", [FIRST_TERM_ONLY]),
        ("-3(x-4)=21", "-3x-4=21", [FIRST_TERM_ONLY]),
        ("3x+6=21", "x+6=7", [DIVIDE_ONE_TERM]),
        ("x+6=21", "x=27", [SIGN_ON_TRANSPOSING]),
        ("3x+6=21", "3x=21", [ONE_SIDE_ONLY]),
        ("3(x+2)=21", "x+2=21", [ONE_SIDE_ONLY]),
        ("3(x+2)=21", "x=100", []),  # a generic wrong line is evidence for nothing specific
    ],
)
def test_detectors_match_only_their_signature(before, after, expected):
    assert detect("equation", parse_equation(before), parse_equation(after)) == expected


# --- evidence from real submissions ---------------------------------------------------------------


def test_correct_steps_are_credited_to_the_demonstrated_skills_only(client, headers, db):
    attempt = start(client, headers)
    a, b, c = numbers(attempt)
    step(client, headers, attempt["id"], 1, f"x {'+' if b > 0 else '-'} {abs(b)} = {c // a}")
    skills = {r.skill_id for r in db.scalars(select(SkillEvidence))}
    assert skills == {"algebra.solve.multiply_divide", "algebra.equality.balance"}


def test_a_wrong_expansion_is_recorded_as_a_possible_pattern_not_a_certainty(client, headers, db):
    seed = seeds_with_expanding(1)[0]
    attempt = start(client, headers, seed)
    step(client, headers, attempt["id"], 1, first_term_only_line(attempt))
    row = db.scalar(select(StudentMisconceptionState))
    assert row.misconception_id == FIRST_TERM_ONLY and row.supporting_items == 1
    summary = client.get(f"{BASE}/students/me/knowledge", headers=headers).json()
    assert summary["worth_checking"] == []  # one error is never reported


def test_repeated_errors_on_different_questions_are_reported_and_a_single_slip_is_not(client, headers, db):
    for seed in seeds_with_expanding(2):
        attempt = start(client, headers, seed)
        step(client, headers, attempt["id"], 1, first_term_only_line(attempt))
    summary = client.get(f"{BASE}/students/me/knowledge", headers=headers).json()
    assert [w["id"] for w in summary["worth_checking"]] == [FIRST_TERM_ONLY]
    assert "probability" not in str(summary)


def test_the_same_question_counts_once_however_often_the_error_is_repeated(client, headers, db):
    seed = seeds_with_expanding(1)[0]
    attempt = start(client, headers, seed)
    wrong = first_term_only_line(attempt)
    step(client, headers, attempt["id"], 1, wrong)
    once = probability(db, FIRST_TERM_ONLY)
    step(client, headers, attempt["id"], 1, wrong)  # network retry of the same line
    again = start(client, headers, seed)
    step(client, headers, again["id"], 1, wrong)
    assert probability(db, FIRST_TERM_ONLY) == once
    assert db.scalar(select(StudentMisconceptionState.supporting_items)) == 1


def test_a_correct_unassisted_expansion_counts_against_the_pattern(client, headers, db):
    seeds = seeds_with_expanding(2)
    attempt = start(client, headers, seeds[0])
    step(client, headers, attempt["id"], 1, first_term_only_line(attempt))
    high = probability(db, FIRST_TERM_ONLY)
    other = start(client, headers, seeds[1])
    a, b, c = numbers(other)
    step(client, headers, other["id"], 1, f"{a}x {'+' if a * b > 0 else '-'} {abs(a * b)} = {c}")
    assert probability(db, FIRST_TERM_ONLY) < high


def test_lines_the_checker_cannot_decide_leave_no_evidence(client, headers, db):
    attempt = start(client, headers)
    body = step(client, headers, attempt["id"], 1, "x*x*x = 8")
    assert body["verification_status"] == "UNVERIFIED"
    assert count(db, LearningEvent) == 0 and count(db, StudentSkillState) == 0


def test_answer_only_is_weak_evidence(client, headers, db):
    from app.workings.questions import generate

    attempt = start(client, headers)
    step(client, headers, attempt["id"], 1, f"x = {generate(1).solution}")
    rows = db.scalars(select(SkillEvidence)).all()
    assert rows and all(r.kind == "answer_only" and r.strength < 0.5 and not r.learning_opportunity for r in rows)


def test_assisted_work_is_kept_but_moves_nothing(client, headers, db):
    attempt = start(client, headers)
    db.add(LearningEvent(
        user_id=db.scalar(select(WorkingsAttempt.user_id)), attempt_id=attempt["id"], idempotency_key="hint",
        event_type="intervention_shown", schema_version=1, payload={}, content_release="t", content_hash="t" * 64,
    ))
    db.commit()
    a, b, c = numbers(attempt)
    step(client, headers, attempt["id"], 1, f"x {'+' if b > 0 else '-'} {abs(b)} = {c // a}")
    assert count(db, SkillEvidence) > 0 and count(db, StudentSkillState) == 0


def test_rebuild_reproduces_the_same_states_twice(client, headers, db):
    for seed in seeds_with_expanding(3):
        attempt = start(client, headers, seed)
        step(client, headers, attempt["id"], 1, first_term_only_line(attempt))

    def snapshot():
        return (
            [(r.skill_id, r.mastery, r.evidence_count) for r in db.scalars(select(StudentSkillState).order_by(StudentSkillState.skill_id))],
            [(r.misconception_id, r.probability) for r in db.scalars(select(StudentMisconceptionState).order_by(StudentMisconceptionState.misconception_id))],
        )

    live = snapshot()
    events = count(db, MisconceptionEvidence)
    assert rebuild(db)[0] == 0 and snapshot() == live
    assert rebuild(db)[0] == 0 and snapshot() == live
    assert count(db, MisconceptionEvidence) == events


def test_a_diagnosis_failure_never_fails_the_line_and_can_be_replayed(client, headers, db, monkeypatch):
    from app.diagnosis import service

    def boom(*args):
        raise RuntimeError("boom")

    with monkeypatch.context() as m:
        m.setattr(service, "record_step", boom)
        attempt = start(client, headers, seeds_with_expanding(1)[0])
        assert step(client, headers, attempt["id"], 1, first_term_only_line(attempt))["verification_status"] == "DISPROVED"
    assert count(db, LearningEvent) == 0
    assert rebuild(db)[0] == 1 and probability(db, FIRST_TERM_ONLY) is not None


# --- choosing the next question -------------------------------------------------------------------


def test_next_question_is_deterministic_logged_and_leaks_nothing(client, headers, db):
    first = client.post(f"{BASE}/diagnosis/next", headers=headers).json()
    assert set(first) == {"family_id", "seed", "title", "reason_label"}
    assert client.post(f"{BASE}/diagnosis/next", headers=headers).json() == first
    decision = db.scalar(select(DiagnosticDecision))
    assert count(db, DiagnosticDecision) == 1 and decision.candidates and decision.beliefs["misconceptions"]


def test_a_recommended_question_is_diagnostic_and_teaches_nothing(client, headers, db):
    chosen = client.post(f"{BASE}/diagnosis/next", headers=headers).json()
    attempt = start(client, headers, chosen["seed"], chosen["family_id"])
    assert db.get(WorkingsAttempt, attempt["id"]).purpose == "diagnostic"
    step(client, headers, attempt["id"], 1, "0")
    assert not any(r.learning_opportunity for r in db.scalars(select(SkillEvidence)))
    assert count(db, MisconceptionEvidence) > 0  # a wrong probe answer is informative
    assert start(client, headers, 5)["id"] and db.scalars(select(WorkingsAttempt.purpose)).all()[-1] == "practice"


def test_repeated_evidence_changes_which_probe_is_chosen():
    knowledge = get_knowledge()
    calm = {
        "skills": {s.id: s.bkt.p0 for s in knowledge.skills.values()},
        "misconceptions": {m.id: m.prior for m in knowledge.misconceptions.values()},
    }
    suspicious = {**calm, "misconceptions": {**calm["misconceptions"], "algebra.solve.divide_one_term": 0.6}}
    assert score_probes(suspicious, knowledge, [])[0]["probe"] != score_probes(calm, knowledge, [])[0]["probe"]


def test_evidence_and_recommendations_are_per_student(client, headers, make_token, db):
    seed = seeds_with_expanding(1)[0]
    attempt = start(client, headers, seed)
    step(client, headers, attempt["id"], 1, first_term_only_line(attempt))
    other = {"Authorization": f"Bearer {make_token('user_other')}"}
    summary = client.get(f"{BASE}/students/me/knowledge", headers=other).json()
    assert all(s["evidence_count"] == 0 for s in summary["skills"])
    assert client.post(f"{BASE}/diagnosis/next").status_code == 401
