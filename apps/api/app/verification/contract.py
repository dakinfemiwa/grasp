"""Versioned verification contract shared by every verifier implementation.

Statuses are deliberately asymmetric:
- VERIFIED: the stated claim was established by this verifier (see `verifier` for how).
- DISPROVED: an exact counterexample was found. A failed search is never DISPROVED.
- UNVERIFIED: unsupported fragment, unknown side condition, or no proof. Says nothing about truth.
- EXECUTION_ERROR / TIMEOUT: infrastructure problems, never a student error and never a penalty.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from app.mathematics.syntax import MathState

CONTRACT_VERSION = 1


class Status(StrEnum):
    VERIFIED = "VERIFIED"
    DISPROVED = "DISPROVED"
    UNVERIFIED = "UNVERIFIED"
    EXECUTION_ERROR = "EXECUTION_ERROR"
    TIMEOUT = "TIMEOUT"


class Claim(StrEnum):
    EQUIVALENT = "equivalent"  # same solution set over the stated domain
    IMPLIES = "implies"  # every solution of `before` is a solution of `after`


@dataclass(frozen=True)
class VerificationRequest:
    before: MathState
    after: MathState
    claim: Claim = Claim.EQUIVALENT


@dataclass(frozen=True)
class VerificationResult:
    status: Status
    claim: Claim
    reason_code: str
    detail: str
    verifier: str  # e.g. "python-exact": NOT kernel-checked
    verifier_version: str
    kernel_checked: bool = False
    counterexample: str | None = None  # exact value of the variable, e.g. "-3"
    latency_ms: float = 0.0
    contract_version: int = CONTRACT_VERSION


class Verifier(Protocol):
    def verify(self, request: VerificationRequest) -> VerificationResult: ...
