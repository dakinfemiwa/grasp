"""Joining parts of different topics into one question, only where the join has been approved.

A stage turns one kind of thing into another ("a curve" into "where it crosses the x-axis"). Two stages can be joined
when the first gives what the second needs AND the pair is listed in ALLOWED: fitting together is not enough, because a
pair may make sense mathematically and still be a poor question. Families call `chain` while they are being imported,
so a pair that is not allowed stops the application from starting instead of reaching a student.

To allow a new pair, add it here, write the question that uses it and have someone read samples.
"""

from dataclasses import dataclass
from typing import Literal

from app.problems.spec import Operation

Thing = Literal["curve", "gradient_function", "crossings", "stationary_x", "area"]


class CompositionError(ValueError):
    pass


@dataclass(frozen=True)
class Stage:
    name: str
    objective: str  # the skill this part draws on
    needs: Thing
    gives: Thing
    operations: tuple[str, ...]


FIND_CROSSINGS = Stage("find_crossings", "ALG-02", "curve", "crossings", ("set_curve_zero", "factorise", "zero_product"))
AREA_BETWEEN = Stage("area_between", "CAL-04", "crossings", "area", ("integrate", "substitute_limits"))
SIZE_OF_AREA = Stage("size_of_area", "CAL-04", "area", "area", ("take_size_of_negative_integral",))
STATIONARY_X = Stage("stationary_x", "CAL-07", "gradient_function", "stationary_x", ("set_gradient_zero", "solve_linear"))
CURVE_THROUGH = Stage(
    "curve_through", "CAL-10", "gradient_function", "curve", ("integrate_with_constant", "substitute_point", "solve_linear"))
CURVE_FROM_STATIONARY = Stage(
    "curve_from_stationary", "CAL-10", "stationary_x", "curve", ("integrate_with_constant", "substitute_point", "solve_linear"))

ALLOWED = frozenset({
    ("find_crossings", "area_between"),
    ("area_between", "size_of_area"),
    ("stationary_x", "curve_from_stationary"),
    ("curve_through", "find_crossings"),
})


def chain(*stages: Stage) -> tuple[Operation, ...]:
    """The reasoning of a question made of these stages in order, each step using the one before."""
    if len(stages) < 2:
        raise CompositionError("a composition joins at least two stages")
    for first, second in zip(stages, stages[1:], strict=False):
        if first.gives != second.needs:
            raise CompositionError(f"{second.name} needs a {second.needs}, but {first.name} gives a {first.gives}")
        if (first.name, second.name) not in ALLOWED:
            raise CompositionError(f"{first.name} followed by {second.name} is not an approved pair")
    names = [operation for stage in stages for operation in stage.operations]
    return tuple(Operation(name, (i - 1,) if i else ()) for i, name in enumerate(names))
