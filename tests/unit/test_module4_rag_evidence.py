"""
Unit tests for Phase 10 — Module 4 (B-04): RAG Evidence Engine.
Covers:
1. Top-5 competitor passage retrieval, ranking, and GapEvidenceCard generation.
2. JEV Pillar 3 (modality="visual_ocr") cross-modal chunk evidence & Pillar 4 (best_matching_span).
3. Faithfulness verification (SIMILARITY_KEYWORD_FALLBACK, NLI, and RAGAS with mocked LLM).
4. Gold Opportunity (GapType.GOLD) outline card generation without hallucinated passages.
"""
from __future__ import annotations

import hashlib
import json
from uuid import uuid4

import httpx

from contracts.common import (
    CoverageLevel,
    FaithfulnessMethod,
    GapType,
    PriorityLevel,
    QueryIntent,
    RetrievalMethod,
)
from contracts.core_schemas import (
    AuditConfig,
    ChunkFeatures28,
    ContentChunk,
    CoverageAuditResult,
    GapItem,
    PageData,
    SubQuestion,
)
from core.config import AppSettings
from core.embedder.bge_embedder import BGEEmbedder
from core.llm.provider_registry import LLMProviderRegistry
from core.rag_evidence import FaithfulnessChecker, RAGEvidenceEngine


def _make_chunk(
    page_id,
    url: str,
    heading_path: str,
    heading_text: str,
    text: str,
    idx: int = 0,
    modality: str = "text",
    structured_density: float = 0.65,
) -> ContentChunk:
    words = text.split()
    sentences = max(1, text.count("."))
    features = ChunkFeatures28(
        word_count=len(words),
        sentence_count=sentences,
        char_count=len(text),
        heading_depth=2,
        position_ratio=0.15 if idx == 0 else 0.35,
        has_list=True,
        has_table=structured_density > 0.5,
        has_code=False,
        has_question=True,
        keyword_density=0.08,
        avg_sentence_length=float(len(words)) / sentences,
        readability_score=65.0,
        unique_word_ratio=0.72,
        link_density=0.02,
        heading_relevance=0.88,
        has_faq_pattern=True,
        direct_answer_score=0.82,
        entity_clarity=0.78,
        scannability_score=0.80,
        structured_answer_density=structured_density,
    )
    cid = uuid4()
    return ContentChunk(
        chunk_id=cid,
        page_id=page_id,
        text=text,
        heading_text=heading_text,
        heading_depth=2,
        heading_path=heading_path,
        word_count=len(words),
        sentence_count=sentences,
        char_count=len(text),
        position_ratio=features.position_ratio,
        has_list=True,
        has_table=features.has_table,
        has_code=False,
        has_question=True,
        keyword_density=0.08,
        avg_sentence_length=features.avg_sentence_length,
        readability_score=65.0,
        unique_word_ratio=0.72,
        link_density=0.02,
        content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        chroma_id=str(cid),
        source_url=url,
        is_target=False,
        modality=modality,  # type: ignore[arg-type]
        features=features,
    )


