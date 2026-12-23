"""ORM models. Importing this package registers every table on Base.metadata."""

from app.models.content import LearningObjective, objective_prerequisites
from app.models.practice import Evidence, EvidenceObjective, InstanceObjective, QuestionInstance
from app.models.progress import StudentProgress
from app.models.user import User
from app.models.workings import (
    WorkingsAttempt,
    WorkingsInterpretation,
    WorkingsMarkRun,
    WorkingsStep,
    WorkingsVerification,
)

__all__ = [
    "Evidence",
    "EvidenceObjective",
    "InstanceObjective",
    "LearningObjective",
    "QuestionInstance",
    "StudentProgress",
    "User",
    "WorkingsAttempt",
    "WorkingsInterpretation",
    "WorkingsMarkRun",
    "WorkingsStep",
    "WorkingsVerification",
    "objective_prerequisites",
]
