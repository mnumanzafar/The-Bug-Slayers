"""
Report Generation & Multi-Format Export Service (`backend/services/report_generator.py`).
Wraps Module 5 (`RecommendationEngine`) and Module 6 (`UnifiedReportBuilder` & Exporters).
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple
from uuid import UUID

from contracts.common import ConformalInterval
from contracts.core_schemas import (
    AuthenticityV1Result,
    CoverageAuditResult,
    EvidenceCollection,
    RecommendationItem,
    RetrievalAuditResult,
    Roadmap306090,
    TechnicalSEOResult,
    UnifiedReport,
)
from core.recommendations import RecommendationEngine
from core.reporting import (
    UnifiedReportBuilder,
    export_report_to_csv,
    export_report_to_json,
    export_report_to_pdf_bytes,
)


class ReportGeneratorService:
    """
    Service layer wrapper for building `UnifiedReport` (including v1 & v2 scores,
    30-60-90 roadmap, conformal intervals, and before/after deltas) and exporting
    to PDF, JSON, and CSV.
    """

    def __init__(self) -> None:
        self.recommendation_engine = RecommendationEngine()
        self.report_builder = UnifiedReportBuilder()

    def build_recommendations_and_report(
        self,
        job_id: UUID,
        target_url: str,
        topic: str,
        technical_result: TechnicalSEOResult,
        retrieval_result: RetrievalAuditResult,
        coverage_result: CoverageAuditResult,
        evidence_collection: Optional[EvidenceCollection] = None,
        authenticity_v1_result: Optional[AuthenticityV1Result] = None,
        site_health_score: Optional[float] = None,
        ai_visibility_som: Optional[float] = None,
        content_authenticity_score: Optional[float] = None,
        brand_truth_score: Optional[float] = None,
        conformal_interval: Optional[ConformalInterval] = None,
        previous_report: Optional[UnifiedReport] = None,
        extra_recommendations: Optional[Sequence[RecommendationItem]] = None,
        owner_id: str = "local_user",
    ) -> Tuple[List[RecommendationItem], Roadmap306090, UnifiedReport]:
        """
        Synthesize ranked recommendations, 30-60-90 roadmap, and complete `UnifiedReport`.
        """
        recommendations, roadmap = self.recommendation_engine.generate_recommendations(
            job_id=job_id,
            technical_result=technical_result,
            retrieval_result=retrieval_result,
            coverage_result=coverage_result,
            evidence_collection=evidence_collection,
            authenticity_v1_result=authenticity_v1_result,
            extra_recommendations=extra_recommendations,
        )

        report = self.report_builder.build_report(
            job_id=job_id,
            target_url=target_url,
            topic=topic,
            technical_seo_score=technical_result.technical_seo_score,
            geo_retrieval_score=retrieval_result.geo_score,
            content_coverage_score=coverage_result.coverage_score,
            recommendations=recommendations,
            roadmap_30_60_90=roadmap,
            site_health_score=site_health_score,
            ai_visibility_som=ai_visibility_som,
            content_authenticity_score=content_authenticity_score,
            brand_truth_score=brand_truth_score,
            conformal_interval=conformal_interval or retrieval_result.conformal_interval,
            previous_report=previous_report,
            owner_id=owner_id,
        )
        return recommendations, roadmap, report

    @staticmethod
    def export_json(report: UnifiedReport) -> str:
        return export_report_to_json(report, indent=2)

    @staticmethod
    def export_csv(report: UnifiedReport) -> str:
        return export_report_to_csv(report)

    @staticmethod
    def export_pdf(report: UnifiedReport) -> bytes:
        return export_report_to_pdf_bytes(report)

