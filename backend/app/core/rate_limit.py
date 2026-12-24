"""Sliding-window rate limiter held in process memory.

Each server process counts separately. For several workers or instances, replace
this with a shared store (e.g. Redis) or rate limit at the reverse proxy.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.config import get_settings
from app.core.errors import APIError


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window: float = 60.0) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > 10_000:  # drop idle clients so memory stays bounded
                for stale in [k for k, q in self._hits.items() if not q or q[-1] < now - window]:
                    del self._hits[stale]
            queue = self._hits[key]
            while queue and queue[0] <= now - window:
                queue.popleft()
            if len(queue) >= limit:
                retry = int(window - (now - queue[0])) + 1
                raise APIError(429, "rate_limited", "Too many requests. Please wait and try again.",
                               {"Retry-After": str(retry)})
            queue.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


def _client(request: Request) -> str:
    # Behind a proxy, run uvicorn with --proxy-headers so this is the real client address.
    return request.client.host if request.client else "unknown"


def chat_limit(request: Request) -> None:
    limiter.check(f"chat:{_client(request)}", get_settings().chat_rate_limit_per_minute)


def login_limit(request: Request) -> None:
    limiter.check(f"login:{_client(request)}", get_settings().login_rate_limit_per_minute)


def public_limit(request: Request) -> None:
    limiter.check(f"public:{_client(request)}", get_settings().public_rate_limit_per_minute)
