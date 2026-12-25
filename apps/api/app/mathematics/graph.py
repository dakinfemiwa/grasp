"""Diagrams shown with a question, as data. The client draws them and never works anything out.

A graph carries its curve and the same information as a table of whole-number points, so that a question can be
answered without seeing the picture. It must never carry the equation or name a feature the student has to find.
"""

from dataclasses import dataclass

from app.mathematics.poly import Poly

X_LIMIT, Y_LIMIT = 8, 10  # one grid square is one unit on both axes
PER_UNIT = 8  # curve points per unit of x


@dataclass(frozen=True)
class Graph:
    label: str  # "" when there is only one
    x_range: tuple[int, int]
    y_range: tuple[int, int]
    curve: tuple[tuple[float, float], ...]  # runs just past the edges, where the client cuts it off
    table: tuple[tuple[int, int], ...]  # every whole-number point on the curve inside the axes


def height(p: Poly, x: float) -> float:
    """Exact despite the floats when coefficients are small whole numbers and x is a multiple of 1/PER_UNIT."""
    return sum(float(c) * x**d for d, c in p.items())


def graph(p: Poly, label: str = "") -> Graph:
    if any(c.denominator != 1 for c in p.values()):
        raise ValueError("only whole-number coefficients can be plotted exactly")
    points = [(i / PER_UNIT, height(p, i / PER_UNIT)) for i in range(-X_LIMIT * PER_UNIT, X_LIMIT * PER_UNIT + 1)]
    inside = [i for i, (_, y) in enumerate(points) if abs(y) <= Y_LIMIT]
    if not inside:
        raise ValueError("the curve is outside the axes")
    return Graph(
        label=label,
        x_range=(-X_LIMIT, X_LIMIT),
        y_range=(-Y_LIMIT, Y_LIMIT),
        curve=tuple(points[max(0, inside[0] - 1): inside[-1] + 2]),
        table=tuple((int(x), int(y)) for x, y in points if x.is_integer() and abs(y) <= Y_LIMIT),
    )
