"""
Unit tests for Phase 9 — Module 3 (B-03): Content Coverage & Semantic Gap Analyzer.
Covers:
  - CoverageLevel thresholds (STRONG >= 0.80, PARTIAL >= 0.65, WEAK >= 0.50, NONE < 0.50)
  - All 5 GapTypes: TYPE_A (Missing), TYPE_B (Weak), TYPE_C (Unstructured),
    TYPE_D (Competitive >= 0.20), and GOLD (Gold Opportunity)
  - Strict v2.1 Precedence Rule: TYPE_B takes precedence over TYPE_C when both conditions hold
  - Gold Opportunity outline builder & Semantic Entity Coverage (missing entities detection)
  - Full CoverageMatrixAnalyzer.run_coverage_audit end-to-end
"""
from __future__ import annotations

from uuid import UUID, uuid4

from contracts.common import CoverageLevel, EvidenceLabel, GapType, PriorityLevel
from contracts.core_schemas import (
    AuditConfig,
    ContentChunk,
    PageData,
    SubQuestion,
)
from core.chunker.chunk_features import extract_chunk_features_1_to_20
from core.coverage import (
    CoverageMatrixAnalyzer,
    GapDetector,
    PageSubQuestionCoverage,
    build_gold_opportunity_outline,
    compute_semantic_entity_coverage,
    map_score_to_coverage_level,
)


def _make_cov(
    sq: SubQuestion,
    score: float,
    mean_top3: float,
    is_target: bool = True,
    url: str = "https://acme.ai/target",
) -> PageSubQuestionCoverage:
    pid = uuid4()
    cid = uuid4()
    return PageSubQuestionCoverage(
        sub_question_id=sq.sub_question_id,
        sub_question_text=sq.text,
        page_id=pid,
        page_url=url,
        is_target=is_target,
        coverage_score=score,
        mean_top3_similarity=mean_top3,
        coverage_level=map_score_to_coverage_level(score),
        best_matching_chunk_id=cid,
        best_matching_similarity=score,
        top3_chunk_ids=[cid],
        top3_similarities=[score],
    )


def _make_page_chunk(
    page_id: UUID,
    url: str,
    text: str,
    heading: str,
    is_target: bool,
) -> ContentChunk:
    cid = uuid4()
    feats = extract_chunk_features_1_to_20(
        chunk_text=text,
        heading_text=heading,
        heading_depth=2,
        heading_path=f"Guide > {heading}",
        position_ratio=0.1,
        has_list=True,
        topic="Zero Trust RAG",
    )
    return ContentChunk(
        chunk_id=cid,
        page_id=page_id,
        text=text,
        heading_text=heading,
        heading_depth=2,
        heading_path=f"Guide > {heading}",
        word_count=feats.word_count,
        sentence_count=feats.sentence_count,
        char_count=feats.char_count,
        position_ratio=0.1,
        has_list=True,
        content_hash=cid.hex + cid.hex,
        chroma_id=f"c_{cid.hex[:10]}",
        source_url=url,
        is_target=is_target,
        features=feats,
    )


