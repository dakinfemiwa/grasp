"""Schema for content/topics/topics.yaml, checked against what can actually generate questions."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.engine import all_templates
from app.workings.questions import generate

TOPICS_PATH = Path(__file__).resolve().parents[2] / "content" / "topics" / "topics.yaml"


class Topic(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str = Field(pattern=r"^[a-z0-9-]+$", max_length=60)
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=300)
    kind: Literal["workings", "model"]
    sources: list[str] = Field(min_length=1)  # workings family ids, or template ids
    levels: list[Literal["gcse", "gcse_higher", "a_level"]] = Field(min_length=1)


class TopicCatalogue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    topics: list[Topic] = Field(min_length=1)

    @model_validator(mode="after")
    def check_sources(self) -> "TopicCatalogue":
        slugs = [t.slug for t in self.topics]
        sources = [s for t in self.topics for s in t.sources]
        problems = [f"duplicate slug {s}" for s in sorted({s for s in slugs if slugs.count(s) > 1})]
        templates = {t.id for t in all_templates()}
        # A question counts towards every topic that lists it, so only questions that really join topics may repeat.
        joining = {t.id for t in all_templates() if getattr(t, "joins_topics", False)}
        problems += [f"source {s} used twice" for s in sorted({s for s in sources if sources.count(s) > 1} - joining)]
        problems += [f"{t.slug}: lists a source twice" for t in self.topics if len(set(t.sources)) != len(t.sources)]
        for topic in self.topics:
            for source in topic.sources:
                if topic.kind == "model" and source not in templates:
                    problems.append(f"{topic.slug}: unknown template {source}")
                if topic.kind == "workings":
                    try:
                        generate(1, source)
                    except (KeyError, ValueError):
                        problems.append(f"{topic.slug}: unknown question family {source}")
        if problems:
            raise ValueError("; ".join(problems))
        return self


def load_topics(path: Path = TOPICS_PATH) -> TopicCatalogue:
    return TopicCatalogue.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
