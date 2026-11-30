"""
Unit tests for Phase 11 — Module 10 (B-10): Content Authenticity, Trust & E-E-A-T (v1).
Covers:
1. Author detection (Schema.org Person + HTML/text bylines).
2. Content freshness recency decay.
3. Credible primary/academic citations (.gov, .edu, arxiv.org, doi.org).
4. Originality near-duplicate shingle detection vs competitor corpus.
5. Expert quote & sourced statistics NLP pattern counters.
6. FAQ content pattern, Entity Clarity (2-sentence window), Scannability, and E-E-A-T composite score.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from contracts.common import EvidenceLabel
from contracts.core_schemas import PageData
from core.authenticity import (
    AuthenticityV1Auditor,
    count_expert_quotes,
    count_sourced_statistics,
    is_credible_authority_url,
)
from core.chunker import HeadingAwareChunker


def test_credible_authority_url_classifier_and_nlp_counters() -> None:
    """
    Verify credible domain classification (.gov, .edu, peer-reviewed, standards)
    and NLP regex counters for expert quotes and sourced statistics.
    """
    assert is_credible_authority_url("https://www.nist.gov/artificial-intelligence")
    assert is_credible_authority_url("https://cs.stanford.edu/papers/rag.pdf")
    assert is_credible_authority_url("https://arxiv.org/abs/2401.00001")
    assert is_credible_authority_url("https://doi.org/10.1145/3534678")
    assert not is_credible_authority_url("https://random-affiliate-blog.xyz/post")

    sample_text = (
        '"Reciprocal Rank Fusion prevents single-retriever score outliers from dominating top-5 results," '
        "explains Dr. Tariq Mahmood. "
        "According to Prof. Sarah Jenkins, late-interaction token matching reduces semantic drift. "
        "In enterprise evaluations, Hybrid RRF improved Recall@5 by 18.4% (ACM SIGIR Study, 2025). "
        "Furthermore, INT8 quantization reduced memory latency by 42.0% according to ONNX Runtime Benchmarks."
    )
    assert count_expert_quotes(sample_text) >= 2
    assert count_sourced_statistics(sample_text) >= 2


def test_authenticity_v1_auditor_high_eeat_vs_low_trust_duplicate_page() -> None:
    """
    Compare a high-trust E-E-A-T page against an anonymous, outdated, near-duplicate page.
    """
    job_id = uuid4()
    ref_now = datetime(2026, 11, 1, tzinfo=timezone.utc)
    chunker = HeadingAwareChunker()
    auditor = AuthenticityV1Auditor()

    high_html = """
    <html>
      <head>
        <title>Enterprise RAG & Reciprocal Rank Fusion Benchmark Guide</title>
        <meta name="author" content="Dr. Ayesha Siddiqui" />
      </head>
      <body>
        <h1>Enterprise RAG & Reciprocal Rank Fusion Benchmark Guide</h1>
        <p>Written by Dr. Ayesha Siddiqui | Updated: 2026-10-15</p>
        <h2>How does Reciprocal Rank Fusion improve retrieval?</h2>
        <p>Reciprocal Rank Fusion (RRF) is defined as a rank-aggregation algorithm that merges lexical BM25 and dense vector rankings using 1 / (60 + rank). "Combining sparse lexical signals with dense embeddings eliminates zero-recall blind spots," says Dr. Ayesha Siddiqui. Across 2,000 queries, RRF improved NDCG@10 by 14.8% (NIST TREC Report, 2025).</p>
        <ul>
          <li>Deterministic rank normalization with k=60 smoothing constant.</li>
          <li>Zero calibration overhead across heterogeneous score distributions.</li>
          <li>Reduced hallucination rate by 21.5% according to Stanford HAI Research.</li>
        </ul>
        <h2>What is ColBERT MaxSim token interaction?</h2>
        <p>ColBERT MaxSim refers to a late-interaction operator that computes token-level maximum cosine similarity between query tokens and document tokens. According to Prof. Omar Farooq, token-level interaction preserves fine-grained technical terminology.</p>
      </body>
    </html>
    """
    high_page = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://target.example.com/rag-benchmark",
        final_url="https://target.example.com/rag-benchmark",
        status_code=200,
        html_raw=high_html,
        title="Enterprise RAG & Reciprocal Rank Fusion Benchmark Guide",
        h1_tags=["Enterprise RAG & Reciprocal Rank Fusion Benchmark Guide"],
        h2_tags=[
            "How does Reciprocal Rank Fusion improve retrieval?",
            "What is ColBERT MaxSim token interaction?",
        ],
        clean_text=(
            "Written by Dr. Ayesha Siddiqui. Updated: 2026-10-15. "
            "Reciprocal Rank Fusion (RRF) is defined as a rank-aggregation algorithm that merges lexical BM25 "
            "and dense vector rankings using 1 / (60 + rank). "
            '"Combining sparse lexical signals with dense embeddings eliminates zero-recall blind spots," '
            "says Dr. Ayesha Siddiqui. Across 2,000 queries, RRF improved NDCG@10 by 14.8% (NIST TREC Report, 2025). "
            "Reduced hallucination rate by 21.5% according to Stanford HAI Research. "
            "ColBERT MaxSim refers to a late-interaction operator that computes token-level maximum cosine similarity. "
            "According to Prof. Omar Farooq, token-level interaction preserves fine-grained technical terminology."
        ),
        word_count=115,
        external_links=[
            "https://www.nist.gov/publications/trec-rag-2025",
            "https://ai.stanford.edu/research/hybrid-retrieval",
            "https://arxiv.org/abs/2312.10997",
            "https://doi.org/10.1145/3589334",
        ],
        schema_org=[
            {
                "@context": "https://schema.org",
                "@type": "TechArticle",
                "headline": "Enterprise RAG & Reciprocal Rank Fusion Benchmark Guide",
                "datePublished": "2026-09-01",
                "dateModified": "2026-10-15",
                "author": {"@type": "Person", "name": "Dr. Ayesha Siddiqui"},
            },
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [],
            },
        ],
    )

    comp_html = """
    <html><body>
      <h2>Competitor Vector Database Overview</h2>
      <p>Vector databases store high-dimensional float embeddings generated by transformer encoders for approximate nearest neighbor search using HNSW graphs.</p>
    </body></html>
    """
    comp_page = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://comp.example.com/vectors",
        final_url="https://comp.example.com/vectors",
        status_code=200,
        html_raw=comp_html,
        clean_text="Vector databases store high-dimensional float embeddings generated by transformer encoders for approximate nearest neighbor search using HNSW graphs.",
        word_count=20,
        is_target=False,
    )

    high_chunks = chunker.chunk_page(high_page, topic="Reciprocal Rank Fusion")
    comp_chunks = chunker.chunk_page(comp_page, topic="Reciprocal Rank Fusion")

    res_high = auditor.audit_page(
        job_id=job_id,
        page=high_page,
        target_chunks=high_chunks,
        reference_chunks=comp_chunks,
        reference_now=ref_now,
    )

    assert res_high.author_detected is True
    assert res_high.author_name == "Dr. Ayesha Siddiqui"
    assert res_high.last_updated_date == "2026-10-15"
    assert res_high.freshness_score == 1.0
    assert res_high.credible_citations_count == 4
    assert res_high.credible_citation_score == 1.0
    assert res_high.originality_score >= 0.85
    assert res_high.expert_quotes_count >= 2
    assert res_high.sourced_stats_count >= 2
    assert res_high.faq_pattern_score >= 0.70
    assert res_high.entity_clarity_score >= 0.50
    assert res_high.scannability_score >= 0.50
    assert res_high.eeat_composite_score >= 80.0
    assert res_high.evidence_label == EvidenceLabel.RULE

    # Low-trust duplicate page copying competitor text verbatim with old date & no author
    low_page = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://thin.example.com/copied-vectors",
        final_url="https://thin.example.com/copied-vectors",
        status_code=200,
        html_raw=comp_html,
        clean_text="Updated 2019-02-10. Vector databases store high-dimensional float embeddings generated by transformer encoders for approximate nearest neighbor search using HNSW graphs.",
        word_count=22,
        external_links=["https://spammy-directory.biz/links"],
        schema_org=[],
    )
    low_chunks = chunker.chunk_page(low_page, topic="Reciprocal Rank Fusion")

    res_low = auditor.audit_page(
        job_id=job_id,
        page=low_page,
        target_chunks=low_chunks,
        reference_chunks=comp_chunks,
        reference_now=ref_now,
    )

    assert res_low.author_detected is False
    assert res_low.freshness_score <= 0.20
    assert res_low.credible_citations_count == 0
    assert res_low.originality_score == 0.0
    assert res_low.expert_quotes_count == 0
    assert res_low.sourced_stats_count == 0
    assert res_low.eeat_composite_score < 25.0

