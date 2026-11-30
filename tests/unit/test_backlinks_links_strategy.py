"""
Unit tests for Phase 14 — Module 7, Module 8 & Module 9 (B-07, B-08, B-09 & NIAI Mod 6):
1. CommonCrawl CDX Backlink Analyzer, Domain Authenticity Classifier & Competitor Backlink Gaps (M7).
2. Broken Link Opportunity Finder (HTTP 404/410) & Citation/Resource/PR Opportunities (M8).
3. Unsupervised Topic Clustering (K-Means++ + 2D SVD + Silhouette Score), Cannibalization,
   Content Refresh Recommender & 12-Week Calendar (M9).
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from uuid import uuid4

import httpx

from contracts.common import (
    DomainAuthenticityType,
    EvidenceLabel,
    GapType,
    PriorityLevel,
    QueryIntent,
)
from contracts.core_schemas import (
    CoverageAuditResult,
    GapItem,
    PageData,
    SubQuestion,
)
from core.backlinks import CommonCrawlBacklinkAnalyzer, classify_referring_domain
from core.chunker import HeadingAwareChunker
from core.content_strategy import ContentStrategyPlanner
from core.link_opportunities import LinkOpportunityFinder


def test_module7_cdx_backlinks_domain_authenticity_and_competitor_gaps() -> None:
    """
    Verify classify_referring_domain across all TLD/category tiers and CommonCrawlBacklinkAnalyzer
    CDX parsing + CompetitorBacklinkGap calculation.
    """
    assert classify_referring_domain("https://www.nist.gov/ai") == DomainAuthenticityType.GOV
    assert classify_referring_domain("https://cs.stanford.edu/rag") == DomainAuthenticityType.EDU
    assert classify_referring_domain("https://en.wikipedia.org/wiki/Search") == DomainAuthenticityType.WIKIPEDIA
    assert classify_referring_domain("https://techcrunch.com/2026/ai") == DomainAuthenticityType.NEWS
    assert classify_referring_domain("https://medium.com/@author/rag") == DomainAuthenticityType.BLOG
    assert classify_referring_domain("https://acme-corp.com/docs") == DomainAuthenticityType.COM
    assert classify_referring_domain("https://free-backlink-farm.xyz/links") == DomainAuthenticityType.SPAM

    def _cdx_mock(request: httpx.Request) -> httpx.Response:
        q = str(request.url)
        if "target.example.com" in q:
            lines = [
                json.dumps({"url": "https://cs.stanford.edu/papers/cite1", "timestamp": "20260912000000"}),
                json.dumps({"url": "https://medium.com/ai-post", "timestamp": "20261001000000"}),
            ]
        else:
            lines = [
                json.dumps({"url": "https://www.nist.gov/ai-bench", "timestamp": "20260915000000"}),
                json.dumps({"url": "https://cs.stanford.edu/papers/cite1", "timestamp": "20260916000000"}),
                json.dumps({"url": "https://cs.stanford.edu/papers/cite2", "timestamp": "20260917000000"}),
                json.dumps({"url": "https://en.wikipedia.org/wiki/Hybrid_search", "timestamp": "20260918000000"}),
            ]
        return httpx.Response(200, text="\n".join(lines))

    transport = httpx.MockTransport(_cdx_mock)
    analyzer = CommonCrawlBacklinkAnalyzer(transport=transport)
    res = analyzer.analyze_backlinks(
        job_id=uuid4(),
        target_url="https://target.example.com/rag",
        competitor_urls=["https://comp1.example.com/rag"],
    )

    assert res.backlinks_found == 2
    assert res.referring_domains == 2
    assert res.distribution_by_type[DomainAuthenticityType.EDU] == 1
    assert res.distribution_by_type[DomainAuthenticityType.BLOG] == 1
    assert res.domain_quality_score > 70.0
    assert res.evidence_label == EvidenceLabel.OBSERVED

    # Competitor has nist.gov (1 vs 0), en.wikipedia.org (1 vs 0), and cs.stanford.edu (2 vs 1)
    gap_domains = [g.referring_domain for g in res.competitor_gaps]
    assert "nist.gov" in gap_domains
    assert "en.wikipedia.org" in gap_domains
    assert "cs.stanford.edu" in gap_domains
    assert res.competitor_gaps[0].referring_domain == "nist.gov"


def test_module8_broken_links_and_citation_opportunities() -> None:
    """
    Verify LinkOpportunityFinder detects HTTP 404 broken links on competitor pages,
    identifies resource_page and unlinked_mention opportunities, and flags spam domains.
    """
    job_id = uuid4()
    target_page = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://bugslayers.io/rag-guide",
        final_url="https://bugslayers.io/rag-guide",
        status_code=200,
        title="The Bug Slayers RAG Architecture Guide",
        h2_tags=["Reciprocal Rank Fusion Benchmarks"],
        clean_text="Comprehensive benchmark guide on hybrid retrieval.",
        word_count=350,
        is_target=True,
    )

    comp_page = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://comp-authority.com/search-resources",
        final_url="https://comp-authority.com/search-resources",
        status_code=200,
        title="Top Search Engineering Resources & Further Reading",
        h2_tags=["Recommended Tools and Industry Benchmarks"],
        clean_text=(
            "Here is our curated list of further reading for search engineers. "
            "Many teams reference bugslayers when evaluating hybrid RRF pipelines."
        ),
        word_count=320,
        external_links=[
            "https://old-docs.example.org/dead-rrf-paper.pdf",
            "https://arxiv.org/abs/2312.10997",
        ],
        is_target=False,
    )

    spam_comp = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://cheap-seo-links.xyz/directory",
        final_url="https://cheap-seo-links.xyz/directory",
        status_code=200,
        title="Cheap Links",
        clean_text="Buy links here.",
        word_count=20,
        is_target=False,
    )

    def _probe_mock(request: httpx.Request) -> httpx.Response:
        if "dead-rrf-paper.pdf" in str(request.url):
            return httpx.Response(404)
        return httpx.Response(200)

    finder = LinkOpportunityFinder(transport=httpx.MockTransport(_probe_mock))
    result = finder.find_opportunities(
        job_id=job_id,
        target_page=target_page,
        competitor_pages=[comp_page, spam_comp],
        topic="Reciprocal Rank Fusion",
    )

    assert len(result.broken_link_opportunities) == 1
    b_opp = result.broken_link_opportunities[0]
    assert b_opp.status_code == 404
    assert "dead-rrf-paper.pdf" in b_opp.broken_target_url

    opp_types = {c.opportunity_type for c in result.citation_opportunities}
    assert "broken_link" in opp_types
    assert "resource_page" in opp_types
    assert "unlinked_mention" in opp_types
    assert any("cheap-seo-links.xyz" in w for w in result.avoid_warnings)


def test_module9_topic_clustering_silhouette_cannibalization_and_calendar() -> None:
    """
    Verify ContentStrategyPlanner performs K-Means++ clustering with 2D SVD coordinates
    and Silhouette Score in [-1, 1], detects cannibalization, flags stale pages for refresh,
    and builds a 12-week content calendar.
    """
    job_id = uuid4()
    ref_now = datetime(2026, 11, 1, tzinfo=timezone.utc)

    p1 = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://target.example.com/rrf-guide",
        final_url="https://target.example.com/rrf-guide",
        status_code=200,
        title="Reciprocal Rank Fusion k=60 Hybrid Retrieval Guide",
        h1_tags=["Reciprocal Rank Fusion k=60 Hybrid Retrieval Guide"],
        h2_tags=["How RRF combines BM25 and Dense rankings"],
        clean_text=(
            "Updated: 2024-01-10. Reciprocal Rank Fusion k=60 merges lexical BM25 and dense vector rankings "
            "using 1 / (60 + rank) for hybrid search retrieval."
        ),
        word_count=120,
        is_target=True,
    )
    # Near-identical second target page to trigger cross-page cannibalization
    p2 = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://target.example.com/rrf-hybrid-overview",
        final_url="https://target.example.com/rrf-hybrid-overview",
        status_code=200,
        title="Reciprocal Rank Fusion k=60 Hybrid Retrieval Guide",
        h1_tags=["Reciprocal Rank Fusion k=60 Hybrid Retrieval Guide"],
        h2_tags=["How RRF combines BM25 and Dense rankings"],
        clean_text=(
            "Updated: 2024-02-15. Reciprocal Rank Fusion k=60 merges lexical BM25 and dense vector rankings "
            "using 1 / (60 + rank) for hybrid search retrieval."
        ),
        word_count=120,
        is_target=True,
    )

    chunker = HeadingAwareChunker()
    chunks = chunker.chunk_page(p1, topic="Reciprocal Rank Fusion")

    sub_questions = [
        SubQuestion(text="What is the Reciprocal Rank Fusion k=60 formula?", intent=QueryIntent.INFORMATIONAL),
        SubQuestion(text="How does RRF merge BM25 and dense vector ranks?", intent=QueryIntent.INFORMATIONAL),
        SubQuestion(text="How does ColBERT MaxSim compute token-level interaction?", intent=QueryIntent.INFORMATIONAL),
        SubQuestion(text="Why does ColBERT late interaction reduce semantic drift?", intent=QueryIntent.COMPARISON),
        SubQuestion(text="How to quantize BGE-M3 to ONNX INT8 for CPU inference?", intent=QueryIntent.TRANSACTIONAL),
        SubQuestion(text="What is the memory footprint of ONNX INT8 quantized embeddings?", intent=QueryIntent.COMPARISON),
    ]

    gaps = [
        GapItem(
            sub_question_id=sub_questions[4].sub_question_id,
            sub_question_text=sub_questions[4].text,
            gap_type=GapType.GOLD,
            priority=PriorityLevel.HIGH,
            target_score=0.10,
            best_competitor_score=0.20,
            recommended_action="First-mover Gold Opportunity.",
            is_gold_opportunity=True,
        ),
        GapItem(
            sub_question_id=sub_questions[2].sub_question_id,
            sub_question_text=sub_questions[2].text,
            gap_type=GapType.TYPE_A,
            priority=PriorityLevel.HIGH,
            target_score=0.15,
            best_competitor_score=0.88,
            recommended_action="Add ColBERT MaxSim section.",
        ),
    ]
    cov_res = CoverageAuditResult(
        job_id=job_id,
        coverage_score=48.0,
        sub_questions=sub_questions,
        gaps=gaps,
    )

    planner = ContentStrategyPlanner(random_state=42)
    strategy = planner.generate_strategy(
        job_id=job_id,
        topic="Hybrid RAG & Quantization",
        target_pages=[p1, p2],
        target_chunks=chunks,
        sub_questions=sub_questions,
        coverage_result=cov_res,
        reference_now=ref_now,
    )

    assert len(strategy.clusters) >= 2
    assert any(c.role == "pillar" for c in strategy.clusters)
    assert all(-1.0 <= c.x_2d <= 1.0 and -1.0 <= c.y_2d <= 1.0 for c in strategy.clusters)
    assert strategy.silhouette_score is not None
    assert -1.0 <= strategy.silhouette_score <= 1.0

    # Cannibalization detected between p1 and p2
    assert len(strategy.cannibalization_issues) >= 1
    assert strategy.cannibalization_issues[0].embedding_similarity >= 0.82

    # Stale 2024 dates flagged for refresh in 2026
    assert len(strategy.refresh_recommendations) == 2
    assert strategy.refresh_recommendations[0].staleness_days > 500

    # Content calendar schedules GOLD gap in Week 1 and TYPE_A gap in Week 2
    assert len(strategy.calendar) == 2
    assert strategy.calendar[0].week_number == 1
    assert strategy.calendar[0].target_gap_type == GapType.GOLD
    assert strategy.calendar[1].week_number == 2
    assert strategy.calendar[1].target_gap_type == GapType.TYPE_A