def test_coverage_levels_and_all_five_gap_types_with_type_b_precedence() -> None:
    assert map_score_to_coverage_level(0.85) == CoverageLevel.STRONG
    assert map_score_to_coverage_level(0.70) == CoverageLevel.PARTIAL
    assert map_score_to_coverage_level(0.55) == CoverageLevel.WEAK
    assert map_score_to_coverage_level(0.30) == CoverageLevel.NONE

    detector = GapDetector()
    sq = SubQuestion(text="How does cryptographic vector provenance prevent unauthorized RAG access?")

    # 1. Type A (Missing): Target < 0.50 (0.32), Reference >= 0.65 (0.78)
    gap_a = detector.classify_sub_question_gap(
        sub_question=sq,
        target_cov=_make_cov(sq, score=0.32, mean_top3=0.25, is_target=True),
        ref_covs=[_make_cov(sq, score=0.78, mean_top3=0.70, is_target=False, url="https://comp.ai/a")],
    )
    assert gap_a is not None
    assert gap_a.gap_type == GapType.TYPE_A
    assert gap_a.priority == PriorityLevel.HIGH
    assert gap_a.is_gold_opportunity is False

    # 2. Type B (Weak): Target in [0.50, 0.65) (0.58), Reference >= 0.80 (0.86)
    gap_b = detector.classify_sub_question_gap(
        sub_question=sq,
        target_cov=_make_cov(sq, score=0.58, mean_top3=0.45, is_target=True),
        ref_covs=[_make_cov(sq, score=0.86, mean_top3=0.80, is_target=False, url="https://comp.ai/b")],
    )
    assert gap_b is not None
    assert gap_b.gap_type == GapType.TYPE_B

    # 3. Type C (Unstructured): Target max < 0.65 (0.58) AND mean_top3 >= 0.52 (0.56), Ref < 0.80 (0.68)
    gap_c = detector.classify_sub_question_gap(
        sub_question=sq,
        target_cov=_make_cov(sq, score=0.58, mean_top3=0.56, is_target=True),
        ref_covs=[_make_cov(sq, score=0.68, mean_top3=0.60, is_target=False, url="https://comp.ai/c")],
    )
    assert gap_c is not None
    assert gap_c.gap_type == GapType.TYPE_C

    # 4. Strict v2.1 Precedence Rule (methodology.md §2.4):
    # Target max=0.58 (< 0.65) AND mean_top3=0.56 (>= 0.52) AND Reference=0.88 (>= 0.80)
    # Both Type B and Type C conditions hold -> MUST be classified as TYPE_B!
    gap_b_over_c = detector.classify_sub_question_gap(
        sub_question=sq,
        target_cov=_make_cov(sq, score=0.58, mean_top3=0.56, is_target=True),
        ref_covs=[_make_cov(sq, score=0.88, mean_top3=0.82, is_target=False, url="https://comp.ai/bc")],
    )
    assert gap_b_over_c is not None
    assert gap_b_over_c.gap_type == GapType.TYPE_B

    # 5. Type D (Competitive): Target >= 0.65 (0.68), Reference = 0.91 (delta = 0.23 >= 0.20)
    gap_d = detector.classify_sub_question_gap(
        sub_question=sq,
        target_cov=_make_cov(sq, score=0.68, mean_top3=0.62, is_target=True),
        ref_covs=[_make_cov(sq, score=0.91, mean_top3=0.85, is_target=False, url="https://comp.ai/d")],
    )
    assert gap_d is not None
    assert gap_d.gap_type == GapType.TYPE_D

    # 6. Gold Opportunity: Target < 0.50 (0.28) AND all References < 0.50 (0.35, 0.41)
    gap_gold = detector.classify_sub_question_gap(
        sub_question=sq,
        target_cov=_make_cov(sq, score=0.28, mean_top3=0.22, is_target=True),
        ref_covs=[
            _make_cov(sq, score=0.35, mean_top3=0.30, is_target=False, url="https://comp1.ai"),
            _make_cov(sq, score=0.41, mean_top3=0.36, is_target=False, url="https://comp2.ai"),
        ],
    )
    assert gap_gold is not None
    assert gap_gold.gap_type == GapType.GOLD
    assert gap_gold.is_gold_opportunity is True
    assert gap_gold.priority == PriorityLevel.HIGH


