"""Benchmark examples: synthetic (from YAML) and human-written held-out (from CSV)."""

import csv
from dataclasses import dataclass
from pathlib import Path

import yaml

from app.core.config import BACKEND_DIR

EVAL_DIR = BACKEND_DIR / "eval" / "interpretation"


@dataclass(frozen=True)
class Example:
    text: str
    rule_id: str | None  # None: the interpreter should abstain
    argument: str | None
    group: str  # examples that mean the same thing
    before: str = ""
    after: str = ""


def synthetic(split: str, directory: Path = EVAL_DIR) -> list[Example]:
    data = yaml.safe_load((directory / "synthetic.yaml").read_text(encoding="utf-8"))
    out = []
    for rule, splits in data["phrasings"].items():
        takes_number = "{n}" in splits["train"][0]
        for n in data["numbers"][split] if takes_number else [None]:
            out += [Example(p.replace("{n}", n or ""), rule, n, f"{rule}:{n}") for p in splits[split]]
    out += [Example(t, None, None, f"none:{i}") for i, t in enumerate(data["none"][split])]
    return out


def held_out(path: Path) -> list[Example]:
    """Rows whose `text` column a person has filled in. Intended rule "none" means: should abstain."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [
            Example(
                text=row["text"].strip(),
                rule_id=None if row["intended_rule"] == "none" else row["intended_rule"],
                argument=row["argument"].strip() or None,
                group=f"{row['intended_rule']}:{row['argument']}:{row['line_before']}",
                before=row["line_before"],
                after=row["line_after"],
            )
            for row in csv.DictReader(f)
            if (row.get("text") or "").strip()
        ]
