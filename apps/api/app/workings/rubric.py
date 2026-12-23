"""Deterministic marking for workings, against a versioned rubric.

This is original Grasp practice marking. It makes NO claim of examiner equivalence.

Principles (brief section 8):
- Marks are awarded for *demonstrated* criteria, taken from verified evidence, never for a guessed path.
- Any valid route earns the same marks; the rubric does not prefer a method.
- Correctness, completeness and ambiguity are separate states.
- A technical failure (checker unavailable, unsupported maths) is "pending", never a lost mark.
- Marking is a pure function of stored evidence + rubric version, so it can be re-run after a rubric fix.
- Follow-through is NOT awarded in this rubric: locally valid lines after an earlier error are reported, not marked.
"""

import hashlib
import json
from dataclasses import asdict, dataclass, field

from app.mathematics.rules import DIVIDE_BOTH, EXPAND
from app.verification import Status

RUBRIC_ID = "LIN-BRACKET-SOLVE-MARKS"
RUBRIC_VERSION = 1
EXPAND_RUBRIC_ID = "ALG-EXPAND-MARKS"
EXPAND_RUBRIC_VERSION = 1

_PENDING_STATUSES = {Status.UNVERIFIED.value, Status.EXECUTION_ERROR.value, Status.TIMEOUT.value}


@dataclass(frozen=True)
class StepEvidence:
    """Everything marking may look at for one line. Built from stored rows only."""

    sequence: int
    goal_reached: bool
    transition_status: str
    original_status: str
    rule_ids: frozenset[str]
    interpretation_status: str
    claim_status: str


@dataclass(frozen=True)
class CriterionResult:
    id: str
    description: str
    marks: int
    state: str  # awarded | not_awarded | pending
    evidence_steps: tuple[int, ...] = ()
    basis: str = ""


@dataclass(frozen=True)
class MarkResult:
    rubric_id: str
    rubric_version: int
    marks_awarded: int
    marks_available: int
    criteria: tuple[CriterionResult, ...]
    correctness: str  # correct | not_solved | unresolved
    completeness: str  # working_shown | answer_only | none
    unresolved_steps: tuple[int, ...]
    ambiguous_steps: tuple[int, ...]
    locally_valid_after_error: tuple[int, ...]
    claimed_method_mismatches: tuple[int, ...]
    strategy_notes: tuple[str, ...] = field(default=())

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)

    @classmethod
    def from_json(cls, text: str) -> "MarkResult":
        d = json.loads(text)
        d["criteria"] = tuple(CriterionResult(**{**c, "evidence_steps": tuple(c["evidence_steps"])}) for c in d["criteria"])
        for k in ("unresolved_steps", "ambiguous_steps", "locally_valid_after_error", "claimed_method_mismatches", "strategy_notes"):
            d[k] = tuple(d[k])
        return cls(**d)


def _verified_from_original(s: StepEvidence) -> bool:
    return s.original_status == Status.VERIFIED.value and s.transition_status == Status.VERIFIED.value


