"""
Unit tests for Phase 13 — Module 5 & Module 6 (B-05, B-06, V-57, V-58, V-67):
Recommendation Engine, Priority Formula, 30-60-90 Day Roadmap, Unified Score v1/v2
with Weight Renormalization, Before/After Comparison, PDF/JSON/CSV Exporters & Role Packs.
"""
from __future__ import annotations

import json
from uuid import uuid4

from contracts.common import (
    CheckStatus,
    EvidenceLabel,
    GapType,
    PriorityLevel,
    QueryIntent,
    RetrievalMethod,
)
from contracts.core_schemas import (
    AuthenticityV1Result,
    ChunkFixSuggestion,
    CoverageAuditResult,
    EvidenceCollection,
    EvidencePassage,
    GapEvidenceCard,
    GapItem,
    LlmsTxtGrade,
    RetrievalAuditResult,
    SubQuestion,
    TechnicalCheckItem,
    TechnicalSEOResult,
)
from core.recommendations import RecommendationEngine, compute_priority_score
from core.reporting import (
    UnifiedReportBuilder,
    compute_unified_score_v1,
    compute_unified_score_v2,
    export_report_to_csv,
    export_report_to_json,
    export_report_to_pdf_bytes,
    generate_role_based_packs,
)


def test_priority_formula_v21_evidence_boost_never_zeros_gold_opportunities() -> None:
    """
    Verify exact v2.1 Priority formula:
      Priority = S_gap * I_question * (0.5 + 0.5 * E_strength) / C_effort
    Even when E_strength == 0.0 (Gold Opportunity or technical check), the (0.5 + 0.5 * 0)
    multiplier yields 0.5 instead of 0.0.
    """
    p_gold = compute_priority_score(
        gap_severity=1.0,
        question_relevance=1.0,
        evidence_strength=0.0,
        estimated_effort=2,
    )
    assert abs(p_gold - 0.25) < 1e-4

    p_with_ev = compute_priority_score(
        gap_severity=1.0,
        question_relevance=1.0,
        evidence_strength=1.0,
        estimated_effort=2,
    )
    assert abs(p_with_ev - 0.50) < 1e-4


def test_recommendation_engine_and_30_60_90_roadmap_bucketing() -> None:
    """
    Verify RecommendationEngine synthesizes M1, M2, M3/M4, and M10 findings with mandatory
    EvidenceLabels and populates all 3 buckets of Roadmap306090.
    """
    job_id = uuid4()
    page_id = uuid4()

    tech_res = TechnicalSEOResult(
        job_id=job_id,
        page_id=page_id,
        url="https://target.example.com/guide",
        technical_seo_score=68.0,
        passed_checks=15,
        total_checks=20,
        checks=[
            TechnicalCheckItem(
                check_id="TECH-01",
                name="Missing FAQPage JSON-LD",
                category="AEO",
                status=CheckStatus.FAIL,
                value_summary="No FAQPage schema detected",
                fix_recommendation="Add FAQPage JSON-LD markup to head.",
                severity_weight=2.0,
            )
        ],
        llms_txt=LlmsTxtGrade(exists=False, url="https://target.example.com/llms.txt"),
    )

    ret_res = RetrievalAuditResult(
        job_id=job_id,
        geo_score=52.0,
        plain_retrieval_frequency=45.0,
        simulation_runs=10,
        top_k=5,
        retrieval_method=RetrievalMethod.JEV,
        fix_suggestions=[
            ChunkFixSuggestion(
                chunk_id=uuid4(),
                heading="Overview of Vector Search",
                retrieval_frequency=0.20,
                chunk_score=0.38,
                weak_feature="direct_answer_score",
                weak_feature_value=0.15,
                recommendation="Add a 40-60 word BLUF opening definition.",
                evidence_label=EvidenceLabel.SIMULATED,
            )
        ],
    )

    sq_a = SubQuestion(
        sub_question_id=uuid4(),
        job_id=job_id,
        text="How does RRF k=60 prevent outlier dominance?",
        intent=QueryIntent.INFORMATIONAL,
        importance_weight=1.0,
    )
    sq_c = SubQuestion(
        sub_question_id=uuid4(),
        job_id=job_id,
        text="What are the latency trade-offs of Cross-Encoder reranking?",
        intent=QueryIntent.COMPARISON,
        importance_weight=0.9,
    )
    cov_res = CoverageAuditResult(
        job_id=job_id,
        coverage_score=48.0,
        sub_questions=[sq_a, sq_c],
        gaps=[
            GapItem(
                sub_question_id=sq_a.sub_question_id,
                sub_question_text=sq_a.text,
                gap_type=GapType.TYPE_A,
                priority=PriorityLevel.HIGH,
                target_score=0.12,
                best_competitor_score=0.88,
                best_competitor_url="https://comp.example.com/rrf",
                recommended_action="Add dedicated RRF k=60 mathematical section.",
            ),
            GapItem(
                sub_question_id=sq_c.sub_question_id,
                sub_question_text=sq_c.text,
                gap_type=GapType.TYPE_C,
                priority=PriorityLevel.MEDIUM,
                target_score=0.58,
                best_competitor_score=0.72,
                best_competitor_url="https://comp.example.com/rerank",
                recommended_action="Consolidate scattered sentences into an HTML comparison table.",
            ),
        ],
    )

    ev_col = EvidenceCollection(
        job_id=job_id,
        cards=[
            GapEvidenceCard(
                sub_question_id=sq_a.sub_question_id,
                sub_question_text=sq_a.text,
                gap_type=GapType.TYPE_A,
                target_coverage=0.12,
                best_competitor_coverage=0.88,
                passages=[
                    EvidencePassage(
                        job_id=job_id,
                        sub_question_id=sq_a.sub_question_id,
                        sub_question_text=sq_a.text,
                        gap_type=GapType.TYPE_A,
                        chunk_id=uuid4(),
                        chunk_text="RRF uses 1/(60+rank) to bound rank contributions.",
                        best_matching_span="RRF uses 1/(60+rank) to bound rank contributions.",
                        source_url="https://comp.example.com/rrf",
                        page_title="Competitor RRF Guide",
                        heading_path="H2: RRF Formula",
                        similarity_score=0.88,
                        faithfulness_score=0.92,
                        rank=1,
                    )
                ],
                recommendation_summary="Add dedicated RRF k=60 mathematical section grounded in competitor benchmark.",
                suggested_outline=["H2: How does RRF k=60 prevent outlier dominance?", "BLUF 40-60 words"],
            )
        ],
        avg_faithfulness=0.92,
    )

    auth_v1 = AuthenticityV1Result(
        job_id=job_id,
        page_id=page_id,
        author_detected=False,
        credible_citations_count=0,
        eeat_composite_score=32.0,
    )

    engine = RecommendationEngine()
    recs, roadmap = engine.generate_recommendations(
        job_id=job_id,
        technical_result=tech_res,
        retrieval_result=ret_res,
        coverage_result=cov_res,
        evidence_collection=ev_col,
        authenticity_v1_result=auth_v1,
    )

    assert len(recs) == 6
    # Sorted descending by priority_score
    assert recs[0].priority_score >= recs[-1].priority_score
    # All 3 buckets of 30-60-90 roadmap are populated
    assert len(roadmap.days_0_30_critical_tech) >= 1
    assert len(roadmap.days_30_60_onpage_quick_wins) >= 2
    assert len(roadmap.days_60_90_content_and_links) >= 1
    # Evidence labels strictly preserved
    assert any(r.evidence_label == EvidenceLabel.RULE for r in recs)
    assert any(r.evidence_label == EvidenceLabel.SIMULATED for r in recs)


