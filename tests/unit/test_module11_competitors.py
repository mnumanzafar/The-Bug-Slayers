"""
Unit tests for Phase 15 — Module 11 (V-01, V-02, V-03):
Competitor Discovery Agent, 5-Class Domain Classifier, CompScore Weight Renormalization,
Confirm-Your-Competitor Verdicts & Promote-to-Reference Workflow.
"""
from __future__ import annotations

from uuid import uuid4

from contracts.common import (
    CompetitorClass,
    CompetitorConfirmation,
    EvidenceLabel,
    QueryIntent,
)
from contracts.core_schemas import PageData, SubQuestion
from core.chunker import HeadingAwareChunker
from core.competitor_discovery import (
    CompetitorDiscoveryAgent,
    classify_candidate_domain,
    compute_comp_score,
    evaluate_competitor_confirmation,
)


def test_5class_domain_classifier_comp_score_renormalization_and_confirmation_rules() -> None:
    """
    Verify 5-class domain classification, CompScore renormalization when Search/LLM APIs
    are absent, TypePenalty application, and CompetitorConfirmation thresholds.
    """
    c_auth, pen_auth = classify_candidate_domain("https://en.wikipedia.org/wiki/RAG", "RAG article", 0.80)
    assert c_auth == CompetitorClass.AUTHORITY_REFERENCE
    assert pen_auth == 0.18

    c_agg, pen_agg = classify_candidate_domain("https://www.reddit.com/r/MachineLearning", "Reddit thread", 0.75)
    assert c_agg == CompetitorClass.SERP_AGGREGATOR
    assert pen_agg == 0.15

    c_unrel, pen_unrel = classify_candidate_domain("https://cooking-recipes.com/pasta", "Pasta recipe", 0.10)
    assert c_unrel == CompetitorClass.UNRELATED
    assert pen_unrel == 0.25

    c_dir, pen_dir = classify_candidate_domain(
        "https://pinecone.io/pricing",
        "Enterprise plan pricing and free trial for vector search SaaS platform",
        0.78,
    )
    assert c_dir == CompetitorClass.DIRECT_COMPETITOR
    assert pen_dir == 0.0

    c_cont, pen_cont = classify_candidate_domain(
        "https://towardsdatascience.org/hybrid-rrf-guide",
        "Technical tutorial on Reciprocal Rank Fusion and BGE embeddings",
        0.76,
    )
    assert c_cont == CompetitorClass.CONTENT_COMPETITOR
    assert pen_cont == 0.0

    # CompScore renormalization without Search API or LLM API: only w1=0.40 and w4=0.15 active (sum=0.55)
    score_limited = compute_comp_score(
        sem_sim_topk=0.80,
        serp_freq=0.0,
        ai_mention_freq=0.0,
        entity_overlap_jaccard=0.60,
        type_penalty=0.0,
        has_search_api=False,
        has_llm_api=False,
    )
    expected_limited = (0.40 * 0.80 + 0.15 * 0.60) / 0.55
    assert abs(score_limited - round(expected_limited, 4)) < 1e-4

    # Confirmation rules (methodology.md §6)
    assert evaluate_competitor_confirmation(0.62, 0.45) == CompetitorConfirmation.CONFIRMED
    assert evaluate_competitor_confirmation(0.62, 0.20) == CompetitorConfirmation.WEAK
    assert evaluate_competitor_confirmation(0.45, 0.50) == CompetitorConfirmation.WEAK
    assert evaluate_competitor_confirmation(0.32, 0.10) == CompetitorConfirmation.NOT_COMPETITOR


