"""Problems as structure, separate from their wording. See docs/M6_GENERATION_ARCHITECTURE.md."""

from app.problems.spec import Operation, Problem
from app.problems.fingerprint import Similarity, describe, similarity

__all__ = ["Operation", "Problem", "Similarity", "describe", "similarity"]
