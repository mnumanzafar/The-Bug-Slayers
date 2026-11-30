"""
FastAPI Dependency Injection Providers (`backend/dependencies.py`).
Provides singletons for `Principal` (`F-05`), `JobManager`, `AuditOrchestrator`,
`ReportGeneratorService`, `EvaluationService`, and `Embedder`.
"""
from __future__ import annotations

from typing import Optional

from backend.compat import Request
from backend.services.audit_orchestrator import AuditOrchestrator
from backend.services.evaluation_service import EvaluationService
from backend.services.job_manager import JobManager
from backend.services.report_generator import ReportGeneratorService
from contracts.common import Principal
from core.embedder import BGEEmbedder

_JOB_MANAGER: Optional[JobManager] = None
_REPORT_GENERATOR: Optional[ReportGeneratorService] = None
_EVALUATION_SERVICE: Optional[EvaluationService] = None
_ORCHESTRATOR: Optional[AuditOrchestrator] = None
_EMBEDDER: Optional[BGEEmbedder] = None


def get_embedder() -> BGEEmbedder:
    global _EMBEDDER
    if _EMBEDDER is None:
        _EMBEDDER = BGEEmbedder()
    return _EMBEDDER


def get_job_manager() -> JobManager:
    global _JOB_MANAGER
    if _JOB_MANAGER is None:
        _JOB_MANAGER = JobManager()
    return _JOB_MANAGER


def get_report_generator() -> ReportGeneratorService:
    global _REPORT_GENERATOR
    if _REPORT_GENERATOR is None:
        _REPORT_GENERATOR = ReportGeneratorService()
    return _REPORT_GENERATOR


def get_evaluation_service() -> EvaluationService:
    global _EVALUATION_SERVICE
    if _EVALUATION_SERVICE is None:
        _EVALUATION_SERVICE = EvaluationService()
    return _EVALUATION_SERVICE


def get_orchestrator() -> AuditOrchestrator:
    global _ORCHESTRATOR
    if _ORCHESTRATOR is None:
        _ORCHESTRATOR = AuditOrchestrator(
            job_manager=get_job_manager(),
            report_generator=get_report_generator(),
            embedder=get_embedder(),
        )
    return _ORCHESTRATOR


def get_principal(request: Optional[Request] = None) -> Principal:
    """
    Lightweight auth hook (`F-05`): extracts `X-User-Id` and `X-Role` headers
    when present, defaulting to `local_user` / `admin` in local mode.
    """
    if request is None:
        return Principal()
    headers = getattr(request, "headers", {}) or {}
    owner_id = headers.get("x-user-id", "local_user")
    role = headers.get("x-role", "admin")
    return Principal(owner_id=owner_id, role=role)

