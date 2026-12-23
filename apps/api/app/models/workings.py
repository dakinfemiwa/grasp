"""Student workings: attempts, the lines a student writes, how each was interpreted and verified.

Tables are prefixed `workings_` to keep them apart from the structured-answer practice flow.
Rows are append-only observations: nothing here is a mastery estimate.
"""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TZDateTime, utcnow


class WorkingsAttempt(Base):
    __tablename__ = "workings_attempts"
    __table_args__ = (
        CheckConstraint("status IN ('in_progress', 'finished')", name="status_valid"),
        CheckConstraint("purpose IN ('practice', 'diagnostic')", name="purpose_valid"),
        Index("ix_workings_attempts_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    family_id: Mapped[str] = mapped_column(String(60))
    family_version: Mapped[int] = mapped_column(Integer)
    seed: Mapped[int] = mapped_column(Integer)
    start_equation: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), default="in_progress")
    # "diagnostic": the question was chosen to learn what the student knows, so it is not a teaching opportunity.
    purpose: Mapped[str] = mapped_column(String(20), default="practice", server_default="practice")
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)

    steps: Mapped[list["WorkingsStep"]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan", order_by="WorkingsStep.sequence"
    )
    mark_runs: Mapped[list["WorkingsMarkRun"]] = relationship(
        cascade="all, delete-orphan", order_by="WorkingsMarkRun.id"
    )


class WorkingsStep(Base):
    __tablename__ = "workings_steps"
    __table_args__ = (
        UniqueConstraint("attempt_id", "sequence", name="uq_workings_steps_sequence"),
        UniqueConstraint("attempt_id", "client_step_id", name="uq_workings_steps_client_step"),
        CheckConstraint("sequence >= 1", name="sequence_positive"),
        CheckConstraint("interpretation_status IN ('matched', 'ambiguous', 'unknown')", name="interpretation_valid"),
        CheckConstraint(
            "claim_status IN ('consistent', 'inconsistent', 'unrecognised', 'not_given')", name="claim_status_valid"
        ),
        CheckConstraint("consistent_with_original IN ('yes', 'no', 'unknown')", name="original_valid"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("workings_attempts.id", ondelete="CASCADE"))
    sequence: Mapped[int] = mapped_column(Integer)
    client_step_id: Mapped[str] = mapped_column(String(64))
    surface_text: Mapped[str] = mapped_column(String(120))  # what the student typed
    canonical_text: Mapped[str] = mapped_column(Text)  # deterministic AST serialisation
    claimed_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    interpretation_status: Mapped[str] = mapped_column(String(20))
    claim_status: Mapped[str] = mapped_column(String(20))
    consistent_with_original: Mapped[str] = mapped_column(String(10))
    goal_reached: Mapped[bool] = mapped_column(Boolean, default=False)
    # True only if adaptive tracking was on when the line was written; nothing else may be profiled.
    profiling_eligible: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)

    attempt: Mapped[WorkingsAttempt] = relationship(back_populates="steps")
    interpretations: Mapped[list["WorkingsInterpretation"]] = relationship(
        cascade="all, delete-orphan", order_by="WorkingsInterpretation.id"
    )
    verifications: Mapped[list["WorkingsVerification"]] = relationship(
        cascade="all, delete-orphan", order_by="WorkingsVerification.id"
    )

    @property
    def demonstrated(self) -> list["WorkingsInterpretation"]:
        """What the line itself shows, excluding what the student said they did."""
        return [i for i in self.interpretations if i.source == "state_difference"]


class WorkingsInterpretation(Base):
    """One candidate operation for a step. Several can exist: ambiguity is kept, not resolved."""

    __tablename__ = "workings_interpretations"

    id: Mapped[int] = mapped_column(primary_key=True)
    step_id: Mapped[int] = mapped_column(ForeignKey("workings_steps.id", ondelete="CASCADE"), index=True)
    rule_id: Mapped[str] = mapped_column(String(80))
    rule_revision: Mapped[int] = mapped_column(Integer)
    argument: Mapped[str | None] = mapped_column(String(60), nullable=True)
    source: Mapped[str] = mapped_column(String(30))  # state_difference | explicit | parser
    matcher_version: Mapped[str] = mapped_column(String(20))


class WorkingsVerification(Base):
    __tablename__ = "workings_verifications"
    __table_args__ = (
        CheckConstraint("scope IN ('transition', 'original')", name="scope_valid"),
        CheckConstraint(
            "status IN ('VERIFIED', 'DISPROVED', 'UNVERIFIED', 'EXECUTION_ERROR', 'TIMEOUT')", name="status_valid"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    step_id: Mapped[int] = mapped_column(ForeignKey("workings_steps.id", ondelete="CASCADE"), index=True)
    scope: Mapped[str] = mapped_column(String(20))  # transition = previous line -> this line; original = start -> this line
    claim: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    reason_code: Mapped[str] = mapped_column(String(60))
    detail: Mapped[str] = mapped_column(Text)
    counterexample: Mapped[str | None] = mapped_column(String(60), nullable=True)  # internal, never sent to students
    verifier: Mapped[str] = mapped_column(String(40))
    verifier_version: Mapped[str] = mapped_column(String(20))
    kernel_checked: Mapped[bool] = mapped_column(Boolean, default=False)
    contract_version: Mapped[int] = mapped_column(Integer)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    state_hash: Mapped[str] = mapped_column(String(64))  # sha256 of canonical before|after|claim
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class WorkingsMarkRun(Base):
    """One marking of an attempt. Append-only: a rubric fix adds a NEW run and never edits an old one,
    so every mark a student ever saw stays reproducible from its rubric version + evidence hash."""

    __tablename__ = "workings_mark_runs"
    __table_args__ = (
        UniqueConstraint("attempt_id", "rubric_id", "rubric_version", "evidence_hash", name="uq_workings_mark_runs_evidence"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("workings_attempts.id", ondelete="CASCADE"), index=True)
    rubric_id: Mapped[str] = mapped_column(String(60))
    rubric_version: Mapped[int] = mapped_column(Integer)
    marks_awarded: Mapped[int] = mapped_column(Integer)
    marks_available: Mapped[int] = mapped_column(Integer)
    result_json: Mapped[str] = mapped_column(Text)
    evidence_hash: Mapped[str] = mapped_column(String(64))  # sha256 of the evidence marking looked at
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
