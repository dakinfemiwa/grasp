"""Versioned knowledge content: skills, rule-to-skill map, misconceptions and diagnostic probes.

Content is YAML under content/knowledge, validated here at load (dangling references, duplicate ids,
prerequisite cycles, probability tables that do not sum to 1). Every evidence row stores the content
release hash, so history stays interpretable when content changes.
"""

import hashlib
import json
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

from app.core.config import BACKEND_DIR

KNOWLEDGE_DIR = BACKEND_DIR / "content" / "knowledge"
Id = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Prob = Annotated[float, Field(gt=0.0, lt=1.0)]
RESPONSES = ("correct", "matches", "other_wrong")


class KnowledgeError(Exception):
    """Content failed validation. The message lists every problem."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class BktParams(_Model):
    p0: Prob  # prior mastery
    learn: Prob  # T: acquisition rate after a practice opportunity
    slip: Prob
    guess: Prob

    @model_validator(mode="after")
    def _identifiable(self) -> "BktParams":
        if self.slip + self.guess >= 1:
            raise ValueError("slip + guess must be < 1, otherwise an answer carries no information")
        return self


class Skill(_Model):
    id: Id
    revision: int = Field(ge=1)
    title: Text
    prerequisites: tuple[Id, ...] = ()
    bkt: BktParams


class Misconception(_Model):
    id: Id
    revision: int = Field(ge=1)
    title: Text
    description: Text
    skills: tuple[Id, ...]  # the skills this belief interferes with
    prior: Prob


class RuleSkills(_Model):
    rule_id: Id
    skills: tuple[Id, ...] = Field(min_length=1)


class FamilyOutcome(_Model):
    """The skill whose (weak) evidence a correct final answer gives when no method is shown."""

    family_id: Text
    skill: Id


class Likelihood(_Model):
    correct: Prob
    matches: Prob  # the response matches the misconception's signature
    other_wrong: Prob

    @model_validator(mode="after")
    def _sums_to_one(self) -> "Likelihood":
        if abs(self.correct + self.matches + self.other_wrong - 1.0) > 1e-6:
            raise ValueError("response probabilities must sum to 1")
        return self


class Hypothesis(_Model):
    misconception: Id
    given_held: Likelihood
    given_not_held: Likelihood


class Probe(_Model):
    id: Id
    family_id: Text
    variant: Text
    title: Text
    skills: tuple[Id, ...] = Field(min_length=1)
    cost: float = Field(gt=0)
    hypotheses: tuple[Hypothesis, ...] = ()


class KnowledgeFile(_Model):
    release: Text
    skills: tuple[Skill, ...]
    rule_skills: tuple[RuleSkills, ...]
    family_outcomes: tuple[FamilyOutcome, ...] = ()
    misconceptions: tuple[Misconception, ...]
    probes: tuple[Probe, ...]


class Knowledge(_Model):
    release: str
    content_hash: str
    skills: dict[str, Skill]
    misconceptions: dict[str, Misconception]
    rule_skills: dict[str, tuple[str, ...]]
    family_outcomes: dict[str, str]
    probes: dict[str, Probe]


def _problems(f: KnowledgeFile) -> list[str]:
    out: list[str] = []

    def dupes(kind: str, ids: list[str]) -> None:
        out.extend(f"duplicate {kind} id: {i}" for i in sorted({i for i in ids if ids.count(i) > 1}))

    skill_ids = [s.id for s in f.skills]
    dupes("skill", skill_ids)
    dupes("misconception", [m.id for m in f.misconceptions])
    dupes("probe", [p.id for p in f.probes])
    dupes("rule", [r.rule_id for r in f.rule_skills])
    known = set(skill_ids)
    mis = {m.id for m in f.misconceptions}
    for s in f.skills:
        out.extend(f"skill {s.id}: unknown prerequisite {p}" for p in s.prerequisites if p not in known)
    for m in f.misconceptions:
        out.extend(f"misconception {m.id}: unknown skill {k}" for k in m.skills if k not in known)
    for r in f.rule_skills:
        out.extend(f"rule {r.rule_id}: unknown skill {k}" for k in r.skills if k not in known)
    for o in f.family_outcomes:
        if o.skill not in known:
            out.append(f"family {o.family_id}: unknown skill {o.skill}")
    for p in f.probes:
        out.extend(f"probe {p.id}: unknown skill {k}" for k in p.skills if k not in known)
        out.extend(f"probe {p.id}: unknown misconception {h.misconception}" for h in p.hypotheses if h.misconception not in mis)
    # Strict prerequisites must form a DAG.
    graph = {s.id: [p for p in s.prerequisites if p in known] for s in f.skills}
    state: dict[str, int] = {}

    def visit(node: str, path: list[str]) -> None:
        if state.get(node) == 2:
            return
        if state.get(node) == 1:
            out.append("prerequisite cycle: " + " -> ".join(path[path.index(node):] + [node]))
            return
        state[node] = 1
        for nxt in graph[node]:
            visit(nxt, path + [node])
        state[node] = 2

    for n in graph:
        visit(n, [])
    return out


def load_knowledge(directory: Path = KNOWLEDGE_DIR) -> Knowledge:
    files = sorted(directory.glob("*.yaml"))
    if not files:
        raise KnowledgeError(f"no knowledge files in {directory}")
    parsed: list[KnowledgeFile] = []
    for path in files:
        try:
            parsed.append(KnowledgeFile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8"))))
        except (ValidationError, yaml.YAMLError) as exc:
            raise KnowledgeError(f"{path.name}: {exc}") from exc
    merged = KnowledgeFile(
        release="+".join(p.release for p in parsed),
        skills=tuple(s for p in parsed for s in p.skills),
        rule_skills=tuple(r for p in parsed for r in p.rule_skills),
        family_outcomes=tuple(o for p in parsed for o in p.family_outcomes),
        misconceptions=tuple(m for p in parsed for m in p.misconceptions),
        probes=tuple(x for p in parsed for x in p.probes),
    )
    if problems := _problems(merged):
        raise KnowledgeError("invalid knowledge content:\n- " + "\n- ".join(problems))
    canonical = json.dumps(merged.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return Knowledge(
        release=merged.release,
        content_hash=hashlib.sha256(canonical.encode()).hexdigest(),
        skills={s.id: s for s in merged.skills},
        misconceptions={m.id: m for m in merged.misconceptions},
        rule_skills={r.rule_id: r.skills for r in merged.rule_skills},
        family_outcomes={o.family_id: o.skill for o in merged.family_outcomes},
        probes={p.id: p for p in merged.probes},
    )
