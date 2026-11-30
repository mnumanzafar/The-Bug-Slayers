"""
Module 5 (B-05, V-57, V-58): Recommendation Engine & 30-60-90 Day Roadmap Planner.
Synthesizes findings across Technical SEO (M1), GEO Retrieval & ML Scorer (M2/Engine 5),
Content Coverage & RAG Evidence (M3/M4), and Content Authenticity (M10) into ranked
`RecommendationItem` records and a structured `Roadmap306090`.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
from uuid import UUID

import numpy as np

from contracts.common import CheckStatus, EvidenceLabel, GapType
from contracts.core_schemas import (
    AuthenticityV1Result,
    CoverageAuditResult,
    EvidenceCollection,
    GapEvidenceCard,
    RecommendationItem,
    RetrievalAuditResult,
    Roadmap306090,
    TechnicalSEOResult,
)
from core.recommendations.priority_scorer import (
    GAP_TYPE_DEFAULT_EFFORT,
    GAP_TYPE_DEFAULT_SEVERITY,
    assign_roadmap_bucket,
    compute_priority_score,
    map_priority_score_to_level,
)


class RecommendationEngine:
    """
    Consolidates multi-module audit findings into a prioritized action plan (`B-05`)
    and 30-60-90 day implementation roadmap (`V-57`) with mandatory evidence labels (`V-58`).
    """

    def generate_recommendations(
        self,
        job_id: UUID,
        technical_result: Optional[TechnicalSEOResult] = None,
        retrieval_result: Optional[RetrievalAuditResult] = None,
        coverage_result: Optional[CoverageAuditResult] = None,
        evidence_collection: Optional[EvidenceCollection] = None,
        authenticity_v1_result: Optional[AuthenticityV1Result] = None,
        extra_recommendations: Optional[Sequence[RecommendationItem]] = None,
    ) -> Tuple[List[RecommendationItem], Roadmap306090]:
        """
        Generate all `RecommendationItem` objects sorted by `priority_score` descending
        and bucket them into `Roadmap306090`.
        """
        items: List[RecommendationItem] = []

        # 1. Module 1 Technical SEO / AEO / GEO Checks (EvidenceLabel.RULE)
        if technical_result is not None:
            for chk in technical_result.checks:
                if chk.status == CheckStatus.PASS:
                    continue
                is_fail = chk.status == CheckStatus.FAIL
                sev = min(1.0, (0.85 if is_fail else 0.50) * min(1.2, chk.severity_weight / 2.0))
                effort = 2 if chk.category in {"SEO", "AEO", "GEO"} else 3
                p_score = compute_priority_score(
                    gap_severity=sev,
                    question_relevance=0.90,
                    evidence_strength=0.80,
                    estimated_effort=effort,
                )
                bucket = assign_roadmap_bucket("M1_TECHNICAL", None, effort)
                items.append(
                    RecommendationItem(
                        job_id=job_id,
                        title=f"[{chk.category}] Fix {chk.name}",
                        description=chk.fix_recommendation or chk.value_summary,
                        priority=map_priority_score_to_level(p_score),
                        priority_score=p_score,
                        gap_severity=round(sev, 4),
                        question_relevance=0.90,
                        evidence_strength=0.80,
                        estimated_effort=effort,
                        estimated_impact=round(min(25.0, p_score * 45.0), 2),
                        source_module="M1_TECHNICAL",
                        gap_type=None,
                        roadmap_bucket=bucket,
                        evidence_label=EvidenceLabel.RULE,
                    )
                )

        # 2. Module 3 & Module 4 Semantic Coverage Gaps + RAG Evidence (EvidenceLabel.SIMULATED)
        if coverage_result is not None:
            sq_weights: Dict[UUID, float] = {
                sq.sub_question_id: float(sq.importance_weight)
                for sq in coverage_result.sub_questions
            }
            card_by_sq: Dict[UUID, GapEvidenceCard] = {}
            if evidence_collection is not None:
                for card in evidence_collection.cards:
                    card_by_sq[card.sub_question_id] = card

            for gap in coverage_result.gaps:
                q_rel = sq_weights.get(gap.sub_question_id, 0.85)
                base_sev = GAP_TYPE_DEFAULT_SEVERITY.get(gap.gap_type, 0.70)
                score_deficit = max(0.20, gap.best_competitor_score - gap.target_score)
                if gap.is_gold_opportunity or gap.gap_type == GapType.GOLD:
                    s_gap = 1.0
                else:
                    s_gap = float(np.clip(0.65 * base_sev + 0.35 * score_deficit, 0.25, 1.0))

                card = card_by_sq.get(gap.sub_question_id)
                ev_ids: List[UUID] = []
                if card is not None and card.passages:
                    ev_ids = [p.evidence_id for p in card.passages]
                    top_p = card.passages[0]
                    e_str = float(
                        np.clip(0.55 * top_p.similarity_score + 0.45 * top_p.faithfulness_score, 0.0, 1.0)
                    )
                    desc = card.recommendation_summary
                else:
                    # Gold Opportunities or gaps without competitor passages get E_strength = 0.0
                    # (protected by the 0.5 + 0.5 * E_strength boost!)
                    e_str = 0.0
                    desc = card.recommendation_summary if card is not None else gap.recommended_action

                effort = GAP_TYPE_DEFAULT_EFFORT.get(gap.gap_type, 3)
                p_score = compute_priority_score(
                    gap_severity=s_gap,
                    question_relevance=q_rel,
                    evidence_strength=e_str,
                    estimated_effort=effort,
                )
                bucket = assign_roadmap_bucket("M3_COVERAGE", gap.gap_type, effort)
                title_prefix = (
                    "Gold Opportunity"
                    if gap.gap_type == GapType.GOLD
                    else f"{gap.gap_type.value} Gap"
                )
                items.append(
                    RecommendationItem(
                        job_id=job_id,
                        title=f"[{title_prefix}] Address: {gap.sub_question_text[:85]}",
                        description=desc,
                        priority=map_priority_score_to_level(p_score),
                        priority_score=p_score,
                        gap_severity=round(s_gap, 4),
                        question_relevance=round(q_rel, 4),
                        evidence_strength=round(e_str, 4),
                        estimated_effort=effort,
                        estimated_impact=round(min(30.0, p_score * 55.0), 2),
                        source_module="M3_M4_COVERAGE_RAG",
                        gap_type=gap.gap_type,
                        evidence_ids=ev_ids,
                        roadmap_bucket=bucket,
                        evidence_label=EvidenceLabel.SIMULATED,
                    )
                )

        # 3. Module 2 / Engine 5 Weak Chunk Fixes
        if retrieval_result is not None:
            for fix in retrieval_result.fix_suggestions:
                s_gap = float(np.clip(1.0 - fix.retrieval_frequency, 0.30, 1.0))
                e_str = float(np.clip(1.0 - fix.chunk_score, 0.25, 0.90))
                effort = 2
                p_score = compute_priority_score(
                    gap_severity=s_gap,
                    question_relevance=0.80,
                    evidence_strength=e_str,
                    estimated_effort=effort,
                )
                bucket = assign_roadmap_bucket("M2_RETRIEVAL", None, effort)
                items.append(
                    RecommendationItem(
                        job_id=job_id,
                        title=f"[Chunk Rewrite] Optimize '{fix.heading[:60]}' ({fix.weak_feature})",
                        description=fix.recommendation,
                        priority=map_priority_score_to_level(p_score),
                        priority_score=p_score,
                        gap_severity=round(s_gap, 4),
                        question_relevance=0.80,
                        evidence_strength=round(e_str, 4),
                        estimated_effort=effort,
                        estimated_impact=round(min(20.0, p_score * 40.0), 2),
                        source_module="M2_RETRIEVAL",
                        gap_type=None,
                        affected_chunk_ids=[fix.chunk_id],
                        roadmap_bucket=bucket,
                        evidence_label=fix.evidence_label,
                    )
                )

        # 4. Module 10 Content Authenticity & E-E-A-T v1 Fixes (EvidenceLabel.RULE)
        if authenticity_v1_result is not None:
            if not authenticity_v1_result.author_detected:
                p_score = compute_priority_score(0.75, 0.85, 0.70, 2)
                items.append(
                    RecommendationItem(
                        job_id=job_id,
                        title="[E-E-A-T] Add Explicit Author Byline & Schema.org Person Markup",
                        description=(
                            "No human author byline or Schema.org Person markup was detected. "
                            "Add a visible author attribution and JSON-LD author credentials."
                        ),
                        priority=map_priority_score_to_level(p_score),
                        priority_score=p_score,
                        gap_severity=0.75,
                        question_relevance=0.85,
                        evidence_strength=0.70,
                        estimated_effort=2,
                        estimated_impact=10.5,
                        source_module="M10_AUTHENTICITY",
                        roadmap_bucket="days_30_60",
                        evidence_label=EvidenceLabel.RULE,
                    )
                )
            if authenticity_v1_result.credible_citations_count < 2:
                p_score = compute_priority_score(0.80, 0.85, 0.75, 3)
                items.append(
                    RecommendationItem(
                        job_id=job_id,
                        title="[E-E-A-T] Add Primary & Peer-Reviewed Citations (.gov, .edu, DOI)",
                        description=(
                            f"Only {authenticity_v1_result.credible_citations_count} credible authority "
                            "citations found. Cite at least 3–4 primary benchmarks, standards bodies, "
                            "or peer-reviewed sources."
                        ),
                        priority=map_priority_score_to_level(p_score),
                        priority_score=p_score,
                        gap_severity=0.80,
                        question_relevance=0.85,
                        evidence_strength=0.75,
                        estimated_effort=3,
                        estimated_impact=12.0,
                        source_module="M10_AUTHENTICITY",
                        roadmap_bucket="days_30_60",
                        evidence_label=EvidenceLabel.RULE,
                    )
                )

        if extra_recommendations:
            items.extend(extra_recommendations)

        # Sort deterministically by priority_score descending, then estimated_impact descending
        items.sort(
            key=lambda r: (
                -r.priority_score,
                -r.estimated_impact,
                r.title,
            )
        )

        roadmap = Roadmap306090(
            days_0_30_critical_tech=[r for r in items if r.roadmap_bucket == "days_0_30"],
            days_30_60_onpage_quick_wins=[r for r in items if r.roadmap_bucket == "days_30_60"],
            days_60_90_content_and_links=[r for r in items if r.roadmap_bucket == "days_60_90"],
        )
        return items, roadmap
