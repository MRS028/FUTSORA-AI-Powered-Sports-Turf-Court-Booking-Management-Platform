"""A simple rate limiter that keeps the recent requests of each key in memory.

It protects login from password guessing and chat from running up the LLM bill.
Limit of this design: the counters live in one process, so they reset on restart and each
worker has its own counters. With several workers use a shared store such as Redis.
"""

import time
from collections import deque
from typing import Annotated

from fastapi import Depends, Request

from app.core.exceptions import RateLimitedError

LONGEST_WINDOW = 3600
MAX_KEYS = 10_000  # memory er upor lagam, onek random key dile purono gulo mudhe jay


class RateLimiter:
    def __init__(self) -> None:
        self.hits: dict[str, deque[float]] = {}

    def check(self, key: str, limit: int, window_seconds: int) -> None:
        """Count one request for the key, or raise RateLimitedError if it is over the limit."""
        now = time.monotonic()
        if len(self.hits) > MAX_KEYS:
            self._forget_old(now)

        recent = self.hits.setdefault(key, deque())
        while recent and recent[0] <= now - window_seconds:
            recent.popleft()
        if len(recent) >= limit:
            raise RateLimitedError(retry_after=int(window_seconds - (now - recent[0])) + 1)
        recent.append(now)

    def _forget_old(self, now: float) -> None:
        # longest window we use is one hour, so anything older is safe to drop
        stale = [k for k, hits in self.hits.items() if not hits or hits[-1] <= now - LONGEST_WINDOW]
        for key in stale:
            del self.hits[key]
        if len(self.hits) > MAX_KEYS:  # still too many, start again
            self.hits.clear()


def get_rate_limiter(request: Request) -> RateLimiter:
    return request.app.state.rate_limiter  # one per app, made in create_app


def client_ip(request: Request) -> str:
    # X-Forwarded-For ke nijera biswas kori na, keu mithya likhte pare.
    # Proxy'r pichone uvicorn --proxy-headers diye chalale ei value ta thik hoy.
    return request.client.host if request.client else "unknown"


RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]
