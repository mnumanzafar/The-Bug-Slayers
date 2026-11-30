"""
FastAPI Application Factory & Entrypoint (`backend/main.py`).
Configures CORS, structured error handling, request logging, rate limiting,
and mounts the complete `/api` router (`architecture.md` §5.2 & §9.5).
"""
from __future__ import annotations

import os
from pathlib import Path

from backend.api.router import api_router
from backend.compat import CORSMiddleware, FastAPI, HAS_NATIVE_FASTAPI
from backend.middleware import (
    RateLimiterMiddleware,
    register_error_handlers,
    register_request_logger,
)


def create_app(max_requests_per_window: int = 240, window_seconds: int = 60) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(
        title="The Bug Slayers — AI-Augmented SEO & GEO Audit Platform API",
        version="2.1.0",
        description=(
            "Production-grade REST & SSE API for Technical SEO, AEO, GEO Retrieval Simulation, "
            "JEV Engine, RAG Evidence, Multi-LLM Visibility, Brand Truth, Optimization Lab, "
            "and Module 23 Validation Suite."
        ),
    )

    cors_env = os.getenv(
        "CORS_ALLOW_ORIGINS",
        "http://localhost:8501,http://127.0.0.1:8501,http://localhost:5173,http://127.0.0.1:5173",
    )
    allow_origins = [o.strip() for o in cors_env.split(",") if o.strip()]

    application.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    rate_limiter = RateLimiterMiddleware(
        max_requests=max_requests_per_window,
        window_seconds=window_seconds,
    )
    rate_limiter.register(application)

    register_error_handlers(application)
    register_request_logger(application)

    application.include_router(api_router)

    # In production Docker/VPS deployments, serve built React SPA (`frontend/dist`) if present
    dist_dir = Path(__file__).resolve().parents[1] / "frontend" / "dist"
    if HAS_NATIVE_FASTAPI and dist_dir.is_dir():
        from fastapi.responses import FileResponse  # type: ignore[import-not-found]
        from fastapi.staticfiles import StaticFiles  # type: ignore[import-not-found]

        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            application.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @application.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str):  # type: ignore[no-untyped-def]
            candidate = dist_dir / full_path
            if full_path and candidate.is_file():
                return FileResponse(str(candidate))
            return FileResponse(str(dist_dir / "index.html"))

    return application


app = create_app()


def run_dev_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """
    Launch the backend HTTP server on `http://{host}:{port}`.
    Uses `uvicorn` when installed; otherwise falls back to Python's built-in
    `ThreadingHTTPServer` dispatching directly through `TestClient(app)`.
    """
    try:
        import uvicorn  # type: ignore[import-not-found]

        uvicorn.run("backend.main:app", host=host, port=port, reload=False)
        return
    except ImportError:
        pass

    import json
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from backend.compat import TestClient

    client = TestClient(app)

    class _CompatRequestHandler(BaseHTTPRequestHandler):
        def _handle(self, method: str) -> None:
            content_len = int(self.headers.get("Content-Length", "0") or "0")
            raw_body = self.rfile.read(content_len) if content_len > 0 else b""
            json_payload = None
            if raw_body:
                try:
                    json_payload = json.loads(raw_body.decode("utf-8"))
                except Exception:
                    json_payload = None

            req_headers = {k.lower(): v for k, v in self.headers.items()}
            resp = client.request(
                method=method,
                url=self.path,
                json_data=json_payload,
                headers=req_headers,
            )
            self.send_response(resp.status_code)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "*")
            for hk, hv in getattr(resp, "headers", {}).items():
                if hk.lower() not in ("access-control-allow-origin", "content-length"):
                    self.send_header(hk, str(hv))
            body_bytes = resp.content if isinstance(resp.content, bytes) else str(resp.text).encode("utf-8")
            self.send_header("Content-Length", str(len(body_bytes)))
            self.end_headers()
            self.wfile.write(body_bytes)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "*")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            self._handle("GET")

        def do_POST(self) -> None:  # noqa: N802
            self._handle("POST")

        def do_PUT(self) -> None:  # noqa: N802
            self._handle("PUT")

        def do_DELETE(self) -> None:  # noqa: N802
            self._handle("DELETE")

    server = ThreadingHTTPServer((host, port), _CompatRequestHandler)
    print(f"The Bug Slayers API Server running on http://{host}:{port} (Press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    run_dev_server()