def test_gold_opportunity_outline_and_semantic_entity_coverage() -> None:
    outline = build_gold_opportunity_outline(
        "How does post-quantum lattice encryption affect vector index latency?",
        topic="Zero Trust RAG",
    )
    assert len(outline) == 4
    assert outline[0].startswith("H2:")
    assert "BLUF Opening" in outline[1]

    t_pid = uuid4()
    r_pid = uuid4()
    target_chunk = _make_page_chunk(
        page_id=t_pid,
        url="https://acme.ai/rag",
        text="Our pipeline uses ChromaDB and SQLite WAL for local vector storage.",
        heading="Vector Storage",
        is_target=True,
    )
    ref_chunk = _make_page_chunk(
        page_id=r_pid,
        url="https://comp.ai/rag",
        text="Enterprise deployments combine ChromaDB, SQLite WAL, OpenTelemetry, and ColBERT MaxSim.",
        heading="Enterprise Stack",
        is_target=False,
    )

    ratio, missing = compute_semantic_entity_coverage([target_chunk], [ref_chunk])
    assert 0.0 < ratio < 1.0
    assert any("ColBERT MaxSim" in m or "OpenTelemetry" in m for m in missing)


def test_coverage_matrix_analyzer_end_to_end() -> None:
    job_id = uuid4()
    target_page = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://acme.ai/zero-trust-rag",
        final_url="https://acme.ai/zero-trust-rag",
        status_code=200,
        title="Zero Trust RAG Guide",
        h1_tags=["Zero Trust RAG Security Guide"],
        h2_tags=["What is Zero Trust RAG?"],
        clean_text=(
            "Zero Trust RAG is defined as an identity-aware retrieval architecture that enforces "
            "cryptographic ACL filtering on ChromaDB vector chunks before LLM synthesis."
        ),
        word_count=24,
        is_target=True,
    )
    ref_page = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://competitor.ai/zero-trust-rag",
        final_url="https://competitor.ai/zero-trust-rag",
        status_code=200,
        title="Competitor Zero Trust RAG Deep Dive",
        h1_tags=["Competitor Zero Trust RAG Deep Dive"],
        h2_tags=["Pricing Tiers and Enterprise Licensing", "ColBERT Late Interaction"],
        clean_text=(
            "Enterprise pricing tiers and licensing models start at $499/month per cluster with "
            "ColBERT MaxSim late interaction and FIPS 140-3 hardware security modules."
        ),
        word_count=26,
        is_target=False,
    )

    t_chunk = _make_page_chunk(
        page_id=target_page.page_id,
        url=target_page.url,
        text=target_page.clean_text,
        heading="What is Zero Trust RAG?",
        is_target=True,
    )
    r_chunk = _make_page_chunk(
        page_id=ref_page.page_id,
        url=ref_page.url,
        text=ref_page.clean_text,
        heading="Pricing Tiers and Enterprise Licensing",
        is_target=False,
    )

    custom_questions = [
        SubQuestion(
            text="What is Zero Trust RAG and how does it filter ChromaDB vector chunks?",
            importance_weight=1.0,
        ),
        SubQuestion(
            text="What enterprise pricing tiers and licensing models start at $499/month with FIPS 140-3?",
            importance_weight=0.9,
        ),
        SubQuestion(
            text="How does neuromorphic photonic optical computing accelerate quantum bio-reactors?",
            importance_weight=0.8,
        ),
    ]

    analyzer = CoverageMatrixAnalyzer(config=AuditConfig(enable_jev=True))
    result = analyzer.run_coverage_audit(
        job_id=job_id,
        topic="Zero Trust RAG",
        target_page=target_page,
        chunks=[t_chunk, r_chunk],
        reference_pages=[ref_page],
        sub_questions=custom_questions,
    )

    assert result.job_id == job_id
    assert len(result.sub_questions) == 3
    # 3 sub-questions x 2 pages = 6 coverage cells
    assert len(result.matrix_cells) == 6
    assert 0.0 < result.coverage_score <= 100.0
    assert result.evidence_label == EvidenceLabel.SIMULATED

    gap_types_found = {g.gap_type for g in result.gaps}
    # Question 2 is covered on competitor but missing on target -> TYPE_A
    assert GapType.TYPE_A in gap_types_found
    # Question 3 is covered on neither target nor competitor -> GOLD
    assert GapType.GOLD in gap_types_found
    assert result.gold_opportunities_count >= 1

