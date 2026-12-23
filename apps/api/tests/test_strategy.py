from collections.abc import Callable

import pytest
from sqlalchemy import func, select

from app.mathematics.rules import DIVIDE_BOTH, SUBTRACT_BOTH
from app.mathematics.search import shortest_route
from app.models import StrategyEvaluation
from app.workings.questions import generate

BASE = "/api/v1/workings/attempts"


@pytest.fixture
def headers(make_token: Callable[..., str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token()}"}


def test_shortest_route_divides_first():
    assert shortest_route("3(x + 2) = 21").rules == (DIVIDE_BOTH, SUBTRACT_BOTH)


@pytest.mark.parametrize("seed", range(40))
def test_every_generated_equation_has_a_checked_route_ending_at_its_solution(seed):
    q = generate(seed)
    route = shortest_route(q.start_equation)
    assert route and route.lines[-1] == f"x = {q.solution}"


@pytest.mark.parametrize("equation", ["x*x = 9", "1/x = 2", "nonsense"])
def test_search_gives_up_on_what_it_cannot_do(equation):
    assert shortest_route(equation) is None


def test_remarks_follow_the_route_without_changing_marks(client, headers, db):
    attempt = client.post(BASE, json={"seed": 1}, headers=headers).json()
    a, rest = attempt["start_equation"].split("(x ")
    b, c = rest.split(") = ")
    a, b, c = int(a), int(b.replace(" ", "")), int(c)
    x = c // a - b
    lines = [f"{a}x {'+' if a * b > 0 else '-'} {abs(a * b)} = {c}", f"{a}x = {c - a * b}", f"x = {x}"]
    for i, line in enumerate(lines, start=1):
        body = {"client_step_id": f"s{i}", "sequence": i, "workings": {"format": "math", "expression": line}}
        client.post(f"{BASE}/{attempt['id']}/steps", json=body, headers=headers)
    result = client.post(f"{BASE}/{attempt['id']}/finish", headers=headers).json()
    notes = " ".join(result["strategy_notes"])
    assert result["marks_awarded"] == 3
    if a > 1:
        assert "expanded the bracket first" in notes and "Both routes are correct" in notes
    again = client.post(f"{BASE}/{attempt['id']}/finish", headers=headers).json()
    assert again == result and client.get(f"{BASE}/{attempt['id']}", headers=headers).json()["result"] == result
    assert db.scalar(select(func.count()).select_from(StrategyEvaluation)) == 1
