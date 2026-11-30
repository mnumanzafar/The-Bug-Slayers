"""
Audit Module Results Endpoints (`architecture.md` §5.2):
  - `GET /api/audit/{id}/technical` -> `TechnicalSEOResult` (Module 1, Page 3)
  - `GET /api/audit/{id}/retrieval` -> `RetrievalAuditResult` (Module 2, Page 4)
  - `GET /api/audit/{id}/coverage`  -> `CoverageAuditResult` (Module 3, Page 5)
  - `GET /api/audit/{id}/evidence`  -> `EvidenceCollection` (Module 4, Page 6)
  - `GET /api/audit/{id}/report`    -> `UnifiedReport` (Modules 5 & 6, Page 7)
"""
from __future__ import annotations

from uuid import UUID

from backend.compat import APIRouter, HTTPException
from backend.dependencies import get_job_manager
from contracts.core_schemas import (
    CoverageAuditResult,
    EvidenceCollection,
    RetrievalAuditResult,
    TechnicalSEOResult,
    UnifiedReport,
)

router = APIRouter(tags=["Audit Results"])


def _get_required_result(id_str: str, key: str):
    try:
        job_id = UUID(str(id_str))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid job_id UUID: {id_str}") from exc

    jm = get_job_manager()
    if jm.get_audit_response(job_id) is None:
        raise HTTPException(status_code=404, detail=f"Audit job {id_str} not found")
    res = jm.get_result(job_id, key)
    if res is None:
        raise HTTPException(
            status_code=404,
            detail=f"Result '{key}' not available for audit job {id_str}",
        )
    return res


@router.get("/audit/{id}/technical")
def get_technical_seo_result(id: str) -> TechnicalSEOResult:
    """Retrieve Module 1 `TechnicalSEOResult` for `job_id`."""
    return _get_required_result(id, "technical_seo")


@router.get("/audit/{id}/retrieval")
def get_retrieval_audit_result(id: str) -> RetrievalAuditResult:
    """Retrieve Module 2 `RetrievalAuditResult` for `job_id`."""
    return _get_required_result(id, "retrieval")


@router.get("/audit/{id}/coverage")
def get_coverage_audit_result(id: str) -> CoverageAuditResult:
    """Retrieve Module 3 `CoverageAuditResult` for `job_id`."""
    return _get_required_result(id, "coverage")


@router.get("/audit/{id}/evidence")
def get_evidence_collection_result(id: str) -> EvidenceCollection:
    """Retrieve Module 4 `EvidenceCollection` for `job_id`."""
    return _get_required_result(id, "evidence")


@router.get("/audit/{id}/report")
def get_unified_report_result(id: str) -> UnifiedReport:
    """Retrieve Module 6 `UnifiedReport` for `job_id`."""
    return _get_required_result(id, "report")

