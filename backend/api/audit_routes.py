"""
Audit Lifecycle & Live Event Stream Endpoints (`architecture.md` §5.2 & §9.5):
  - `POST /api/audit`            -> Start a full SEO/AEO/GEO audit job
  - `GET /api/audit/{id}`        -> Retrieve `AuditResponse` summary
  - `GET /api/audit/{id}/status` -> Retrieve real-time `AuditStatusResponse`
  - `POST /api/audit/{id}/cancel`-> Cancel an in-progress audit job (`architecture.md` §9.5)
  - `GET /api/jobs/{id}/events`  -> Server-Sent Events (SSE) stream of `OrchestratorNodeEvent`
"""
from __future__ import annotations

from typing import Dict
from uuid import UUID

from backend.compat import APIRouter, HTTPException, StreamingResponse
from backend.dependencies import get_job_manager, get_orchestrator
from contracts.core_schemas import (
    AuditRequest,
    AuditResponse,
    AuditStatusResponse,
)

router = APIRouter(tags=["Audit Lifecycle"])


def _parse_job_uuid(id_str: str) -> UUID:
    try:
        return UUID(str(id_str))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid job_id UUID: {id_str}") from exc


@router.post("/audit")
def create_and_run_audit(payload: AuditRequest) -> AuditResponse:
    """
    Create a new audit job and execute the `AuditOrchestrator` state-machine.
    Returns the updated `AuditResponse` with headline scores.
    """
    jm = get_job_manager()
    orchestrator = get_orchestrator()
    job_resp = jm.create_job(payload)
    orchestrator.run_audit(job_resp.job_id)
    updated = jm.get_audit_response(job_resp.job_id)
    return updated or job_resp


@router.get("/audit/{id}")
def get_audit_summary(id: str) -> AuditResponse:
    """Get `AuditResponse` summary for `job_id`."""
    job_id = _parse_job_uuid(id)
    jm = get_job_manager()
    resp = jm.get_audit_response(job_id)
    if resp is None:
        raise HTTPException(status_code=404, detail=f"Audit job {id} not found")
    return resp


@router.get("/audit/{id}/status")
def get_audit_status(id: str) -> AuditStatusResponse:
    """Get real-time `AuditStatusResponse` including node trace events."""
    job_id = _parse_job_uuid(id)
    jm = get_job_manager()
    st = jm.get_status_response(job_id)
    if st is None:
        raise HTTPException(status_code=404, detail=f"Audit job {id} not found")
    return st


@router.post("/audit/{id}/cancel")
def cancel_audit_job(id: str) -> Dict[str, object]:
    """Cancel an audit job cleanly (`architecture.md` §9.3 & §9.5)."""
    job_id = _parse_job_uuid(id)
    jm = get_job_manager()
    ok = jm.cancel_job(job_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Audit job {id} not found")
    return {
        "job_id": str(job_id),
        "status": "CANCELLED",
        "cancelled": True,
    }


@router.get("/jobs/{id}/events")
def stream_job_events_sse(id: str) -> StreamingResponse:
    """
    Server-Sent Events (SSE) stream of `OrchestratorNodeEvent` traces for Page 2 Live Stepper.
    """
    job_id = _parse_job_uuid(id)
    jm = get_job_manager()
    if jm.get_status_response(job_id) is None:
        raise HTTPException(status_code=404, detail=f"Audit job {id} not found")
    sse_lines = jm.format_sse_events(job_id)
    return StreamingResponse(
        iter(sse_lines),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )

