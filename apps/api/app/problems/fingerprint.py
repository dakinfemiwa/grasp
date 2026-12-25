"""How alike two problems are, judged on structure and never on wording.

The fingerprint covers the reasoning steps and how they connect, the shape of the given relationships, the direction,
the representation and what is asked. Numbers, signs and context are left out.

What it cannot do: it knows nothing about how hard or how familiar a problem feels. Two problems can share a
fingerprint and still differ for a student (negative numbers, awkward fractions), and two different fingerprints may
call on the same idea. It depends on authors naming operations consistently. Use it to compare, not as proof of
educational value.
"""

import hashlib
import json
from enum import StrEnum
from typing import Any

from app.mathematics.syntax import Add, Div, Equation, Expr, Mul, Neg, Num, Pow, Var, to_text
from app.problems.spec import Problem

METADATA_VERSION = 1


class Similarity(StrEnum):
    EXACT = "exact"  # the same question
    NUMERICAL = "numerical"  # the same question with other numbers
    CONTEXT = "context"  # the same structure in another setting
    REPRESENTATION = "representation"  # the same reasoning, presented another way
    DIFFERENT = "different"  # different reasoning


def _flat(e: Expr, kind: type) -> list[Expr]:
    return [*_flat(e.left, kind), *_flat(e.right, kind)] if isinstance(e, kind) else [e]  # type: ignore[attr-defined]


def shape(e: Expr | Equation) -> str:
    """The expression with numbers and signs removed and the order of terms and factors ignored."""
    if isinstance(e, Equation):
        return f"{shape(e.lhs)}={shape(e.rhs)}"
    if isinstance(e, Num):
        return "#"
    if isinstance(e, Var):
        return e.name
    if isinstance(e, Neg):
        return shape(e.arg)
    if isinstance(e, Add):
        return "+".join(sorted(shape(t) for t in _flat(e, Add)))
    if isinstance(e, Mul):  # a numerical multiplier is only a number: 3x and x have the same shape
        factors = sorted(s for s in (shape(f) for f in _flat(e, Mul)) if s != "#")
        if len(factors) < 2:
            return factors[0] if factors else "#"
        return "*".join(f"({s})" if "+" in s else s for s in factors)
    if isinstance(e, Div):
        top, bottom = shape(e.left), shape(e.right)
        return top if bottom == "#" else f"({top})/({bottom})"
    if isinstance(e, Pow):
        base = shape(e.base)
        return "#" if base == "#" else f"({base})^{e.exp}"
    raise TypeError(f"unsupported node {type(e).__name__}")


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:16]


def describe(p: Problem) -> dict[str, Any]:
    """The metadata stored with a question. Nothing here is about a student."""
    reasoning = [[op.name, list(op.uses)] for op in p.reasoning]
    reasoning_key = _hash([reasoning, p.direction, p.reasoning_type, sorted(p.unknowns)])
    return {
        "metadata_version": METADATA_VERSION,
        "family": p.family,
        "task": p.task,
        "form": p.form,
        "built_from": p.built_from,
        "constraints": list(p.constraints),
        "operations": reasoning,
        "alternatives": [list(a) for a in p.alternatives],
        "direction": p.direction,
        "reasoning_type": p.reasoning_type,
        "representation": p.representation,
        "context": p.context,
        "scaffolding": p.scaffolding,
        "reasoning_key": reasoning_key,
        "fingerprint": _hash([reasoning_key, p.representation, [shape(g) for g in p.given]]),
        "exact_key": _hash([p.task, p.context, [to_text(g) for g in p.given]]),
    }


def similarity(a: dict[str, Any], b: dict[str, Any]) -> Similarity:
    """Compare two metadata records."""
    if a["reasoning_key"] != b["reasoning_key"]:
        return Similarity.DIFFERENT
    if a["fingerprint"] != b["fingerprint"]:
        return Similarity.REPRESENTATION
    if a["exact_key"] == b["exact_key"]:
        return Similarity.EXACT
    return Similarity.NUMERICAL if a["context"] == b["context"] else Similarity.CONTEXT
