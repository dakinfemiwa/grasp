"""Diagnosis: append-only observations and decisions, plus rebuildable belief projections.

`learning_events`, `skill_evidence`, `misconception_evidence` and `diagnostic_decisions` are never edited.
`student_*_states` are projections of the evidence: safe to delete and rebuild (app.diagnosis.rebuild).
No probability here is a calibrated estimate of a person's ability.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, JSONType, TZDateTime, utcnow


def _user_fk() -> Mapped[int]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)


class LearningEvent(Base):
    """One thing that happened. The idempotency key makes retries and re-extraction harmless."""

    __tablename__ = "learning_events"
    __table_args__ = (UniqueConstraint("user_id", "idempotency_key", name="uq_learning_events_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = _user_fk()
    attempt_id: Mapped[int | None] = mapped_column(
        ForeignKey("workings_attempts.id", ondelete="CASCADE"), index=True, nullable=True
    )
    idempotency_key: Mapped[str] = mapped_column(String(120))
    event_type: Mapped[str] = mapped_column(String(30))  # step | intervention_shown
    schema_version: Mapped[int] = mapped_column(Integer)
    assisted: Mapped[bool] = mapped_column(Boolean, default=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType)
    content_release: Mapped[str] = mapped_column(String(120))
    content_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)

    skill_evidence: Mapped[list["SkillEvidence"]] = relationship(cascade="all, delete-orphan", order_by="SkillEvidence.id")
    misconception_evidence: Mapped[list["MisconceptionEvidence"]] = relationship(
        cascade="all, delete-orphan", order_by="MisconceptionEvidence.id"
    )


class SkillEvidence(Base):
    __tablename__ = "skill_evidence"
    __table_args__ = (
        UniqueConstraint("event_id", "skill_id", name="uq_skill_evidence_event_skill"),
        CheckConstraint("strength > 0 AND strength <= 1", name="strength_range"),
        CheckConstraint("kind IN ('demonstrated', 'inferred', 'answer_only')", name="kind_valid"),
        Index("ix_skill_evidence_user_skill", "user_id", "skill_id", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    event_id: Mapped[int] = mapped_column(ForeignKey("learning_events.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[str] = mapped_column(String(80))
    skill_revision: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20))
    correct: Mapped[bool] = mapped_column(Boolean)
    strength: Mapped[float] = mapped_column(Float)
    learning_opportunity: Mapped[bool] = mapped_column(Boolean)
    assisted: Mapped[bool] = mapped_column(Boolean)
    attribution_version: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class MisconceptionEvidence(Base):
    __tablename__ = "misconception_evidence"
    __table_args__ = (
        UniqueConstraint("event_id", "misconception_id", name="uq_misconception_evidence_event"),
        CheckConstraint("response IN ('correct', 'matches', 'other_wrong')", name="response_valid"),
        Index("ix_misconception_evidence_user", "user_id", "misconception_id", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    event_id: Mapped[int] = mapped_column(ForeignKey("learning_events.id", ondelete="CASCADE"), index=True)
    misconception_id: Mapped[str] = mapped_column(String(80))
    misconception_revision: Mapped[int] = mapped_column(Integer)
    response: Mapped[str] = mapped_column(String(20))  # matches = supports; correct = contradicts
    item_key: Mapped[str] = mapped_column(String(80))  # family:seed, so one question counts once
    probe_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    assisted: Mapped[bool] = mapped_column(Boolean)
    detector_version: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class StudentSkillState(Base):
    __tablename__ = "student_skill_states"
    __table_args__ = (
        UniqueConstraint("user_id", "skill_id", "model_version", name="uq_student_skill_states_key"),
        CheckConstraint("mastery >= 0 AND mastery <= 1", name="mastery_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = _user_fk()
    skill_id: Mapped[str] = mapped_column(String(80))
    skill_revision: Mapped[int] = mapped_column(Integer)
    model_version: Mapped[str] = mapped_column(String(20))
    mastery: Mapped[float] = mapped_column(Float)
    evidence_count: Mapped[int] = mapped_column(Integer)
    # Similar and repeated questions count for less than one each (app.diagnosis.exposure).
    effective_evidence: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    content_hash: Mapped[str] = mapped_column(String(64))


class StudentMisconceptionState(Base):
    __tablename__ = "student_misconception_states"
    __table_args__ = (
        UniqueConstraint("user_id", "misconception_id", "model_version", name="uq_student_misconception_states_key"),
        CheckConstraint("probability >= 0 AND probability <= 1", name="probability_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = _user_fk()
    misconception_id: Mapped[str] = mapped_column(String(80))
    misconception_revision: Mapped[int] = mapped_column(Integer)
    model_version: Mapped[str] = mapped_column(String(20))
    probability: Mapped[float] = mapped_column(Float)
    supporting_items: Mapped[int] = mapped_column(Integer)  # distinct questions showing the pattern
    contradicting_items: Mapped[int] = mapped_column(Integer)
    content_hash: Mapped[str] = mapped_column(String(64))


class DiagnosticDecision(Base):
    __tablename__ = "diagnostic_decisions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = _user_fk()
    policy_version: Mapped[str] = mapped_column(String(20))
    content_hash: Mapped[str] = mapped_column(String(64))
    probe_id: Mapped[str] = mapped_column(String(80))
    family_id: Mapped[str] = mapped_column(String(60))
    seed: Mapped[int] = mapped_column(Integer)
    rationale: Mapped[str] = mapped_column(Text)
    beliefs: Mapped[dict[str, Any]] = mapped_column(JSONType)
    candidates: Mapped[list[Any]] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class StrategyEvaluation(Base):
    """Qualitative observations about the route taken. Append-only; never affects marks."""

    __tablename__ = "strategy_evaluations"
    __table_args__ = (UniqueConstraint("attempt_id", "methodology_version", "evidence_hash", name="uq_strategy_evaluations_evidence"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("workings_attempts.id", ondelete="CASCADE"), index=True)
    methodology_version: Mapped[str] = mapped_column(String(20))
    evidence_hash: Mapped[str] = mapped_column(String(64))
    observations: Mapped[list[Any]] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
