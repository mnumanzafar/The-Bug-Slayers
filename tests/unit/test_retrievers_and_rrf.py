"""
Unit tests for Phase 6 — Module 2 (Part A): Core Retrieval Engine.
Covers:
  - BM25Retriever (k1=1.5, b=0.75) + English/Urdu/Roman-Urdu tokenization & normalization
  - DenseRetriever cosine similarity + Gaussian query perturbation & pool subsampling
  - Reciprocal Rank Fusion (RRF, k=60) exact formula & consensus boosting
  - HybridRetriever across BM25, DENSE, HYBRID, and JEV modes
  - IR Evaluation Metrics (MRR, NDCG@K, Hit@K, Precision@K, Recall@K)
"""
from __future__ import annotations

from typing import List
from uuid import uuid4

import numpy as np

from contracts.common import RetrievalMethod
from contracts.core_schemas import ContentChunk
from core.chunker.chunk_features import extract_chunk_features_1_to_20
from core.retrieval import (
    BM25Retriever,
    DenseRetriever,
    HybridRetriever,
    RetrieverProtocol,
    compute_rrf_scores,
    evaluate_retrieval_run,
    hit_at_k,
    mean_reciprocal_rank,
    ndcg_at_k,
    normalize_urdu_text,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    reciprocal_rank_fusion,
    tokenize_for_bm25,
)


def _make_chunk(text: str, heading: str, path: str, pos: float = 0.0) -> ContentChunk:
    cid = uuid4()
    pid = uuid4()
    feats = extract_chunk_features_1_to_20(
        chunk_text=text,
        heading_text=heading,
        heading_depth=2,
        heading_path=path,
        position_ratio=pos,
        topic=heading,
    )
    return ContentChunk(
        chunk_id=cid,
        page_id=pid,
        text=text,
        heading_text=heading,
        heading_depth=2,
        heading_path=path,
        word_count=feats.word_count,
        sentence_count=feats.sentence_count,
        char_count=feats.char_count,
        position_ratio=pos,
        content_hash=cid.hex + cid.hex,
        chroma_id=f"chunk_{cid.hex[:12]}",
        source_url="https://acme.ai/guide",
        is_target=True,
        features=feats,
    )


def _sample_corpus() -> List[ContentChunk]:
    c1 = _make_chunk(
        text=(
            "Reciprocal Rank Fusion (RRF) is a rank aggregation formula that combines lexical BM25 "
            "and dense vector retrieval lists using smoothing constant k=60 without score calibration."
        ),
        heading="Reciprocal Rank Fusion Formula",
        path="Retrieval Architecture > Reciprocal Rank Fusion Formula",
        pos=0.1,
    )
    c2 = _make_chunk(
        text=(
            "SQLite Write-Ahead Logging (WAL) mode enables concurrent readers with a 30000ms busy timeout "
            "and SHA-256 content-addressed caching for local persistence."
        ),
        heading="SQLite WAL Persistence",
        path="Database Storage > SQLite WAL Persistence",
        pos=0.4,
    )
    c3 = _make_chunk(
        text=(
            "Server-Side Request Forgery (SSRF) protection validates DNS records and blocks loopback "
            "127.0.0.1, RFC1918 private networks, and cloud metadata 169.254.169.254 on every redirect hop."
        ),
        heading="SSRF Crawler Security",
        path="Security Guardrails > SSRF Crawler Security",
        pos=0.7,
    )
    c4 = _make_chunk(
        text=(
            "مصنوعی ذہانت اور سرچ انجن آپٹیمائزیشن کے ذریعے ویب سائٹ کی درجہ بندی اور حوالہ جات کو بہتر بنایا جاتا ہے۔"
        ),
        heading="اردو سرچ انجن آپٹیمائزیشن",
        path="Multilingual SEO > اردو سرچ انجن آپٹیمائزیشن",
        pos=0.9,
    )
    return [c1, c2, c3, c4]


def test_bm25_retriever_english_urdu_and_subsampling() -> None:
    chunks = _sample_corpus()
    bm25 = BM25Retriever(chunks, k1=1.5, b=0.75)
    assert isinstance(bm25, RetrieverProtocol)

    # English query matching chunk 0 (RRF)
    res_rrf = bm25.retrieve("What is Reciprocal Rank Fusion k=60 formula?", top_k=3)
    assert res_rrf[0][0] == str(chunks[0].chunk_id)
    assert res_rrf[0][1] > res_rrf[1][1]

    # Security query matching chunk 2 (SSRF)
    res_ssrf = bm25.retrieve("SSRF protection DNS 169.254.169.254 redirect hop", top_k=3)
    assert res_ssrf[0][0] == str(chunks[2].chunk_id)

    # Urdu query with Arabic Kaf/Yeh variants normalized to Urdu Keheh/Farsi Yeh
    arabic_variant_query = "مصنوعي ذہانت اور سرچ انجن آپٹيمائزيشن كے ذريعے"
    norm_q = normalize_urdu_text(arabic_variant_query)
    assert "\u0643" not in norm_q and "\u064a" not in norm_q
    tokens_ur = tokenize_for_bm25(arabic_variant_query)
    assert "اور" not in tokens_ur  # Urdu stopword removed

    res_urdu = bm25.retrieve(arabic_variant_query, top_k=2)
    assert res_urdu[0][0] == str(chunks[3].chunk_id)
    assert res_urdu[0][1] > 0.0

    # Pool subsampling check (exclude chunk 0)
    allowed = {str(chunks[1].chunk_id), str(chunks[2].chunk_id)}
    sub_res = bm25.retrieve("Reciprocal Rank Fusion", top_k=2, allowed_chunk_ids=allowed)
    assert all(cid in allowed for cid, _ in sub_res)


