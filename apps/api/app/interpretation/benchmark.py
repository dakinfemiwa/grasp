"""`python -m app.interpretation.benchmark [--held-out FILE.csv]`

Compares interpreters on coverage, accuracy of what they accept, false acceptance, paraphrase
consistency, repeatability and latency. Synthetic results are labelled as such. The held-out file is
for reporting only: nothing may be tuned on it.
"""

import argparse
import hashlib
import statistics
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from app.interpretation.dataset import EVAL_DIR, Example, held_out, synthetic
from app.interpretation.grammar import interpret as grammar
from app.mathematics.parse import ParseError, parse_equation
from app.mathematics.rules import Candidate, parse_claimed_reason, propose

TARGET_ACCURACY = 0.99
Interpreter = Callable[[str, list[Candidate]], Candidate | None]


def _context(e: Example) -> list[Candidate]:
    try:
        return propose(parse_equation(e.before), parse_equation(e.after)) if e.before and e.after else []
    except ParseError:
        return []


def _key(c: Candidate | None) -> tuple[str, str | None] | None:
    return None if c is None else (c.rule_id, c.argument)


def measure(interpreter: Interpreter, examples: list[Example]) -> dict:
    results, latencies, repeatable = [], [], True
    for e in examples:
        context = _context(e)
        started = time.perf_counter()
        out = _key(interpreter(e.text, context))
        latencies.append((time.perf_counter() - started) * 1000)
        repeatable &= out == _key(interpreter(e.text, context))
        results.append((e, out))
    positives = [(e, o) for e, o in results if e.rule_id]
    negatives = [(e, o) for e, o in results if not e.rule_id]
    accepted = [(e, o) for e, o in results if o is not None]
    groups: dict[str, set] = {}
    for e, o in positives:
        groups.setdefault(e.group, set()).add(o)
    confusion = Counter((e.rule_id or "none", o[0]) for e, o in accepted if not e.rule_id or o[0] != e.rule_id)
    ordered = sorted(latencies)
    return {
        "n": len(examples),
        "coverage": _share(sum(o is not None for _, o in positives), len(positives)),
        "accepted_accuracy": _share(sum(o == (e.rule_id, e.argument) for e, o in accepted), len(accepted)),
        "false_acceptance": _share(sum(o is not None for _, o in negatives), len(negatives)),
        "consistency": _share(sum(len(v) == 1 for v in groups.values()), len(groups)),
        "repeatable": repeatable,
        "p50_ms": statistics.median(ordered),
        "p95_ms": ordered[int(0.95 * (len(ordered) - 1))],
        "confusion": dict(confusion),
        "errors": [(e.text, e.rule_id, e.argument, o) for e, o in results if o is not None and o != (e.rule_id, e.argument)],
    }


def _share(a: int, b: int) -> float:
    return a / b if b else float("nan")


def interpreters() -> dict[str, Interpreter]:
    out: dict[str, Interpreter] = {
        "B0 patterns": lambda text, candidates: parse_claimed_reason(text),
        "B1 grammar": grammar,
    }
    try:
        from app.interpretation.classifier import Classifier

        out["B2 tfidf-lr"] = Classifier().interpret
    except ImportError:
        print("B2 skipped: install requirements-ml.txt to evaluate it.")
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--held-out", type=Path, help="CSV with human-written phrasings (see held_out_template.csv)")
    parser.add_argument("--errors", action="store_true", help="list wrong acceptances (synthetic splits only)")
    args = parser.parse_args()
    digest = hashlib.sha256((EVAL_DIR / "synthetic.yaml").read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]
    splits = {"synthetic dev": synthetic("dev")}
    if args.held_out:
        splits["held-out (human)"] = held_out(args.held_out)
        digest += " + held-out " + hashlib.sha256(args.held_out.read_bytes()).hexdigest()[:16]
    else:
        print("No held-out file: every number below is SYNTHETIC ONLY.")
    print(f"dataset {digest}")
    available = interpreters()
    for split, examples in splits.items():
        print(f"\n## {split} (n={len(examples)})")
        print("interpreter    coverage  acc.accepted  false.accept  consistency  repeatable  p50ms  p95ms  meets>=99%")
        for name, fn in available.items():
            m = measure(fn, examples)
            print(
                f"{name:<14} {m['coverage']:>8.1%} {m['accepted_accuracy']:>13.1%} {m['false_acceptance']:>13.1%}"
                f" {m['consistency']:>12.1%} {str(m['repeatable']):>11} {m['p50_ms']:>6.2f} {m['p95_ms']:>6.2f}"
                f"  {'yes' if m['accepted_accuracy'] >= TARGET_ACCURACY else 'no'}"
            )
            if m["confusion"]:
                print("    confusions (gold -> said):", ", ".join(f"{g}->{s} x{n}" for (g, s), n in m["confusion"].items()))
            if args.errors and split.startswith("synthetic"):
                for text, rule, argument, got in m["errors"]:
                    print(f"    wrong: {text!r} wanted {rule} {argument}, got {got}")


if __name__ == "__main__":
    main()
