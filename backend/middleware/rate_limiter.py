"""
Configurable Per-Client Sliding-Window Rate Limiter (`backend/middleware/rate_limiter.py`).

Prevents API abuse by limiting requests per client IP within a configurable
time window, returning `429 Too Many Requests` when exceeded (`architecture.md` §3.2).
"""
from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Any, Callable, Deque, Dict

from backend.compat import FastAPI, JSONResponse, Request, Response


class RateLimiterMiddleware:
    """Sliding-window rate limiter per client host."""

    def __init__(self, max_requests: int = 120, window_seconds: float = 60.0) -> None:
        self.max_requests = max(1, int(max_requests))
        self.window_seconds = max(1.0, float(window_seconds))
        self._history: Dict[str, Deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        """Clear rate-limit counters."""
        self._history.clear()

    def allow_request(self, client_host: str) -> bool:
        now = time.monotonic()
        q = self._history[client_host]
        cutoff = now - self.window_seconds
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True

    def register(self, app: FastAPI) -> None:
        """Attach this rate limiter as HTTP middleware on `app`."""

        @app.middleware("http")
        async def enforce_rate_limit(
            request: Request,
            call_next: Callable[[Request], Any],
        ) -> Response:
            client_obj = getattr(request, "client", None)
            host = getattr(client_obj, "host", "127.0.0.1") if client_obj else "127.0.0.1"
            if not self.allow_request(host):
                return JSONResponse(
                    content={
                        "error": "Too Many Requests",
                        "detail": (
                            f"Rate limit exceeded ({self.max_requests} requests "
                            f"per {int(self.window_seconds)}s)."
                        ),
                        "status_code": 429,
                    },
                    status_code=429,
                )
            return await call_next(request)

