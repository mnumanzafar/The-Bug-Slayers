"""
Module 6 (B-06, V-57, V-58): Unified Visibility Scorer (v1 & v2), Before/After Historical
Comparator, and Shareable Audit Summary Builder.
Implements:
  - Unified Score v1 (Technical SEO + GEO Retrieval + Content Coverage)
  - Unified Visibility Score v2 with automatic weight renormalization over available
    components (methodology.md §14)
  - Before/After historical audit delta calculation
  - Complete `UnifiedReport` assembly
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
from uuid import UUID

import numpy as np

from contracts.common import ConformalInterval
from contracts.core_schemas import (
    BeforeAfterComparison,
    RecommendationItem,
    Roadmap306090,
    ScoreComparisonDelta,
    UnifiedReport,
)
from core.ml_scorer.calibration_conformal import SplitConformalPredictor

DEFAULT_V2_COMPONENT_WEIGHTS: Dict[str, float] = {
    "site_health": 0.20,
    "geo_retrieval": 0.20,
    "content_coverage": 0.15,
    "ai_visibility_som": 0.20,
    "content_authenticity": 0.15,
    "brand_truth": 0.10,
}


def compute_unified_score_v1(
    technical_seo_score: float,
    geo_retrieval_score: float,
    content_coverage_score: float,
    weights: Optional[Tuple[float, float, float]] = None,
) -> float:
    """
    Compute v1 Unified Score in [0.0, 100.0] combining Technical SEO (default 0.25),
    GEO Retrieval Readiness (default 0.40), and Content Coverage (default 0.35).
    """
    w_tech, w_geo, w_cov = weights if weights is not None else (0.25, 0.40, 0.35)
    w_sum = max(1e-6, float(w_tech + w_geo + w_cov))
    t_val = float(np.clip(technical_seo_score, 0.0, 100.0))
    g_val = float(np.clip(geo_retrieval_score, 0.0, 100.0))
    c_val = float(np.clip(content_coverage_score, 0.0, 100.0))
    raw = (w_tech * t_val + w_geo * g_val + w_cov * c_val) / w_sum
    return round(float(np.clip(raw, 0.0, 100.0)), 2)


def compute_unified_score_v2(
    site_health_score: Optional[float],
    geo_retrieval_score: Optional[float],
    content_coverage_score: Optional[float],
    ai_visibility_som: Optional[float] = None,
    content_authenticity_score: Optional[float] = None,
    brand_truth_score: Optional[float] = None,
    custom_weights: Optional[Dict[str, float]] = None,
) -> Tuple[float, List[str], List[str]]:
    """
    Compute Unified Visibility Score v2 (methodology.md §14):
      Unified_v2 = (sum_m w_m * S_m) / (sum_{m in available} w_m)
    Components that are `None` (e.g., no LLM API keys -> no Observed AI Visibility)
    are excluded and the remaining weights are renormalized.
    Returns `(unified_score_v2, included_components, excluded_components)`.
    """
    weights = dict(DEFAULT_V2_COMPONENT_WEIGHTS)
    if custom_weights:
        weights.update(custom_weights)

    component_values: Dict[str, Optional[float]] = {
        "site_health": site_health_score,
        "geo_retrieval": geo_retrieval_score,
        "content_coverage": content_coverage_score,
        "ai_visibility_som": ai_visibility_som,
        "content_authenticity": content_authenticity_score,
        "brand_truth": brand_truth_score,
    }

    included: List[str] = []
    excluded: List[str] = []
    weighted_sum = 0.0
    available_weight_sum = 0.0

    for comp_name, val in component_values.items():
        w = float(weights.get(comp_name, 0.0))
        if val is not None and w > 0.0:
            clamped = float(np.clip(val, 0.0, 100.0))
            weighted_sum += w * clamped
            available_weight_sum += w
            included.append(comp_name)
        else:
            excluded.append(comp_name)

    if available_weight_sum <= 1e-6:
        return 0.0, included, excluded

    score_v2 = round(float(np.clip(weighted_sum / available_weight_sum, 0.0, 100.0)), 2)
    return score_v2, included, excluded


def build_before_after_comparison(
    previous_report: UnifiedReport,
    current_technical: float,
    current_geo: float,
    current_coverage: float,
    current_unified_v1: float,
    current_unified_v2: Optional[float] = None,
) -> BeforeAfterComparison:
    """
    Compare current audit headline scores against a previous `UnifiedReport` for the same URL.
    """
    pairs = [
        ("Technical SEO Score", previous_report.technical_seo_score, current_technical),
        ("GEO Retrieval Score", previous_report.geo_retrieval_score, current_geo),
        ("Content Coverage Score", previous_report.content_coverage_score, current_coverage),
        ("Unified Score (v1)", previous_report.unified_score, current_unified_v1),
    ]
    if previous_report.unified_score_v2 is not None and current_unified_v2 is not None:
        pairs.append(
            ("Unified Visibility Score (v2)", previous_report.unified_score_v2, current_unified_v2)
        )

    deltas: List[ScoreComparisonDelta] = []
    for name, before_v, after_v in pairs:
        diff = round(float(after_v - before_v), 2)
        deltas.append(
            ScoreComparisonDelta(
                metric_name=name,
                before_value=round(float(before_v), 2),
                after_value=round(float(after_v), 2),
                delta=diff,
                improved=bool(diff > 0.0),
            )
        )

    return BeforeAfterComparison(
        previous_job_id=previous_report.job_id,
        previous_audit_date=previous_report.created_at,
        deltas=deltas,
    )


def format_shareable_summary(
    target_url: str,
    topic: str,
    unified_v1: float,
    unified_v2: Optional[float],
    tech_score: float,
    geo_score: float,
    coverage_score: float,
    conformal_interval: Optional[ConformalInterval],
    recommendations: Sequence[RecommendationItem],
) -> str:
    """
    Build a concise, copy-ready Markdown summary for Page 7 'Shareable Audit Summary'.
    """
    ci_str = (
        f" (±{conformal_interval.half_width:.1f} at {int(conformal_interval.coverage_target * 100)}% CI)"
        if conformal_interval is not None
        else ""
    )
    v2_str = f"{unified_v2:.1f}/100{ci_str}" if unified_v2 is not None else f"{unified_v1:.1f}/100{ci_str}"
    top_recs = list(recommendations)[:3]
    rec_lines = [
        f"{idx}. [{r.priority.value}] {r.title} (Est. Impact: +{r.estimated_impact:.1f} pts, Label: {r.evidence_label.value})"
        for idx, r in enumerate(top_recs, start=1)
    ]
    rec_block = "\n".join(rec_lines) if rec_lines else "No critical issues detected."

    return (
        f"=== The Bug Slayers (v2.1) SEO & GEO Audit Summary ===\n"
        f"Target URL: {target_url}\n"
        f"Topic: {topic}\n"
        f"Unified Visibility Score: {v2_str} (v1 Core: {unified_v1:.1f}/100)\n"
        f"Core Breakdown: Technical SEO {tech_score:.1f} | GEO Retrieval {geo_score:.1f} | Content Coverage {coverage_score:.1f}\n"
        f"Top Priority Actions:\n{rec_block}"
    )


class UnifiedReportBuilder:
    """
    Assembles a complete `UnifiedReport` contract (`B-06`, `V-57`, `V-58`).
    """

    def build_report(
        self,
        job_id: UUID,
        target_url: str,
        topic: str,
        technical_seo_score: float,
        geo_retrieval_score: float,
        content_coverage_score: float,
        recommendations: Sequence[RecommendationItem],
        roadmap_30_60_90: Roadmap306090,
        site_health_score: Optional[float] = None,
        ai_visibility_som: Optional[float] = None,
        content_authenticity_score: Optional[float] = None,
        brand_truth_score: Optional[float] = None,
        conformal_interval: Optional[ConformalInterval] = None,
        previous_report: Optional[UnifiedReport] = None,
        owner_id: str = "local_user",
    ) -> UnifiedReport:
        u_v1 = compute_unified_score_v1(
            technical_seo_score=technical_seo_score,
            geo_retrieval_score=geo_retrieval_score,
            content_coverage_score=content_coverage_score,
        )
        effective_site_health = (
            site_health_score if site_health_score is not None else technical_seo_score
        )
        u_v2, inc_v2, exc_v2 = compute_unified_score_v2(
            site_health_score=effective_site_health,
            geo_retrieval_score=geo_retrieval_score,
            content_coverage_score=content_coverage_score,
            ai_visibility_som=ai_visibility_som,
            content_authenticity_score=content_authenticity_score,
            brand_truth_score=brand_truth_score,
        )

        if conformal_interval is None:
            predictor = SplitConformalPredictor(coverage_target=0.90)
            conformal_interval = predictor.build_interval(
                point_estimate_0_100=u_v2,
                fallback_std_0_100=float(
                    np.std([technical_seo_score, geo_retrieval_score, content_coverage_score])
                ),
            )

        before_after = (
            build_before_after_comparison(
                previous_report=previous_report,
                current_technical=technical_seo_score,
                current_geo=geo_retrieval_score,
                current_coverage=content_coverage_score,
                current_unified_v1=u_v1,
                current_unified_v2=u_v2,
            )
            if previous_report is not None
            else None
        )

        rec_list = list(recommendations)
        headroom = max(0.0, 100.0 - u_v2)
        raw_imp_sum = sum(r.estimated_impact * 0.35 for r in rec_list[:8])
        total_est_imp = round(float(min(headroom, raw_imp_sum)), 2)

        summary_text = format_shareable_summary(
            target_url=target_url,
            topic=topic,
            unified_v1=u_v1,
            unified_v2=u_v2,
            tech_score=technical_seo_score,
            geo_score=geo_retrieval_score,
            coverage_score=content_coverage_score,
            conformal_interval=conformal_interval,
            recommendations=rec_list,
        )

        return UnifiedReport(
            job_id=job_id,
            target_url=target_url,
            topic=topic,
            technical_seo_score=round(float(technical_seo_score), 2),
            geo_retrieval_score=round(float(geo_retrieval_score), 2),
            content_coverage_score=round(float(content_coverage_score), 2),
            unified_score=u_v1,
            unified_score_v2=u_v2,
            conformal_interval=conformal_interval,
            included_v2_components=inc_v2,
            excluded_v2_components=exc_v2,
            recommendations=rec_list,
            roadmap_30_60_90=roadmap_30_60_90,
            total_estimated_improvement=total_est_imp,
            before_after=before_after,
            shareable_summary_text=summary_text,
            owner_id=owner_id,
        )

