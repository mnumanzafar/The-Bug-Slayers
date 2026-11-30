"""
Request Timing & Structured Logger Middleware (`backend/middleware/request_logger.py`).

Logs incoming HTTP method, path, response status code, and wall-clock execution
time, attaching `X-Process-Time-Ms` to every response (`architecture.md` §3.2).
"""
from __future__ import annotations

import logging
import time
from typing import Any, Callable

from backend.compat import FastAPI, Request, Response

logger = logging.getLogger(__name__)


def register_request_logger(app: FastAPI) -> None:
    """Register HTTP request timing and logging middleware on `app`."""

    @app.middleware("http")
    async def log_requests(request: Request, call_next: Callable[[Request], Any]) -> Response:
        t0 = time.perf_counter()
        response: Response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
        path = getattr(request, "path", str(getattr(request, "url", "")))
        logger.info("%s %s -> %d (%.2f ms)", request.method, path, response.status_code, elapsed_ms)
        return response

