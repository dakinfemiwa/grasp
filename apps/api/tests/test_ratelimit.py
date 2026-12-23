import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.ratelimit import RateLimiter
from app.main import app

BASE = "/api/v1/workings"


class Clock:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


def test_limiter_allows_up_to_limit_then_blocks_then_recovers():
    clock = Clock()
    rl = RateLimiter(clock)
    assert [rl.check("k", 3, 60) for _ in range(3)] == [None, None, None]
    wait = rl.check("k", 3, 60)
    assert wait is not None and 59 <= wait <= 60
    clock.t += 61
    assert rl.check("k", 3, 60) is None


def test_limiter_keys_are_independent():
    rl = RateLimiter(Clock())
    assert rl.check("a", 1, 60) is None and rl.check("a", 1, 60) is not None
    assert rl.check("b", 1, 60) is None


def test_limiter_sliding_window_frees_oldest_hit_first():
    clock = Clock()
    rl = RateLimiter(clock)
    rl.check("k", 2, 60)
    clock.t += 30
    rl.check("k", 2, 60)
    assert rl.check("k", 2, 60) is not None
    clock.t += 31  # the first hit is now 61s old, the second only 31s
    assert rl.check("k", 2, 60) is None
    assert rl.check("k", 2, 60) is not None


@pytest.fixture
def tight(client: TestClient):
    app.dependency_overrides[get_settings] = lambda: Settings(rate_limit_steps_per_minute=2, rate_limit_attempts_per_hour=2)
    yield client
    app.dependency_overrides.pop(get_settings, None)


def _headers(make_token, sub="user_test_1"):
    return {"Authorization": f"Bearer {make_token(sub=sub)}"}


def test_steps_are_limited_with_429_in_the_standard_error_shape(tight, make_token):
    h = _headers(make_token)
    attempt = tight.post(f"{BASE}/attempts", json={"seed": 1}, headers=h).json()
    codes = []
    for i in range(1, 5):
        body = {"client_step_id": f"s{i}", "sequence": i, "workings": {"format": "math", "expression": "x = 1"}}
        codes.append(tight.post(f"{BASE}/attempts/{attempt['id']}/steps", json=body, headers=h))
    assert [r.status_code for r in codes] == [201, 201, 429, 429]
    r = codes[2]
    assert r.json()["error"]["code"] == "RATE_LIMITED"
    assert int(r.headers["Retry-After"]) >= 1


def test_one_users_budget_does_not_affect_another(tight, make_token):
    a, b = _headers(make_token, "user_a"), _headers(make_token, "user_b")
    assert [tight.post(f"{BASE}/attempts", json={}, headers=a).status_code for _ in range(3)] == [201, 201, 429]
    assert tight.post(f"{BASE}/attempts", json={}, headers=b).status_code == 201


def test_unauthenticated_requests_are_401_not_counted_or_429(tight):
    assert [tight.post(f"{BASE}/attempts", json={}).status_code for _ in range(5)] == [401] * 5


def test_limiting_can_be_disabled(client, make_token):
    app.dependency_overrides[get_settings] = lambda: Settings(rate_limit_enabled=False, rate_limit_attempts_per_hour=1)
    try:
        h = _headers(make_token)
        assert all(client.post(f"{BASE}/attempts", json={}, headers=h).status_code == 201 for _ in range(3))
    finally:
        app.dependency_overrides.pop(get_settings, None)


def test_oversized_bodies_are_rejected_with_413(client, make_token):
    h = {**_headers(make_token), "Content-Type": "application/json"}
    big = '{"seed": 1, "family_id": "' + "a" * 20_000 + '"}'
    r = client.post(f"{BASE}/attempts", content=big, headers=h)
    assert r.status_code == 413
    assert r.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_chunked_oversized_body_is_also_rejected(client, make_token):
    h = {**_headers(make_token), "Content-Type": "application/json"}

    def chunks():
        for _ in range(40):
            yield b"a" * 1000

    r = client.post(f"{BASE}/attempts", content=chunks(), headers=h)
    assert r.status_code == 413
