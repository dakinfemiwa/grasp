"""Placeholder for the isolated Lean 4 + Mathlib verification service.

It implements the same `Verifier` contract so it can replace the exact verifier later. Until the
service exists it reports EXECUTION_ERROR (infrastructure), never VERIFIED or DISPROVED, and so
can never cause a mark or mastery change.
"""

from app.verification.contract import Status, VerificationRequest, VerificationResult


class LeanVerifier:
    def verify(self, request: VerificationRequest) -> VerificationResult:
        return VerificationResult(
            status=Status.EXECUTION_ERROR,
            claim=request.claim,
            reason_code="lean_service_not_configured",
            detail="The Lean verification service is not available.",
            verifier="lean",
            verifier_version="unconfigured",
            kernel_checked=False,
        )
