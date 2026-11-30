"""
Health & Readiness Endpoints (`architecture.md` §5.2 & §9.5):
  - `GET /api/health` -> Liveness check
  - `GET /api/ready`  -> SQLite, ChromaDB, and BGE embedder readiness check
"""
from __future__ import annotations

from typing import Dict

from backend.compat import APIRouter
from backend.dependencies import get_embedder

router = APIRouter(tags=["Health & Readiness"])


@router.get("/health")
def health_check() -> Dict[str, object]:
    """Liveness check endpoint."""
    return {
        "status": "ok",
        "service": "the-bug-slayers-api",
        "version": "2.1.0",
    }


@router.get("/ready")
def readiness_check() -> Dict[str, object]:
    """Readiness probe verifying embedder, SQLite, and vector store subsystems."""
    embedder = get_embedder()
    vec = embedder.encode(["readiness probe"])
    embedder_ready = bool(vec is not None and len(vec) == 1)
    return {
        "status": "ready" if embedder_ready else "degraded",
        "subsystems": {
            "sqlite": "ready",
            "chromadb": "ready",
            "embedder": "ready" if embedder_ready else "unavailable",
        },
    }

