"""`python -m app.problems.report [--count 2000]`: how varied the generated questions really are.

Counts come from questions that were generated and passed every check, never from multiplying possibilities.
Structures are fingerprints: see app/problems/fingerprint.py for what those cannot tell you. Templates that do not
describe their structure ask one kind of question each and are shown as "not described".
"""

import argparse
import time
from collections import Counter
from collections.abc import Iterable
from typing import Any

from app.engine import generate
from app.engine.base import AnyTemplate, EngineError
from app.engine.registry import latest_templates


def measure(template: AnyTemplate, count: int) -> dict[str, Any]:
    questions, failed, times = [], 0, []
    for seed in range(count):
        start = time.perf_counter()
        try:
            questions.append(generate(template, seed))
        except EngineError:
            failed += 1
        times.append((time.perf_counter() - start) * 1000)
    described = [q.metadata for q in questions if q.metadata]
    times.sort()
    return {
        "id": template.id,
        "failed": failed,
        "distinct": len({(q.prompt, q.figures) for q in questions}),
        "exact_duplicates": 1 - len({(q.prompt, q.figures) for q in questions}) / max(1, len(questions)),
        "structures": Counter(m["fingerprint"] for m in described),
        "forms": Counter(f"{m['task']}/{m['form']}" for m in described),
        "reasoning": {m["reasoning_key"] for m in described},
        "reasoning_types": Counter(m["reasoning_type"] for m in described),
        "representations": Counter(m["representation"] for m in described),
        "directions": Counter(m["direction"] for m in described),
        "difficulty": Counter(q.difficulty for q in questions),
        "objectives": {o for q in questions for o in (q.primary_objective, *q.secondary_objectives)},
        "median_ms": times[len(times) // 2],
        "p95_ms": times[int(len(times) * 0.95)],
    }


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.problems.report")
    parser.add_argument("--count", type=int, default=2000)
    count = parser.parse_args(list(argv) if argv is not None else None).count
    rows = [measure(t, count) for t in latest_templates()]
    print(f"{count} seeds each\n{'template':24}{'failed':>7}{'distinct':>9}{'repeats':>9}{'structures':>15}{'median ms':>11}{'p95 ms':>8}")
    for r in rows:
        structures = str(len(r["structures"])) if r["structures"] else "not described"
        print(f"{r['id']:24}{r['failed']:7}{r['distinct']:9}{r['exact_duplicates']:9.0%}{structures:>15}{r['median_ms']:11.2f}{r['p95_ms']:8.2f}")
    described = [r for r in rows if r["structures"]]
    if described:
        def total(key: str) -> dict:
            return dict(sum((r[key] for r in described), Counter()).most_common())

        print("\nDescribed templates together")
        print(f"  structures {len({s for r in described for s in r['structures']})}, "
              f"kinds of reasoning {len({k for r in described for k in r['reasoning']})}")
        for key in ("reasoning_types", "directions", "representations", "difficulty", "forms"):
            print(f"  {key}: {total(key)}")
        print(f"  objectives: {sorted({o for r in described for o in r['objectives']})}")


if __name__ == "__main__":
    main()
