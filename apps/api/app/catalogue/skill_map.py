"""content/objective_skills.yaml: the link between practice objectives and diagnosed skills.

Authors and reports may use it. It must not be used to move evidence from one to the other: see the note in the file.
"""

from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

from app.catalogue import load_catalogue
from app.core.config import BACKEND_DIR
from app.knowledge import get_knowledge

SKILL_MAP_PATH = BACKEND_DIR / "content" / "objective_skills.yaml"


class SkillMap(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: int = Field(ge=1)
    uses: dict[str, tuple[str, ...]]


def check(m: SkillMap) -> SkillMap:
    objectives, skills = {o.id for o in load_catalogue().objectives}, get_knowledge().skills
    problems = [f"unknown objective {o}" for o in m.uses if o not in objectives]
    problems += [f"{o}: unknown skill {s}" for o, needed in m.uses.items() for s in needed if s not in skills]
    problems += [f"{o}: lists no skill, or one twice" for o, needed in m.uses.items() if not needed or len(set(needed)) < len(needed)]
    if problems:
        raise ValueError("; ".join(problems))
    return m


@lru_cache
def load_skill_map(path: Path = SKILL_MAP_PATH) -> SkillMap:
    return check(SkillMap.model_validate(yaml.safe_load(path.read_text(encoding="utf-8"))))
