"""Exact-rational verifier for univariate equations of degree <= 2 over the reals.

This is NOT a Lean/kernel check and says so in every result (`kernel_checked=False`). It decides
solution-set relations by exact arithmetic: it computes each equation's real solution set (when
the roots are rational) and compares them, producing an exact counterexample whenever the sets
differ. Anything outside that fragment returns UNVERIFIED with a reason code.
"""

import time
from dataclasses import replace
from fractions import Fraction
from math import isqrt

from app.mathematics.poly import (
    Poly,
    Unsupported,
    degree,
    equation_poly,
    equation_variable,
)
from app.verification.contract import Claim, Status, VerificationRequest, VerificationResult

VERIFIER_ID = "python-exact"
VERIFIER_VERSION = "1"

ALL = "all"
NONE = "none"
SolSet = str | frozenset[Fraction]


def _rational_sqrt(q: Fraction) -> Fraction | None:
    if q < 0:
        return None
    n, d = isqrt(q.numerator), isqrt(q.denominator)
    return Fraction(n, d) if n * n == q.numerator and d * d == q.denominator else None


def solution_set(p: Poly) -> SolSet:
    """Real solutions of p(x) = 0. Raises Unsupported for irrational roots or degree > 2."""
    deg = degree(p)
    if deg < 0:
        return ALL
    if deg == 0:
        return NONE
    if deg == 1:
        return frozenset({-p.get(0, Fraction(0)) / p[1]})
    if deg == 2:
        a, b, c = p[2], p.get(1, Fraction(0)), p.get(0, Fraction(0))
        disc = b * b - 4 * a * c
        if disc < 0:
            return NONE
        root = _rational_sqrt(disc)
        if root is None:
            raise Unsupported("irrational_roots", "Solutions are irrational; exact comparison is not supported.")
        return frozenset({(-b + root) / (2 * a), (-b - root) / (2 * a)})
    raise Unsupported("degree_unsupported", "Only equations up to degree 2 are supported.")


def _contains(s: SolSet, x: Fraction) -> bool:
    return s == ALL or (isinstance(s, frozenset) and x in s)


def _witnesses(a: SolSet, b: SolSet) -> list[Fraction]:
    pts: list[Fraction] = []
    for s in (a, b):
        if isinstance(s, frozenset):
            pts.extend(sorted(s))
    pts.extend(Fraction(n) for n in range(0, 6))
    pts.extend(Fraction(-n) for n in range(1, 6))
    return pts


def _proportional(p: Poly, q: Poly) -> bool:
    if not p or not q or set(p) != set(q):
        return False
    d = max(p)
    k = q[d] / p[d]
    return all(q[i] == k * p[i] for i in p)


def _describe(x: Fraction) -> str:
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


class ExactVerifier:
    def verify(self, request: VerificationRequest) -> VerificationResult:
        start = time.perf_counter()
        result = self._verify(request)
        return replace(result, latency_ms=round((time.perf_counter() - start) * 1000, 3))

    def _result(self, status: Status, claim: Claim, code: str, detail: str, cx: Fraction | None = None) -> VerificationResult:
        return VerificationResult(
            status=status,
            claim=claim,
            reason_code=code,
            detail=detail,
            verifier=VERIFIER_ID,
            verifier_version=VERIFIER_VERSION,
            counterexample=None if cx is None else _describe(cx),
        )

    def _verify(self, request: VerificationRequest) -> VerificationResult:
        claim = request.claim
        if request.before.domain != "real" or request.after.domain != "real":
            return self._result(Status.UNVERIFIED, claim, "unsupported_domain", "Only the real numbers are supported.")
        if request.before.assumptions or request.after.assumptions:
            return self._result(Status.UNVERIFIED, claim, "assumptions_unsupported", "Side assumptions are not supported yet.")
        try:
            var = equation_variable(request.before.statement, request.after.statement)
            pb = equation_poly(request.before.statement, var)
            pa = equation_poly(request.after.statement, var)
        except Unsupported as exc:
            return self._result(Status.UNVERIFIED, claim, exc.code, exc.message)

        if claim is Claim.EQUIVALENT and _proportional(pb, pa):
            return self._result(Status.VERIFIED, claim, "same_equation_up_to_scaling", "The equations are equal up to a non-zero factor.")
        try:
            sb, sa = solution_set(pb), solution_set(pa)
        except Unsupported as exc:
            return self._result(Status.UNVERIFIED, claim, exc.code, exc.message)

        forward = self._counter(sb, sa)  # satisfies before but not after
        if claim is Claim.IMPLIES:
            if forward is None:
                return self._result(Status.VERIFIED, claim, "solution_set_contained", "Every solution of the first equation solves the second.")
            return self._result(
                Status.DISPROVED, claim, "counterexample",
                f"{var} = {_describe(forward)} solves the first equation but not the second.", forward,
            )
        backward = self._counter(sa, sb)  # satisfies after but not before
        if forward is None and backward is None:
            return self._result(Status.VERIFIED, claim, "same_solution_set", "Both equations have exactly the same solutions.")
        if forward is not None:
            return self._result(
                Status.DISPROVED, claim, "solution_lost",
                f"{var} = {_describe(forward)} solves the first equation but not the second.", forward,
            )
        assert backward is not None
        return self._result(
            Status.DISPROVED, claim, "solution_added",
            f"{var} = {_describe(backward)} solves the second equation but not the first.", backward,
        )

    @staticmethod
    def _counter(a: SolSet, b: SolSet) -> Fraction | None:
        """An exact x in a but not in b, or None if a is contained in b."""
        for x in _witnesses(a, b):
            if _contains(a, x) and not _contains(b, x):
                return x
        return None

