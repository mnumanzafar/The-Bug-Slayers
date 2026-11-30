"""
Multi-Format Report Export Endpoints (`architecture.md` §5.2):
  - `GET /api/audit/{id}/export/pdf`  -> Downloadable PDF report (`application/pdf`)
  - `GET /api/audit/{id}/export/json` -> Downloadable JSON report (`application/json`)
  - `GET /api/audit/{id}/export/csv`  -> Downloadable CSV action table (`text/csv`)
"""
from __future__ import annotations

from uuid import UUID

from backend.compat import APIRouter, HTTPException, Response
from backend.dependencies import get_job_manager, get_report_generator
from contracts.core_schemas import UnifiedReport

router = APIRouter(tags=["Exports"])


def _fetch_report_for_export(id_str: str) -> UnifiedReport:
    try:
        job_id = UUID(str(id_str))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid job_id UUID: {id_str}") from exc

    jm = get_job_manager()
    rep = jm.get_result(job_id, "report")
    if rep is None:
        raise HTTPException(status_code=404, detail=f"Report for audit {id_str} not found")
    return rep


@router.get("/audit/{id}/export/pdf")
def export_audit_pdf(id: str) -> Response:
    """Export `UnifiedReport` as a standards-compliant PDF binary."""
    rep = _fetch_report_for_export(id)
    rg = get_report_generator()
    pdf_bytes = rg.export_pdf(rep)
    return Response(
        content=pdf_bytes,
        status_code=200,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="audit_{id}.pdf"',
        },
    )


@router.get("/audit/{id}/export/json")
def export_audit_json(id: str) -> Response:
    """Export `UnifiedReport` as formatted JSON."""
    rep = _fetch_report_for_export(id)
    rg = get_report_generator()
    json_str = rg.export_json(rep)
    return Response(
        content=json_str.encode("utf-8"),
        status_code=200,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="audit_{id}.json"',
        },
    )


@router.get("/audit/{id}/export/csv")
def export_audit_csv(id: str) -> Response:
    """Export `UnifiedReport` recommendations as RFC 4180 CSV."""
    rep = _fetch_report_for_export(id)
    rg = get_report_generator()
    csv_str = rg.export_csv(rep)
    return Response(
        content=csv_str.encode("utf-8"),
        status_code=200,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="audit_{id}.csv"',
        },
    )

