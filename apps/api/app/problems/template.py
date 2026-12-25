"""Adapter: a problem family served through the existing template engine, storage and marking."""

import random
from abc import abstractmethod
from typing import Any

from app.engine.base import Bounds, ValidationCategory, ValidationCheck
from app.engine.steps import NoSlots, StepTemplate
from app.problems.fingerprint import describe
from app.problems.spec import Problem


class ProblemTemplate(StepTemplate):
    """One task of a problem family. Subclasses turn parameters into a `Problem` and check it by another route."""

    @abstractmethod
    def problem(self, p: Any) -> Problem: ...

    @abstractmethod
    def verify(self, p: Any, problem: Problem) -> list[str]:
        """Everything wrong with the problem, worked out from `problem.given` and not from the parameters."""

    @abstractmethod
    def sample(self, rng: random.Random, bounds: Bounds) -> Any: ...

    def render_prompt(self, p: Any, s: NoSlots) -> str:
        return self.problem(p).prompt

    def answers(self, p: Any) -> dict[str, Any]:
        return self.problem(p).answers

    def explain(self, p: Any) -> dict[str, str]:
        return self.problem(p).explanations

    def difficulty(self, p: Any) -> int:
        return self.problem(p).difficulty

    def metadata(self, p: Any, s: NoSlots) -> dict[str, Any]:
        return describe(self.problem(p))

    def checks(self, p: Any, s: NoSlots, prompt: str) -> list[ValidationCheck]:
        wrong = self.verify(p, self.problem(p))
        return [ValidationCheck("independently_verified", ValidationCategory.MATHEMATICAL, not wrong, "; ".join(wrong))]