def test_unified_score_v2_renormalization_exporters_and_role_packs() -> None:
    """
    Verify Unified Score v2 weight renormalization when optional components are None,
    Before/After historical comparison, PDF/JSON/CSV exporters, and V-67 Role-Based Packs.
    """
    u_v1 = compute_unified_score_v1(80.0, 60.0, 50.0)
    # 0.25*80 + 0.40*60 + 0.35*50 = 20 + 24 + 17.5 = 61.5
    assert abs(u_v1 - 61.5) < 1e-4

    # When ai_visibility_som and brand_truth are None, weights (0.20 + 0.20 + 0.15 + 0.15 = 0.70) renormalize
    u_v2, included, excluded = compute_unified_score_v2(
        site_health_score=80.0,
        geo_retrieval_score=60.0,
        content_coverage_score=50.0,
        ai_visibility_som=None,
        content_authenticity_score=70.0,
        brand_truth_score=None,
    )
    expected_v2 = (0.20 * 80.0 + 0.20 * 60.0 + 0.15 * 50.0 + 0.15 * 70.0) / 0.70
    assert abs(u_v2 - round(expected_v2, 2)) < 1e-2
    assert "ai_visibility_som" in excluded
    assert "brand_truth" in excluded
    assert len(included) == 4

    builder = UnifiedReportBuilder()
    engine = RecommendationEngine()
    job_1 = uuid4()
    recs, roadmap = engine.generate_recommendations(job_id=job_1)

    prev_report = builder.build_report(
        job_id=job_1,
        target_url="https://target.example.com/guide",
        topic="Hybrid RAG",
        technical_seo_score=65.0,
        geo_retrieval_score=45.0,
        content_coverage_score=40.0,
        recommendations=recs,
        roadmap_30_60_90=roadmap,
    )

    curr_report = builder.build_report(
        job_id=uuid4(),
        target_url="https://target.example.com/guide",
        topic="Hybrid RAG",
        technical_seo_score=82.0,
        geo_retrieval_score=68.0,
        content_coverage_score=62.0,
        recommendations=recs,
        roadmap_30_60_90=roadmap,
        previous_report=prev_report,
    )

    assert curr_report.before_after is not None
    assert all(d.improved is True for d in curr_report.before_after.deltas)
    assert curr_report.conformal_interval is not None
    assert "The Bug Slayers (v2.1)" in curr_report.shareable_summary_text

    # Test JSON, CSV, and PDF exporters
    json_str = export_report_to_json(curr_report)
    parsed_json = json.loads(json_str)
    assert parsed_json["target_url"] == "https://target.example.com/guide"

    csv_str = export_report_to_csv(curr_report)
    assert "priority_score,roadmap_bucket" in csv_str

    pdf_bytes = export_report_to_pdf_bytes(curr_report)
    assert pdf_bytes.startswith(b"%PDF-")
    assert b"%%EOF" in pdf_bytes

    # Test Role-Based Packs (V-67)
    packs = generate_role_based_packs(curr_report)
    assert "Executive 1-Page Visibility Summary" in packs.executive_summary_markdown
    assert packs.executive_pdf_bytes.startswith(b"%PDF-")
    dev_data = json.loads(packs.developer_pack_json)
    assert dev_data["target_url"] == "https://target.example.com/guide"
    assert "BLUF (Bottom Line Up Front)" in packs.content_brief_markdown
