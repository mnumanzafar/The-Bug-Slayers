"""
Master API Router (`backend/api/router.py`).
Mounts all v1 and v2 route groups under `/api`.
"""
from __future__ import annotations

from backend.api import (
    audit_routes,
    crawl_routes,
    evaluation_routes,
    export_routes,
    health_routes,
    results_routes,
    v2_routes,
)
from backend.compat import APIRouter

api_router = APIRouter(prefix="/api")

api_router.include_router(health_routes.router)
api_router.include_router(crawl_routes.router)
api_router.include_router(audit_routes.router)
api_router.include_router(results_routes.router)
api_router.include_router(export_routes.router)
api_router.include_router(evaluation_routes.router)
api_router.include_router(v2_routes.router)

