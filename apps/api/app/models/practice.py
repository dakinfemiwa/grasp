"""Generated question instances and the student evidence recorded against them.

Templates (application code) and scenarios (versioned YAML) have no tables: an instance records
the template and scenario ids + versions it came from plus its seed and parameters, which is
enough to regenerate it exactly.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, JSONType, TZDateTime, str_enum, utcnow
from app.models.content import LearningObjective
from app.models.enums import EvidenceOutcome, PracticeMode, StepOutcome


class QuestionInstance(Base):
    __tablename__ = "question_instances"
    __table_args__ = (
        # Generation is deterministic, so one row per (template, version, scenario, version, seed).
        UniqueConstraint(
            "template_id",
            "template_version",
            "scenario_id",
            "scenario_version",
            "seed",
            name="uq_question_instances_generation",
        ),
        CheckConstraint("difficulty BETWEEN 1 AND 5", name="difficulty_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    template_id: Mapped[str] = mapped_column(String(60))
    template_version: Mapped[int] = mapped_column(Integer)
    seed: Mapped[int] = mapped_column(Integer)
    scenario_id: Mapped[str] = mapped_column(String(60))  # content/scenarios/*.yaml
    scenario_version: Mapped[int] = mapped_column(Integer)
    parameters: Mapped[dict[str, Any]] = mapped_column(JSONType)
    prompt: Mapped[str] = mapped_column(Text)
    expected_answer: Mapped[dict[str, Any]] = mapped_column(JSONType)
    worked_solution: Mapped[list[dict[str, Any]]] = mapped_column(JSONType)
    validation: Mapped[list[dict[str, Any]]] = mapped_column(JSONType)  # every check run, all passed
    difficulty: Mapped[int] = mapped_column(Integer)
    # Structure of the question (app.problems.describe); null for templates that do not describe it.
    problem_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)

    objectives: Mapped[list["InstanceObjective"]] = relationship(
        back_populates="instance", cascade="all, delete-orphan", order_by="InstanceObjective.objective_id"
    )


class InstanceObjective(Base):
    """Which objectives an instance assesses (objective tags)."""

    __tablename__ = "question_instance_objectives"

    instance_id: Mapped[int] = mapped_column(
        ForeignKey("question_instances.id", ondelete="CASCADE"), primary_key=True
    )
    objective_id: Mapped[int] = mapped_column(
        ForeignKey("learning_objectives.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
    is_primary: Mapped[bool] = mapped_column(default=False)

    instance: Mapped[QuestionInstance] = relationship(back_populates="objectives")
    objective: Mapped[LearningObjective] = relationship()


class Evidence(Base):
    """One student attempt at one instance. Distinct from mastery (student_progress)."""

    __tablename__ = "student_evidence"
    __table_args__ = (
        UniqueConstraint("user_id", "instance_id", "attempt_number", name="uq_student_evidence_attempt"),
        CheckConstraint("attempt_number >= 1", name="attempt_number_positive"),
        Index("ix_student_evidence_user_id_created_at", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    instance_id: Mapped[int] = mapped_column(ForeignKey("question_instances.id", ondelete="RESTRICT"), index=True)
    attempt_number: Mapped[int] = mapped_column(Integer)  # 1-based, per (user, instance)
    response: Mapped[dict[str, Any]] = mapped_column(JSONType)  # validated structured response
    outcome: Mapped[EvidenceOutcome] = mapped_column(str_enum(EvidenceOutcome, "evidence_outcome"))
    marking: Mapped[list[dict[str, Any]]] = mapped_column(JSONType)  # per-step outcome + feedback
    hints_used: Mapped[list[str]] = mapped_column(JSONType, default=list)
    time_taken_ms: Mapped[int | None] = mapped_column(Integer)
    # "mixed" when the topic was hidden, so the student also had to choose the method.
    practice_mode: Mapped[PracticeMode] = mapped_column(
        str_enum(PracticeMode, "practice_mode"), default=PracticeMode.TOPIC, server_default=PracticeMode.TOPIC.value
    )
    # True only if adaptive tracking was on when the answer was given (app.services.overview).
    profiling_eligible: Mapped[bool] = mapped_column(default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)

    instance: Mapped[QuestionInstance] = relationship()
    objectives: Mapped[list["EvidenceObjective"]] = relationship(
        back_populates="evidence", cascade="all, delete-orphan", order_by="EvidenceObjective.objective_id"
    )


class EvidenceObjective(Base):
    """Objective-level evidence from one attempt, e.g. MOD-05 correct but MOD-07 incorrect."""

    __tablename__ = "evidence_objectives"

    evidence_id: Mapped[int] = mapped_column(ForeignKey("student_evidence.id", ondelete="CASCADE"), primary_key=True)
    objective_id: Mapped[int] = mapped_column(
        ForeignKey("learning_objectives.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
    outcome: Mapped[StepOutcome] = mapped_column(str_enum(StepOutcome, "step_outcome"))

    evidence: Mapped[Evidence] = relationship(back_populates="objectives")
    objective: Mapped[LearningObjective] = relationship()
