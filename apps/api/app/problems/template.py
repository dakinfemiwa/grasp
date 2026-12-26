"""Adapter: a problem family served through the existing template engine, storage and marking."""

import random
from abc import abstractmethod
from functools import lru_cache
from typing import Any, ClassVar

from app.engine.base import Bounds, ValidationCategory, ValidationCheck
from app.engine.steps import NoSlots, StepTemplate
from app.mathematics.graph import Graph
from app.problems.fingerprint import describe
from app.problems.spec import Problem


@lru_cache(maxsize=64)
def described(template: "ProblemTemplate", p: Any) -> Problem:
    """The engine asks for the prompt, answers, checks and so on separately; build the problem once for all of them."""
    return template.problem(p)


class ProblemTemplate(StepTemplate):
    """One task of a problem family. Subclasses turn parameters into a `Problem` and check it by another route."""

    joins_topics: ClassVar[bool] = False  # needs several topics, so it may be listed under each of them

    @abstractmethod
    def problem(self, p: Any) -> Problem: ...

    @abstractmethod
    def verify(self, p: Any, problem: Problem) -> list[str]:
        """Everything wrong with the problem, worked out from `problem.given` and not from the parameters."""

    @abstractmethod
    def sample(self, rng: random.Random, bounds: Bounds) -> Any: ...

    def render_prompt(self, p: Any, s: NoSlots) -> str:
        return described(self, p).prompt

    def figures(self, p: Any, s: NoSlots) -> tuple[Graph, ...]:
        return described(self, p).figures

    def answers(self, p: Any) -> dict[str, Any]:
        return described(self, p).answers

    def explain(self, p: Any) -> dict[str, str]:
        return described(self, p).explanations

    def difficulty(self, p: Any) -> int:
        return described(self, p).difficulty

    def metadata(self, p: Any, s: NoSlots) -> dict[str, Any]:
        return describe(described(self, p))

    def checks(self, p: Any, s: NoSlots, prompt: str) -> list[ValidationCheck]:
        wrong = self.verify(p, described(self, p))
        return [ValidationCheck("independently_verified", ValidationCategory.MATHEMATICAL, not wrong, "; ".join(wrong))]