def mark(steps: list[StepEvidence]) -> MarkResult:
    steps = sorted(steps, key=lambda s: s.sequence)
    pending = tuple(
        s.sequence for s in steps if s.transition_status in _PENDING_STATUSES or s.original_status in _PENDING_STATUSES
    )

    method = [s for s in steps if _verified_from_original(s) and s.rule_ids & {EXPAND, DIVIDE_BOTH}]
    working = [s for s in steps if _verified_from_original(s) and not s.goal_reached]
    solved = [s for s in steps if s.goal_reached and _verified_from_original(s)]

    def criterion(cid: str, text: str, hits: list[StepEvidence], basis: str) -> CriterionResult:
        if hits:
            return CriterionResult(cid, text, 1, "awarded", tuple(s.sequence for s in hits[:1]), basis)
        return CriterionResult(cid, text, 1, "pending" if pending else "not_awarded")

    criteria = (
        criterion(
            "valid_method",
            "Makes a correct first move on the equation (expands the bracket or divides both sides).",
            method,
            "Shown by the change between consecutive lines, and verified against the original equation.",
        ),
        criterion(
            "working_shown",
            "Shows a correct line between the question and the answer.",
            working,
            "A line with the same solutions as the original equation that is not yet the answer.",
        ),
        criterion(
            "solved",
            "Reaches the solution, with every step of the way keeping the original equation's solutions.",
            solved,
            "A final line of the form x = number that is equivalent to the original equation.",
        ),
    )

    if solved:
        correctness = "correct"
    elif pending:
        correctness = "unresolved"
    else:
        correctness = "not_solved"

    if working:
        completeness = "working_shown"
    elif solved:
        completeness = "answer_only"  # only the answer was shown: no intermediate reasoning is invented
    else:
        completeness = "none"

    # Lines that follow correctly from the student's previous line but have drifted from the original.
    after_error = tuple(
        s.sequence
        for s in steps
        if s.transition_status == Status.VERIFIED.value and s.original_status == Status.DISPROVED.value
    )
    mismatches = tuple(s.sequence for s in steps if s.claim_status == "inconsistent")

    notes: list[str] = []
    if method:
        first = method[0]
        notes.append(
            "Your first correct move was to "
            + ("expand the bracket." if EXPAND in first.rule_ids else "divide both sides first.")
        )
    if solved and len(steps) > 3:
        notes.append("Your solution is correct. Look for a route that needs fewer lines next time.")
    if solved and completeness == "answer_only":
        notes.append("Only the answer was shown, so no method is credited. Show your lines to earn those marks.")

    return MarkResult(
        rubric_id=RUBRIC_ID,
        rubric_version=RUBRIC_VERSION,
        marks_awarded=sum(c.marks for c in criteria if c.state == "awarded"),
        marks_available=sum(c.marks for c in criteria),
        criteria=criteria,
        correctness=correctness,
        completeness=completeness,
        unresolved_steps=pending,
        ambiguous_steps=tuple(s.sequence for s in steps if s.interpretation_status == "ambiguous"),
        locally_valid_after_error=after_error,
        claimed_method_mismatches=mismatches,
        strategy_notes=tuple(notes),
    )


def evidence_hash(steps: list[StepEvidence]) -> str:
    """Stable fingerprint of exactly what marking looked at (order-independent)."""
    rows = sorted(
        (
            [s.sequence, s.goal_reached, s.transition_status, s.original_status, sorted(s.rule_ids),
             s.interpretation_status, s.claim_status]
            for s in steps
        ),
        key=lambda r: r[0],
    )
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def rubric_identity(family_id: str) -> tuple[str, int]:
    """(rubric id, version) that marks this family. Versions are bumped per rubric, never edited in place."""
    if family_id.startswith("ALG-EXPAND"):
        return EXPAND_RUBRIC_ID, EXPAND_RUBRIC_VERSION
    return RUBRIC_ID, RUBRIC_VERSION


def mark_family(family_id: str, steps: list[StepEvidence]) -> MarkResult:
    if not family_id.startswith("ALG-EXPAND"):
        return mark(steps)
    steps = sorted(steps, key=lambda s: s.sequence)
    pending = tuple(
        s.sequence for s in steps if s.transition_status in _PENDING_STATUSES or s.original_status in _PENDING_STATUSES
    )
    done = [s for s in steps if s.goal_reached and _verified_from_original(s)]
    if done:
        c = CriterionResult(
            "expanded", "Gives a fully expanded line that equals the original expression.", 1, "awarded",
            (done[0].sequence,), "A bracket-free line that is identical to the original as a polynomial.",
        )
    else:
        c = CriterionResult(
            "expanded", "Gives a fully expanded line that equals the original expression.", 1,
            "pending" if pending else "not_awarded",
        )
    return MarkResult(
        rubric_id=EXPAND_RUBRIC_ID,
        rubric_version=EXPAND_RUBRIC_VERSION,
        marks_awarded=1 if done else 0,
        marks_available=1,
        criteria=(c,),
        correctness="correct" if done else ("unresolved" if pending else "not_solved"),
        completeness="working_shown" if len(steps) > 1 and done else ("answer_only" if done else "none"),
        unresolved_steps=pending,
        ambiguous_steps=tuple(s.sequence for s in steps if s.interpretation_status == "ambiguous"),
        locally_valid_after_error=tuple(
            s.sequence for s in steps if s.transition_status == Status.VERIFIED.value and s.original_status == Status.DISPROVED.value
        ),
        claimed_method_mismatches=tuple(s.sequence for s in steps if s.claim_status == "inconsistent"),
    )