def test_dense_retriever_cosine_and_gaussian_noise() -> None:
    chunks = _sample_corpus()
    dense = DenseRetriever(chunks)
    assert isinstance(dense, RetrieverProtocol)

    top_hits = dense.retrieve("SQLite Write-Ahead Logging WAL busy timeout persistence", top_k=3)
    assert top_hits[0][0] == str(chunks[1].chunk_id)
    assert 0.0 <= top_hits[0][1] <= 1.0

    # Perturbed query embedding with sigma=0.01 remains L2-normalized and highly aligned
    rng = np.random.default_rng(42)
    clean_q = dense.encode_query("SQLite WAL mode persistence", noise_sigma=0.0)
    noisy_q = dense.encode_query("SQLite WAL mode persistence", noise_sigma=0.01, rng=rng)
    assert np.isclose(np.linalg.norm(noisy_q), 1.0, atol=1e-5)
    cos_alignment = float(np.dot(clean_q, noisy_q))
    assert cos_alignment > 0.95


def test_reciprocal_rank_fusion_exact_k60_math() -> None:
    list_bm25 = [("doc_A", 12.4), ("doc_consensus", 9.1), ("doc_C", 3.2)]
    list_dense = [("doc_B", 0.92), ("doc_consensus", 0.89), ("doc_A", 0.41)]

    raw_scores = compute_rrf_scores([list_bm25, list_dense], k=60, normalize=False)
    # doc_consensus is rank 2 in both lists: 1/(60+2) + 1/(60+2) = 2/62 = 0.032258
    expected_consensus = round(2.0 / 62.0, 6)
    # doc_A is rank 1 in bm25 and rank 3 in dense: 1/61 + 1/63 = 124/3843 = 0.032266
    expected_doc_a = round((1.0 / 61.0) + (1.0 / 63.0), 6)
    # doc_B is rank 1 in dense only: 1/61 = 0.016393
    expected_doc_b = round(1.0 / 61.0, 6)

    assert raw_scores["doc_consensus"] == expected_consensus
    assert raw_scores["doc_A"] == expected_doc_a
    assert raw_scores["doc_B"] == expected_doc_b

    # Normalized RRF where doc_top is rank 1 in both lists -> 1.0
    norm_scores = compute_rrf_scores(
        [[("doc_top", 10.0)], [("doc_top", 0.95)]],
        k=60,
        normalize=True,
    )
    assert norm_scores["doc_top"] == 1.0

    fused_top2 = reciprocal_rank_fusion([list_bm25, list_dense], k=60, top_k=2)
    assert len(fused_top2) == 2
    assert fused_top2[0][0] == "doc_A"
    assert fused_top2[1][0] == "doc_consensus"


def test_hybrid_retriever_all_four_modes_including_jev() -> None:
    chunks = _sample_corpus()
    hybrid = HybridRetriever(
        chunks=chunks,
        default_method=RetrievalMethod.HYBRID,
        enable_jev=True,
    )
    assert isinstance(hybrid, RetrieverProtocol)

    query = "How does SSRF protection block 169.254.169.254 cloud metadata on redirects?"
    target_ssrf_id = str(chunks[2].chunk_id)

    for mode in (
        RetrievalMethod.BM25,
        RetrievalMethod.DENSE,
        RetrievalMethod.HYBRID,
        RetrievalMethod.JEV,
    ):
        hits = hybrid.retrieve_detailed(query, top_k=3, method=mode)
        assert len(hits) == 3
        assert hits[0].chunk_id == target_ssrf_id
        assert hits[0].rank == 1
        assert hits[0].bm25_score > 0.0
        assert hits[0].dense_similarity > 0.0
        assert hits[0].hybrid_rrf_score > 0.0
        assert hits[0].jev_total_score is not None and hits[0].jev_total_score > 0.0
        assert 0.0 <= hits[0].jev_colbert_maxsim <= 1.0
        assert 0.0 <= hits[0].jev_context_drift <= 1.0
        assert len(hits[0].best_sentence_span) > 10


def test_ir_retrieval_metrics_mrr_ndcg_hit_precision_recall() -> None:
    retrieved = ["c_irrelevant", "c_rel_1", "c_other", "c_rel_2", "c_last"]
    relevant_set = {"c_rel_1", "c_rel_2"}

    # First relevant item is at rank 2 -> RR = 0.5
    assert reciprocal_rank(retrieved, relevant_set) == 0.5
    assert mean_reciprocal_rank([retrieved, ["c_rel_1"]], [relevant_set, relevant_set]) == 0.75

    assert hit_at_k(retrieved, relevant_set, k=1) == 0.0
    assert hit_at_k(retrieved, relevant_set, k=2) == 1.0
    assert precision_at_k(retrieved, relevant_set, k=4) == 0.5
    assert recall_at_k(retrieved, relevant_set, k=2) == 0.5
    assert recall_at_k(retrieved, relevant_set, k=4) == 1.0

    # Graded NDCG@5: ideal ordering puts grade 3 at rank 1 and grade 1 at rank 2 -> NDCG = 1.0
    graded = {"doc_best": 3.0, "doc_good": 1.0}
    assert ndcg_at_k(["doc_best", "doc_good", "doc_none"], graded, k=5) == 1.0
    suboptimal_ndcg = ndcg_at_k(["doc_good", "doc_best", "doc_none"], graded, k=5)
    assert 0.5 < suboptimal_ndcg < 1.0

    suite = evaluate_retrieval_run(retrieved, relevant_set)
    assert suite["mrr"] == 0.5
    assert suite["hit_at_5"] == 1.0
    assert suite["recall_at_5"] == 1.0