def test_competitor_discovery_agent_end_to_end_and_promote_to_reference() -> None:
    """
    Verify CompetitorDiscoveryAgent discovers, classifies, and ranks candidates (V-01),
    evaluates user-supplied competitors (V-02), and promotes candidates to reference (V-03).
    """
    job_id = uuid4()
    chunker = HeadingAwareChunker()

    target_html = """
    <html><body>
      <h1>Enterprise Hybrid RAG & Reciprocal Rank Fusion Platform</h1>
      <h2>How does Reciprocal Rank Fusion k=60 combine BM25 and BGE-M3?</h2>
      <p>Reciprocal Rank Fusion (RRF) merges lexical BM25 and dense BGE-M3 rankings using 1 / (60 + rank) for enterprise AI search platforms. Book a demo or start a free trial.</p>
    </body></html>
    """
    target_page = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://target-rag.io/platform",
        final_url="https://target-rag.io/platform",
        status_code=200,
        html_raw=target_html,
        title="Enterprise Hybrid RAG & Reciprocal Rank Fusion Platform",
        h1_tags=["Enterprise Hybrid RAG & Reciprocal Rank Fusion Platform"],
        h2_tags=["How does Reciprocal Rank Fusion k=60 combine BM25 and BGE-M3?"],
        clean_text=(
            "Reciprocal Rank Fusion (RRF) merges lexical BM25 and dense BGE-M3 rankings "
            "using 1 / (60 + rank) for enterprise AI search platforms. Book a demo or start a free trial."
        ),
        word_count=32,
        is_target=True,
    )
    target_chunks = chunker.chunk_page(target_page, topic="Reciprocal Rank Fusion")

    cand_direct = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://rival-search.ai/product",
        final_url="https://rival-search.ai/product",
        status_code=200,
        html_raw=target_html,
        title="Rival AI Search Platform — Pricing & Enterprise Trial",
        h1_tags=["Rival AI Search Platform"],
        h2_tags=["How does Reciprocal Rank Fusion k=60 combine BM25 and BGE-M3?"],
        clean_text=(
            "Reciprocal Rank Fusion (RRF) merges lexical BM25 and dense BGE-M3 rankings "
            "using 1 / (60 + rank). Request a demo or view enterprise plan pricing."
        ),
        word_count=28,
        is_target=False,
    )
    cand_wiki = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://en.wikipedia.org/wiki/Information_retrieval",
        final_url="https://en.wikipedia.org/wiki/Information_retrieval",
        status_code=200,
        title="Information retrieval - Wikipedia",
        clean_text="Information retrieval is the science of searching for information in a document.",
        word_count=15,
        is_target=False,
    )
    cand_unrel = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://garden-flowers-shop.com/roses",
        final_url="https://garden-flowers-shop.com/roses",
        status_code=200,
        title="How to plant roses in spring",
        clean_text="Water your rose bushes twice a week in sunny soil with organic compost.",
        word_count=14,
        is_target=False,
    )

    sub_questions = [
        SubQuestion(
            text="How does Reciprocal Rank Fusion k=60 combine BM25 and BGE-M3?",
            intent=QueryIntent.INFORMATIONAL,
        ),
        SubQuestion(
            text="What is the enterprise pricing for hybrid RRF search platforms?",
            intent=QueryIntent.TRANSACTIONAL,
        ),
    ]

    agent = CompetitorDiscoveryAgent()
    queries = agent.plan_discovery_queries("Reciprocal Rank Fusion", target_page, sub_questions)
    assert len(queries) >= 4

    res = agent.discover_and_confirm(
        job_id=job_id,
        topic="Reciprocal Rank Fusion",
        target_page=target_page,
        target_chunks=target_chunks,
        sub_questions=sub_questions,
        candidate_pages=[cand_direct, cand_wiki, cand_unrel],
        user_supplied_urls=[cand_direct.url, cand_unrel.url],
        search_api_results_by_query={
            queries[0]: [cand_direct.url, cand_wiki.url],
            queries[1]: [cand_direct.url],
        },
        llm_mentions_by_prompt={
            queries[0]: ["rival-search.ai", "en.wikipedia.org"],
        },
    )

    assert res.mode == "full"
    assert len(res.candidates) == 3
    # Direct competitor ranks #1 above Wikipedia (due to Wikipedia's TypePenalty) and unrelated page
    top_cand = res.candidates[0]
    assert top_cand.domain == "rival-search.ai"
    assert top_cand.competitor_class == CompetitorClass.DIRECT_COMPETITOR
    assert top_cand.evidence_label == EvidenceLabel.OBSERVED

    # User confirmations (V-02)
    conf_by_dom = {c.domain: c for c in res.user_confirmations}
    assert conf_by_dom["rival-search.ai"].verdict == CompetitorConfirmation.CONFIRMED
    assert conf_by_dom["garden-flowers-shop.com"].verdict == CompetitorConfirmation.NOT_COMPETITOR

    # Promote discovered candidate to reference pool (V-03)
    wiki_cand = next(c for c in res.candidates if c.domain == "en.wikipedia.org")
    assert wiki_cand.promoted_to_reference is False
    updated_res, ref_urls = agent.promote_candidate_to_reference(
        discovery_result=res,
        candidate_id_or_url=wiki_cand.candidate_id,
        existing_reference_urls=[cand_direct.url],
    )
    assert wiki_cand.promoted_to_reference is True
    assert cand_wiki.url in ref_urls

