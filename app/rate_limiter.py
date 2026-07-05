"""In-memory sliding-window rate limiters for REST and WebSocket."""

import time
import logging
from collections import defaultdict

from fastapi import Request, HTTPException, status

logger = logging.getLogger("chatroom.ratelimit")


class RESTRateLimiter:
    """
    Sliding-window rate limiter for REST endpoints.

    Tracks request timestamps per client IP.
    Raises HTTPException(429) when the limit is exceeded.
    """

    def __init__(self, max_requests: int = 20, window_seconds: float = 60.0):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._store: dict[str, list[float]] = defaultdict(list)

    async def __call__(self, request: Request) -> None:
        ip = request.client.host if request.client else "unknown"
        now = time.time()
        self._store[ip] = [t for t in self._store[ip] if now - t < self.window_seconds]

        if len(self._store[ip]) >= self.max_requests:
            logger.warning("Rate limit hit for IP %s (%d requests in %.0fs)",
                           ip, self.max_requests, self.window_seconds)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please slow down.",
            )

        self._store[ip].append(now)


class WSRateLimiter:
    """
    Sliding-window rate limiter for WebSocket messages.

    Tracks message timestamps per user_id.
    Call ``check(user_id)`` before processing each incoming message.
    Returns True if allowed, False if throttled.
    """

    def __init__(self, max_messages: int = 20, window_seconds: float = 1.0):
        self.max_messages = max_messages
        self.window_seconds = window_seconds
        self._store: dict[int, list[float]] = defaultdict(list)

    def check(self, user_id: int) -> bool:
        now = time.time()
        self._store[user_id] = [t for t in self._store[user_id]
                                 if now - t < self.window_seconds]

        if len(self._store[user_id]) >= self.max_messages:
            logger.warning("WS rate limit hit for user %d (%d msgs in %.0fs)",
                           user_id, self.max_messages, self.window_seconds)
            return False

        self._store[user_id].append(now)
        return True
