"""
Global Exception & HTTP Error Handler Middleware (`backend/middleware/error_handler.py`).

Catches `HTTPException` and unhandled runtime exceptions and converts them
into safe, structured JSON responses without leaking internal stack traces
or secrets (`architecture.md` §3.2 & `AI_RULES.md` §7).
"""
from __future__ import annotations

import logging
from typing import Any

from backend.compat import FastAPI, HTTPException, JSONResponse, Request

logger = logging.getLogger(__name__)


def register_error_handlers(app: FastAPI) -> None:
    """Attach safe HTTPException and fallback Exception handlers to `app`."""

    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            content={
                "error": "HTTPException",
                "detail": exc.detail,
                "status_code": exc.status_code,
            },
            status_code=exc.status_code,
            headers=getattr(exc, "headers", None),
        )

    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        path = getattr(request, "path", str(getattr(request, "url", "")))
        logger.error("Unhandled exception on %s: %s", path, exc)
        return JSONResponse(
            content={
                "error": "Internal Server Error",
                "detail": "An unexpected internal error occurred while processing the request.",
                "status_code": 500,
            },
            status_code=500,
        )

    app.add_exception_handler(HTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, generic_exception_handler)

