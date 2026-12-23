"""Minimal, expert-authored help tied to a misconception. No adaptive policy, no generated text."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import BACKEND_DIR
from app.knowledge import get_knowledge
from app.workings.questions import FAMILY_IDS

CONTENT = BACKEND_DIR / "content" / "teaching" / "interventions.yaml"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Contrast(_Model):
    valid: str
    invalid: str
    why: str


class Intervention(_Model):
    misconception: str
    revision: int = Field(ge=1)
    hint: str
    worked_example: tuple[str, ...] = Field(min_length=2)
    contrast: Contrast
    transfer_family: str


class TeachingContent(_Model):
    version: str
    review: Literal["draft", "reviewed", "approved"]
    interventions: tuple[Intervention, ...]


def load_teaching(path: Path = CONTENT) -> TeachingContent:
    content = TeachingContent.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    known = get_knowledge().misconceptions
    for i in content.interventions:
        if i.misconception not in known or known[i.misconception].revision != i.revision:
            raise ValueError(f"intervention for unknown misconception or revision: {i.misconception}")
        if i.transfer_family not in FAMILY_IDS:
            raise ValueError(f"unknown transfer family: {i.transfer_family}")
    return content


@lru_cache
def get_teaching() -> TeachingContent:
    return load_teaching()