def test_rag_evidence_engine_retrieves_ranks_and_highlights_subspans() -> None:
    """
    Verify RAGEvidenceEngine retrieves top competitor passages (including visual_ocr chunks),
    extracts JEV Pillar 4 best_matching_span, and generates Gold Opportunity cards.
    """
    job_id = uuid4()
    comp_page_1 = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://comp1.example.com/rag-guide",
        final_url="https://comp1.example.com/rag-guide",
        is_target=False,
        status_code=200,
        title="Competitor One RAG Architecture Guide",
        clean_text="Full guide on hybrid retrieval and reciprocal rank fusion.",
        word_count=450,
    )
    comp_page_2 = PageData(
        page_id=uuid4(),
        job_id=job_id,
        url="https://comp2.example.com/vector-bench",
        final_url="https://comp2.example.com/vector-bench",
        is_target=False,
        status_code=200,
        title="Competitor Two Vector Benchmarks",
        clean_text="Benchmarks for RRF k=60 and ColBERT MaxSim.",
        word_count=420,
    )

    c1 = _make_chunk(
        comp_page_1.page_id,
        comp_page_1.url,
        "H1: RAG Guide > H2: How does Reciprocal Rank Fusion combine BM25 and Dense?",
        "How does Reciprocal Rank Fusion combine BM25 and Dense?",
        (
            "Background context on information retrieval systems used in enterprise search. "
            "Reciprocal Rank Fusion (RRF) combines BM25 lexical ranks and Dense cosine similarity "
            "ranks using the formula 1 / (k + rank) with k=60 to prevent outlier score dominance. "
            "This improves NDCG@10 by 14.2% across heterogeneous queries."
        ),
        idx=0,
        modality="text",
    )
    c2_visual = _make_chunk(
        comp_page_2.page_id,
        comp_page_2.url,
        "H1: Vector Benchmarks > H2: RRF Fusion Architecture Diagram",
        "RRF Fusion Architecture Diagram",
        (
            "Diagram OCR: Reciprocal Rank Fusion pipeline merges BM25 sparse rank list and BGE-M3 "
            "dense rank list at k=60 before Cross-Encoder reranking."
        ),
        idx=1,
        modality="visual_ocr",
    )

    sq_type_a = SubQuestion(
        sub_question_id=uuid4(),
        job_id=job_id,
        text="How does Reciprocal Rank Fusion combine BM25 and Dense ranks?",
        intent=QueryIntent.INFORMATIONAL,
        importance_weight=1.0,
    )
    sq_gold = SubQuestion(
        sub_question_id=uuid4(),
        job_id=job_id,
        text="What is the energy consumption per 1M ColBERTv2 token comparisons?",
        intent=QueryIntent.COMPARISON,
        importance_weight=1.0,
    )

    gap_a = GapItem(
        sub_question_id=sq_type_a.sub_question_id,
        sub_question_text=sq_type_a.text,
        gap_type=GapType.TYPE_A,
        priority=PriorityLevel.HIGH,
        target_score=0.10,
        best_competitor_score=0.89,
        best_competitor_url=comp_page_1.url,
        recommended_action="Add RRF fusion formula section.",
        is_gold_opportunity=False,
    )
    gap_gold = GapItem(
        sub_question_id=sq_gold.sub_question_id,
        sub_question_text=sq_gold.text,
        gap_type=GapType.GOLD,
        priority=PriorityLevel.HIGH,
        target_score=0.05,
        best_competitor_score=0.12,
        best_competitor_url=None,
        recommended_action="First-mover Gold Opportunity.",
        is_gold_opportunity=True,
    )

    gap_report = CoverageAuditResult(
        job_id=job_id,
        coverage_score=42.5,
        sub_questions=[sq_type_a, sq_gold],
        gaps=[gap_a, gap_gold],
        gold_opportunities_count=1,
    )

    embedder = BGEEmbedder()
    config = AuditConfig(retrieval_method=RetrievalMethod.JEV, enable_jev=True)
    engine = RAGEvidenceEngine(config=config, embedder=embedder)

    collection = engine.build_evidence_collection(
        job_id=job_id,
        gap_report=gap_report,
        reference_chunks=[c1, c2_visual],
        target_chunks=[],
        pages=[comp_page_1, comp_page_2],
        sub_questions=[sq_type_a, sq_gold],
        topic="Hybrid Retrieval & RRF",
        top_k_passages=5,
    )

    assert len(collection.cards) == 2
    card_a = collection.cards[0]
    assert card_a.gap_type == GapType.TYPE_A
    assert abs(card_a.target_coverage - 0.10) < 1e-4
    assert abs(card_a.best_competitor_coverage - 0.89) < 1e-4
    assert len(card_a.passages) == 2
    assert card_a.passages[0].rank == 1
    assert card_a.passages[1].rank == 2
    assert "1 / (k + rank)" in card_a.passages[0].best_matching_span
    assert any(p.modality == "visual_ocr" for p in card_a.passages)
    assert any("Visual/Diagram Parity" in line for line in card_a.suggested_outline)

    card_gold = collection.cards[1]
    assert card_gold.gap_type == GapType.GOLD
    assert card_gold.passages == []
    assert len(card_gold.suggested_outline) >= 4
    assert "Gold Opportunity" in card_gold.recommendation_summary


def test_faithfulness_checker_ragas_and_nli_modes(tmp_path) -> None:
    """
    Verify FaithfulnessChecker supports RAGAS (via mocked LLMProviderRegistry) and NLI modes.
    """
    def _mock_handler(request: httpx.Request) -> httpx.Response:
        payload = {"response": json.dumps({"faithfulness_score": 0.91})}
        return httpx.Response(200, json=payload)

    transport = httpx.MockTransport(_mock_handler)
    settings = AppSettings(default_llm_provider="ollama")
    registry = LLMProviderRegistry(settings=settings, transports={"ollama": transport})

    ragas_checker = FaithfulnessChecker(llm_registry=registry, prefer_ragas=True)
    res_ragas = ragas_checker.score_passage_faithfulness(
        sub_question_text="How does RRF combine BM25 and Dense ranks?",
        chunk_text="RRF combines BM25 and Dense ranks using 1 / (60 + rank).",
        heading_path="H2: RRF Fusion",
        base_similarity=0.84,
    )
    assert res_ragas.method == FaithfulnessMethod.RAGAS
    assert abs(res_ragas.score - 0.91) < 1e-4

    nli_checker = FaithfulnessChecker(prefer_nli=True)
    res_nli = nli_checker.score_passage_faithfulness(
        sub_question_text="What is the default RRF constant k?",
        chunk_text="The standard Reciprocal Rank Fusion constant is k=60 across retrieval benchmarks.",
        heading_path="H2: RRF Constant k=60",
        base_similarity=0.80,
    )
    assert res_nli.method == FaithfulnessMethod.NLI
    assert 0.55 <= res_nli.score <= 1.0
