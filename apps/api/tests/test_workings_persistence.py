"""Stored, append-only marking: idempotent, auditable, re-evaluable."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import WorkingsMarkRun
from app.workings import rubric, service
from app.workings.remark import remark
from app.workings.rubric import MarkResult, StepEvidence, evidence_hash, mark
from tests.test_workings_api import BASE, headers, solve_lines, start, step  # noqa: F401 (fixtures)


def _finished(client, headers, seed=1, route="divide_first"):
    attempt = start(client, headers, seed)
    for i, line in enumerate(solve_lines(attempt["start_equation"], seed)[route], start=1):
        step(client, headers, attempt["id"], i, line)
    result = client.post(f"{BASE}/attempts/{attempt['id']}/finish", headers=headers).json()
    return attempt["id"], result


def _runs(db: Session, attempt_id: int) -> list[WorkingsMarkRun]:
    return list(db.scalars(select(WorkingsMarkRun).where(WorkingsMarkRun.attempt_id == attempt_id).order_by(WorkingsMarkRun.id)))


def test_finishing_stores_exactly_one_run_even_if_repeated(client, headers, db):
    attempt_id, first = _finished(client, headers)
    for _ in range(3):
        assert client.post(f"{BASE}/attempts/{attempt_id}/finish", headers=headers).json() == first
    runs = _runs(db, attempt_id)
    assert len(runs) == 1
    assert (runs[0].marks_awarded, runs[0].marks_available) == (3, 3)
    assert runs[0].rubric_id == rubric.RUBRIC_ID and runs[0].rubric_version == rubric.RUBRIC_VERSION


def test_stored_result_round_trips_exactly(client, headers, db):
    attempt_id, api_result = _finished(client, headers, route="expand_first")
    stored = MarkResult.from_json(_runs(db, attempt_id)[0].result_json)
    assert stored.marks_awarded == api_result["marks_awarded"]
    assert [c.id for c in stored.criteria] == [c["id"] for c in api_result["criteria"]]
    assert MarkResult.from_json(stored.to_json()) == stored


def test_resume_shows_the_stored_marking_not_a_recomputation(client, headers, db, monkeypatch):
    attempt_id, first = _finished(client, headers)
    # Even if marking code changed afterwards, an already-stored result is what the student sees.
    monkeypatch.setattr(service, "mark", lambda evidence: pytest.fail("must not re-mark a finished attempt"))
    resumed = client.get(f"{BASE}/attempts/{attempt_id}", headers=headers).json()
    assert resumed["result"] == first


def test_a_new_rubric_version_appends_a_run_and_keeps_the_old_one(client, headers, db, monkeypatch):
    attempt_id, _ = _finished(client, headers)
    assert remark(db) == (1, 0)  # same rubric + same evidence: nothing to add
    monkeypatch.setattr(rubric, "RUBRIC_VERSION", 2)
    monkeypatch.setattr(service, "RUBRIC_VERSION", 2)
    assert remark(db) == (1, 1)
    assert remark(db) == (1, 0)  # running it again is a no-op
    runs = _runs(db, attempt_id)
    assert [r.rubric_version for r in runs] == [1, 2]  # the version-1 marking is still there, untouched
    latest = client.get(f"{BASE}/attempts/{attempt_id}", headers=headers).json()["result"]
    assert latest["rubric_version"] == 2


def test_remark_only_touches_finished_attempts(client, headers, db):
    attempt = start(client, headers)
    step(client, headers, attempt["id"], 1, "x = 1")
    assert remark(db) == (0, 0)
    assert _runs(db, attempt["id"]) == []


def test_duplicate_run_is_rejected_by_the_database(client, headers, db):
    attempt_id, _ = _finished(client, headers)
    first = _runs(db, attempt_id)[0]
    db.add(
        WorkingsMarkRun(
            attempt_id=attempt_id, rubric_id=first.rubric_id, rubric_version=first.rubric_version,
            marks_awarded=0, marks_available=3, result_json="{}", evidence_hash=first.evidence_hash,
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_evidence_hash_is_order_independent_and_sensitive_to_content():
    a = StepEvidence(1, False, "VERIFIED", "VERIFIED", frozenset({"algebra.divide_both"}), "matched", "not_given")
    b = StepEvidence(2, True, "VERIFIED", "VERIFIED", frozenset({"algebra.subtract_both"}), "matched", "not_given")
    assert evidence_hash([a, b]) == evidence_hash([b, a])
    changed = StepEvidence(2, False, "VERIFIED", "VERIFIED", frozenset({"algebra.subtract_both"}), "matched", "not_given")
    assert evidence_hash([a, b]) != evidence_hash([a, changed])
    assert mark([a, b]) == mark([b, a])


def test_deleting_an_attempt_removes_its_runs(client, headers, db):
    from app.models import WorkingsAttempt

    attempt_id, _ = _finished(client, headers)
    db.delete(db.get(WorkingsAttempt, attempt_id))
    db.commit()
    assert db.scalar(select(func.count()).select_from(WorkingsMarkRun)) == 0
