"""What a problem IS, before anyone decides how to word it.

Four things are kept apart on purpose:
- `built_from`: how the generator made it (often backwards, from the answer);
- `reasoning`: one valid route to the answer;
- `alternatives`: other routes that marking must also accept;
- what a student showed, which is not here at all: only marking an answer can say that.
"""

from dataclasses import dataclass
from typing import Any, Literal

from app.mathematics.graph import Graph
from app.mathematics.syntax import Equation

Direction = Literal["forward", "backward"]
ReasoningType = Literal["calculate", "construct", "find_unknown", "find_error", "match"]
Representation = Literal["equation", "roots", "graph_features", "worked_solution", "graph"]


@dataclass(frozen=True)
class Operation:
    """One step of a solution. `uses` are positions of earlier steps, so the steps always form a directed graph."""

    name: str
    uses: tuple[int, ...] = ()


@dataclass(frozen=True)
class Problem:
    # structure
    family: str
    task: str
    form: str
    given: tuple[Equation, ...]  # the relationships stated in the question
    unknowns: tuple[str, ...]
    constraints: tuple[str, ...]  # conditions the generator guarantees, in words
    built_from: str
    reasoning: tuple[Operation, ...]
    direction: Direction
    reasoning_type: ReasoningType
    representation: Representation
    difficulty: int
    # wording and answers
    prompt: str
    answers: dict[str, Any]  # part name -> expected value
    explanations: dict[str, str]  # part name -> worked step
    alternatives: tuple[tuple[str, ...], ...] = ()  # operation names of other valid routes
    context: str = "abstract"
    scaffolding: int = 0  # 0: no method suggested; 1: split into parts; 2: method named
    figures: tuple[Graph, ...] = ()  # drawn with the question; `verify` must read them, not trust them

    def __post_init__(self) -> None:
        if not self.reasoning:
            raise ValueError("a problem needs at least one reasoning step")
        for i, op in enumerate(self.reasoning):
            if any(not 0 <= u < i for u in op.uses):
                raise ValueError(f"{op.name}: a step can only use earlier steps")
