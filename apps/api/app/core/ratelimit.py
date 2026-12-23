"""Per-user rate limiting and a request-body cap.

The limiter is in-process: correct for a single API instance, per-instance (so too lenient) if several run.
Swap the store for Postgres or Redis behind `RateLimiter.check` before scaling out.
No global mutable state beyond one cached instance, which tests clear.
"""

import threading
import time
from collections import deque
from collections.abc import Callable
from functools import lru_cache

from fastapi import Depends, HTTPException, status

from app.core.auth import get_current_user
from app.core.config import Settings, get_settings
from app.models import User


class RateLimiter:
    """Sliding window: at most `limit` hits per `window_s` seconds for each key."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_s: float) -> float | None:
        """Record a hit. Returns None if allowed, else seconds until the next hit would be allowed."""
        now = self._clock()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= now - window_s:
                hits.popleft()
            if len(hits) >= limit:
                return max(hits[0] + window_s - now, 0.001)
            hits.append(now)
            if len(self._hits) > 10_000:  # bound memory: drop idle keys
                for k in [k for k, v in self._hits.items() if not v or v[-1] <= now - window_s]:
                    self._hits.pop(k, None)
            return None


@lru_cache
def get_limiter() -> RateLimiter:
    return RateLimiter()


def limited(
    bucket: str, limit_of: Callable[[Settings], int], window_s: float, user_of: Callable[..., User] = get_current_user
) -> Callable[..., User]:
    """FastAPI dependency factory: authenticates, then spends one hit from the user's `bucket`.

    Returns the user, so a route can use it in place of `get_current_user`.
    """

    def dependency(
        user: User = Depends(user_of),
        limiter: RateLimiter = Depends(get_limiter),
        settings: Settings = Depends(get_settings),
    ) -> User:
        if not settings.rate_limit_enabled:
            return user
        retry_after = limiter.check(f"{bucket}:{user.id}", limit_of(settings), window_s)
        if retry_after is not None:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "You are going a little fast. Please wait a moment and try again.",
                headers={"Retry-After": str(int(retry_after) + 1)},
            )
        return user

    return dependency


class BodyLimitMiddleware:
    """Rejects request bodies over `max_bytes` with 413, by Content-Length and by bytes actually read."""

    def __init__(self, app, max_bytes: int) -> None:  # noqa: ANN001
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send) -> None:  # noqa: ANN001
        if scope["type"] != "http" or scope["method"] in ("GET", "HEAD", "OPTIONS"):
            await self.app(scope, receive, send)
            return
        declared = dict(scope["headers"]).get(b"content-length")
        if declared is not None and declared.isdigit() and int(declared) > self.max_bytes:
            await self._reject(send)
            return

        seen = 0
        exceeded = False
        replied = False

        async def counting_receive():  # noqa: ANN202
            nonlocal seen, exceeded
            message = await receive()
            if message["type"] == "http.request":
                seen += len(message.get("body", b""))
                if seen > self.max_bytes:
                    exceeded = True
                    raise _TooLarge  # the framework may wrap this; tracking_send fixes the reply
            return message

        async def tracking_send(message) -> None:  # noqa: ANN001
            nonlocal replied
            if exceeded:  # whatever the app tried to answer, the truthful answer is 413
                if not replied:
                    replied = True
                    await self._reject(send)
                return
            await send(message)

        try:
            await self.app(scope, counting_receive, tracking_send)
        except _TooLarge:
            if not replied:
                await self._reject(send)

    @staticmethod
    async def _reject(send) -> None:  # noqa: ANN001
        body = b'{"error":{"code":"PAYLOAD_TOO_LARGE","message":"Request body is too large."}}'
        await send(
            {"type": "http.response.start", "status": 413, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]}
        )
        await send({"type": "http.response.body", "body": body})


class _TooLarge(Exception):
    pass
