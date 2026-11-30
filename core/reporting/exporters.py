"""
Module 6 (B-06): Multi-Format Audit Report Exporters (PDF, JSON, CSV).
"""
from __future__ import annotations

import csv
import io
from typing import List, Optional

from contracts.core_schemas import UnifiedReport

try:
    from reportlab.lib.pagesizes import letter  # type: ignore[import-untyped]
    from reportlab.pdfgen import canvas  # type: ignore[import-untyped]

    HAS_REPORTLAB = True
except Exception:
    HAS_REPORTLAB = False


def export_report_to_json(report: UnifiedReport, indent: int = 2) -> str:
    """Serialize `UnifiedReport` to formatted JSON string."""
    return report.model_dump_json(indent=indent)


def export_report_to_csv(report: UnifiedReport) -> str:
    """
    Export the prioritized `RecommendationItem` table and headline metrics of a `UnifiedReport`
    to RFC 4180 CSV text.
    """
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "rank",
            "priority",
            "priority_score",
            "roadmap_bucket",
            "source_module",
            "gap_type",
            "evidence_label",
            "estimated_effort",
            "estimated_impact",
            "title",
            "description",
        ]
    )
    for idx, rec in enumerate(report.recommendations, start=1):
        writer.writerow(
            [
                idx,
                rec.priority.value,
                f"{rec.priority_score:.4f}",
                rec.roadmap_bucket,
                rec.source_module,
                rec.gap_type.value if rec.gap_type else "",
                rec.evidence_label.value,
                rec.estimated_effort,
                f"{rec.estimated_impact:.2f}",
                rec.title,
                rec.description,
            ]
        )
    return buf.getvalue()


def _escape_pdf_text(text: str) -> str:
    """Escape parentheses and backslashes for PDF content stream literals."""
    ascii_clean = text.encode("ascii", errors="replace").decode("ascii")
    return (
        ascii_clean.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )


def _build_standards_compliant_pdf_bytes(lines: List[str]) -> bytes:
    """
    Build a standards-compliant single-page PDF 1.4 binary document with Helvetica font
    and exact byte-offset xref table.
    """
    stream_cmds: List[str] = ["BT", "/F1 10 Tf", "50 750 Td", "14 TL"]
    for idx, line in enumerate(lines[:48]):
        escaped = _escape_pdf_text(line[:105])
        if idx == 0:
            stream_cmds.append(f"({escaped}) Tj")
        else:
            stream_cmds.append(f"T* ({escaped}) Tj")
    stream_cmds.append("ET")
    content_stream = "\n".join(stream_cmds).encode("latin-1")

    objects: List[bytes] = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(content_stream)} >>\nstream\n".encode("latin-1")
            + content_stream
            + b"\nendstream\nendobj\n"
        ),
    ]

    header = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    body_parts: List[bytes] = [header]
    offsets: List[int] = []
    current_offset = len(header)

    for obj_bytes in objects:
        offsets.append(current_offset)
        body_parts.append(obj_bytes)
        current_offset += len(obj_bytes)

    xref_offset = current_offset
    xref_lines = [f"xref\n0 {len(objects) + 1}\n", "0000000000 65535 f \n"]
    for off in offsets:
        xref_lines.append(f"{off:010d} 00000 n \n")
    trailer = (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    )
    body_parts.append("".join(xref_lines).encode("latin-1"))
    body_parts.append(trailer.encode("latin-1"))
    return b"".join(body_parts)


def export_report_to_pdf_bytes(
    report: UnifiedReport,
    title_override: Optional[str] = None,
) -> bytes:
    """
    Generate a downloadable PDF binary document for `report` using ReportLab (if installed)
    or the built-in standards-compliant PDF 1.4 generator.
    """
    header_title = title_override or "The Bug Slayers (v2.1) - Unified SEO & GEO Audit Report"
    ci_note = (
        f" (+/- {report.conformal_interval.half_width:.1f} at {int(report.conformal_interval.coverage_target * 100)}% CI)"
        if report.conformal_interval is not None
        else ""
    )
    v2_str = (
        f"{report.unified_score_v2:.1f}/100{ci_note}"
        if report.unified_score_v2 is not None
        else f"{report.unified_score:.1f}/100{ci_note}"
    )

    lines: List[str] = [
        header_title,
        "=" * 78,
        f"Target URL: {report.target_url}",
        f"Topic: {report.topic}",
        f"Unified Visibility Score (v2): {v2_str}",
        f"Core v1 Score: {report.unified_score:.1f}/100 | Tech SEO: {report.technical_seo_score:.1f} | GEO: {report.geo_retrieval_score:.1f} | Coverage: {report.content_coverage_score:.1f}",
        f"Included v2 Components: {', '.join(report.included_v2_components)}",
        "-" * 78,
        "Top Prioritized Action Plan (with v2.1 Evidence Labels):",
    ]
    for idx, rec in enumerate(report.recommendations[:15], start=1):
        lines.append(
            f"{idx}. [{rec.priority.value} | {rec.roadmap_bucket} | {rec.evidence_label.value}] "
            f"{rec.title} (Priority: {rec.priority_score:.3f})"
        )
        lines.append(f"   Action: {rec.description[:95]}")

    if HAS_REPORTLAB:
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        c.setFont("Helvetica", 10)
        y = 750
        for line in lines:
            c.drawString(45, y, line[:105])
            y -= 14
            if y < 50:
                c.showPage()
                c.setFont("Helvetica", 10)
                y = 750
        c.save()
        return buf.getvalue()

    return _build_standards_compliant_pdf_bytes(lines)

