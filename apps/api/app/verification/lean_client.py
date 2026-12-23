"""Client for the isolated Lean 4 + Mathlib verification service (services/lean).

Wire contract (version 1): POST {url}/verify with the structured AST, never Lean source.
Policy enforced HERE as well as in the service, so a misbehaving service cannot change a student's outcome:
- Lean can only ever establish VERIFIED (kernel-checked) or fail to; a failed proof is UNVERIFIED.
- A reply claiming DISPROVED, or VERIFIED without kernel_checked, is treated as malformed.
- Network errors, bad statuses and unparsable replies are EXECUTION_ERROR; timeouts are TIMEOUT.
"""

import httpx

from app.mathematics.wire import equation_to_wire
from app.verification.contract import CONTRACT_VERSION, Status, VerificationRequest, VerificationResult

VERIFIER_ID = "lean"
_ALLOWED = {Status.VERIFIED, Status.UNVERIFIED, Status.EXECUTION_ERROR, Status.TIMEOUT}


class LeanVerifier:
    def __init__(self, base_url: str, timeout_s: float = 60.0, client: httpx.Client | None = None) -> None:
        self._url = base_url.rstrip("/") + "/verify"
        self._timeout = timeout_s
        self._client = client or httpx.Client(timeout=timeout_s)

    def _fail(self, request: VerificationRequest, status: Status, code: str, detail: str) -> VerificationResult:
        return VerificationResult(
            status=status, claim=request.claim, reason_code=code, detail=detail,
            verifier=VERIFIER_ID, verifier_version="unavailable", kernel_checked=False,
        )

    def verify(self, request: VerificationRequest) -> VerificationResult:
        payload = {
            "contract_version": CONTRACT_VERSION,
            "claim": request.claim.value,
            "domain": request.before.domain,
            "before": equation_to_wire(request.before.statement),
            "after": equation_to_wire(request.after.statement),
        }
        try:
            response = self._client.post(self._url, json=payload, timeout=self._timeout)
        except httpx.TimeoutException:
            return self._fail(request, Status.TIMEOUT, "lean_timeout", "The Lean service took too long.")
        except httpx.HTTPError:
            return self._fail(request, Status.EXECUTION_ERROR, "lean_unreachable", "The Lean service is unreachable.")
        if response.status_code != 200:
            return self._fail(request, Status.EXECUTION_ERROR, "lean_bad_status", f"Lean service returned HTTP {response.status_code}.")
        try:
            body = response.json()
            status = Status(body["status"])
            reason = str(body["reason_code"])[:60]
            detail = str(body.get("detail", ""))[:500]
            version = str(body["verifier_version"])[:40]
            kernel = body["kernel_checked"] is True
            latency = float(body.get("latency_ms", 0.0))
        except (ValueError, KeyError, TypeError):
            return self._fail(request, Status.EXECUTION_ERROR, "lean_malformed_response", "The Lean service sent an unusable reply.")
        if status not in _ALLOWED or (status is Status.VERIFIED) != kernel:
            return self._fail(request, Status.EXECUTION_ERROR, "lean_policy_violation", "The Lean service reply broke the contract.")
        return VerificationResult(
            status=status, claim=request.claim, reason_code=reason, detail=detail,
            verifier=VERIFIER_ID, verifier_version=version, kernel_checked=kernel, latency_ms=latency,
        )
