"""
Unit tests for Phase 7 — Module 2 (Part B): Stochastic Simulator, JEV Integration & AEO Scorers.
Covers:
  - QueryGenerator across ORIGINAL, TEMPLATES, LLM_VARIATIONS, HYDE, and FAN_OUT (EN, UR, Roman UR)
  - Canonical Rank-Weighted GEO_Score (methodology.md §1.5) & Never-Retrieved Penalty Rank (K + 1)
  - Baseline Chunk Quality Scorer (methodology.md §3.2)
  - CrossEncoderReranker & AEOReadinessScorer (BLUF, Direct Answer §5.1, Structured Readiness §5.2, Fix Suggestions §3.4)
  - Full N=10 StochasticRetrievalSimulator populating Features 21–28 on ContentChunk
"""
from __future__ import annotations

from uuid import uuid4

from contracts.common import EvidenceLabel, QueryGenerationMode, RetrievalMethod
from contracts.core_schemas import AuditConfig, ContentChunk
from core.chunker.chunk_features import extract_chunk_features_1_to_20
from core.embedder import BGEEmbedder
from core.retrieval import (
    AEOReadinessScorer,
    ChunkSimulationStats,
    CrossEncoderReranker,
    QueryGenerator,
    StochasticRetrievalSimulator,
    compute_baseline_chunk_quality_score,
    compute_geo_and_plain_retrieval_scores,
)


def _build_chunk(
    text: str,
    heading: str,
    path: str,
    pos: float = 0.0,
    is_target: bool = True,
    has_list: bool = False,
    has_table: bool = False,
) -> ContentChunk:
    cid = uuid4()
    pid = uuid4()
    feats = extract_chunk_features_1_to_20(
        chunk_text=text,
        heading_text=heading,
        heading_depth=2,
        heading_path=path,
        position_ratio=pos,
        has_list=has_list,
        has_table=has_table,
        topic="Zero Trust RAG Security",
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
        has_list=has_list,
        has_table=has_table,
        content_hash=cid.hex + cid.hex,
        chroma_id=f"chunk_{cid.hex[:12]}",
        source_url="https://acme.ai/rag-security" if is_target else "https://competitor.ai/rag",
        is_target=is_target,
        features=feats,
    )


def test_query_generator_all_five_modes_and_multilingual() -> None:
    qgen = QueryGenerator(
        llm_variation_fn=lambda topic, n, lang: [f"LLM custom query {i} for {topic}" for i in range(n)]
    )

    orig = qgen.generate_queries("Zero Trust RAG", count=5, mode=QueryGenerationMode.ORIGINAL)
    assert len(orig) == 5
    assert all(q == "Zero Trust RAG" for q in orig)

    tmpls_en = qgen.generate_queries("Zero Trust RAG", count=10, mode=QueryGenerationMode.TEMPLATES, language="en")
    assert len(tmpls_en) == 10
    assert len(set(tmpls_en)) == 10

    tmpls_ur = qgen.generate_queries("مصنوعی ذہانت", count=6, mode=QueryGenerationMode.TEMPLATES, language="ur")
    assert len(tmpls_ur) == 6
    assert any("کیا ہے" in q for q in tmpls_ur)

    tmpls_roman = qgen.generate_queries("Zero Trust RAG", count=6, mode=QueryGenerationMode.TEMPLATES, language="roman_ur")
    assert len(tmpls_roman) == 6
    assert any("kya hai" in q for q in tmpls_roman)

    llm_qs = qgen.generate_queries("Zero Trust RAG", count=4, mode=QueryGenerationMode.LLM_VARIATIONS)
    assert len(llm_qs) == 4
    assert all(q.startswith("LLM custom query") for q in llm_qs)

    hyde_qs = qgen.generate_queries("Zero Trust RAG", count=4, mode=QueryGenerationMode.HYDE)
    assert len(hyde_qs) == 4
    assert all("is defined as a production architecture" in q for q in hyde_qs)

    fanout_qs = qgen.generate_queries("Zero Trust RAG", count=6, mode=QueryGenerationMode.FAN_OUT)
    assert len(fanout_qs) == 6
    assert any("benchmarks" in q for q in fanout_qs)


def test_geo_score_rank_weighted_and_never_retrieved_penalty() -> None:
    c_retrieved = _build_chunk(
        text="Zero Trust RAG Security is defined as a deterministic cryptographic access control framework.",
        heading="What is Zero Trust RAG Security?",
        path="Guide > What is Zero Trust RAG Security?",
        pos=0.1,
        has_list=True,
    )
    c_unretrieved = _build_chunk(
        text="It also helps teams manage general administrative settings in the dashboard.",
        heading="General Notes",
        path="Guide > General Notes",
        pos=0.9,
        has_list=False,
    )

    id1 = str(c_retrieved.chunk_id)
    id2 = str(c_unretrieved.chunk_id)

    # Suppose N=10, K=5:
    # c_retrieved was retrieved in all 10 runs at rank 1 -> Frequency=1.0, Rank=1.0 (weight 1/1 = 1.0)
    # c_unretrieved was retrieved in 0 runs -> Frequency=0.0, Penalty Rank = K+1 = 6.0 (weight 1/6)
    st1 = ChunkSimulationStats(chunk_id=id1, times_retrieved=10, ranks_observed=[1] * 10)
    st2 = ChunkSimulationStats(chunk_id=id2, times_retrieved=0, ranks_observed=[])

    assert st1.avg_rank(top_k=5) == 1.0
    assert st1.rank_consistency() == 0.0
    assert st2.avg_rank(top_k=5) == 6.0  # K + 1 penalty

    geo_score, plain_freq = compute_geo_and_plain_retrieval_scores(
        target_chunks=[c_retrieved, c_unretrieved],
        stats_by_chunk_id={id1: st1, id2: st2},
        total_runs=10,
        top_k=5,
    )
    # Expected GEO_Score = 100 * (1.0 * 1.0 + 0.0 * (1/6)) / (1.0 + 1/6) = 100 * (1 / (7/6)) = 85.71
    assert geo_score == 85.71
    # Expected Plain Retrieval Frequency = 100 * (1.0 + 0.0) / 2 = 50.0%
    assert plain_freq == 50.0

    # Baseline quality score check (methodology.md §3.2)
    q_high = compute_baseline_chunk_quality_score(c_retrieved, dense_similarity=0.90)
    q_low = compute_baseline_chunk_quality_score(c_unretrieved, dense_similarity=0.25)
    assert 0.0 <= q_low < q_high <= 1.0


def test_aeo_readiness_scorer_and_cross_encoder_reranker() -> None:
    embedder = BGEEmbedder()
    c_strong = _build_chunk(
        text=(
            "Zero Trust RAG Security is defined as an identity-aware retrieval architecture that filters "
            "vector chunks prior to LLM synthesis.\n- Enforces chunk ACLs\n- Prevents SSRF leaks"
        ),
        heading="What is Zero Trust RAG Security?",
        path="Security > What is Zero Trust RAG Security?",
        pos=0.1,
        has_list=True,
    )
    c_weak = _build_chunk(
        text=(
            "It might be useful in various situations where organizations are thinking about different ways "
            "to handle their internal systems over time without clear boundaries or specific metrics."
        ),
        heading="Misc",
        path="Security > Misc",
        pos=0.8,
        has_list=False,
    )
    c_comp = _build_chunk(
        text="Zero Trust RAG Security enforces strict RBAC and ABAC policies at the vector index layer.",
        heading="Competitor Zero Trust RAG Overview",
        path="Competitor > Overview",
        pos=0.1,
        is_target=False,
        has_list=True,
    )

    bluf_ratio, avg_direct, struct_ready = AEOReadinessScorer.compute_page_aeo_metrics([c_strong, c_weak])
    assert 0.0 <= bluf_ratio <= 1.0
    assert 0.0 < avg_direct <= 1.0
    assert struct_ready == 0.5  # c_strong has list/definition, c_weak has neither

    da_query = AEOReadinessScorer.compute_direct_answer_score_for_query(
        query="What is Zero Trust RAG Security?",
        target_chunks=[c_strong, c_weak],
        embedder=embedder,
    )
    assert da_query > 0.50

    fixes = AEOReadinessScorer.generate_chunk_fix_suggestions(
        target_chunks=[c_strong, c_weak],
        retrieval_frequencies={str(c_strong.chunk_id): 0.9, str(c_weak.chunk_id): 0.1},
        chunk_quality_scores={str(c_strong.chunk_id): 0.85, str(c_weak.chunk_id): 0.30},
        reference_chunks=[c_comp],
    )
    assert len(fixes) >= 1
    assert fixes[0].chunk_id == c_weak.chunk_id
    assert fixes[0].competitor_evidence is not None
    assert fixes[0].evidence_label == EvidenceLabel.SIMULATED

    reranker = CrossEncoderReranker()
    s_strong = reranker.score_pair("What is Zero Trust RAG Security?", c_strong, base_dense_sim=0.85)
    s_weak = reranker.score_pair("What is Zero Trust RAG Security?", c_weak, base_dense_sim=0.30)
    assert s_strong > s_weak


def test_stochastic_retrieval_simulator_end_to_end_populates_features_21_to_28() -> None:
    job_id = uuid4()
    c1 = _build_chunk(
        text=(
            "Zero Trust RAG Security is defined as a cryptographic access control architecture for vector "
            "databases, hybrid BM25 + dense RRF retrieval, and enterprise LLM synthesis pipelines."
        ),
        heading="What is Zero Trust RAG Security?",
        path="Guide > What is Zero Trust RAG Security?",
        pos=0.1,
        is_target=True,
        has_list=True,
    )
    c2 = _build_chunk(
        text=(
            "Stochastic retrieval simulation evaluates 10 query variations with Gaussian noise sigma=0.01 "
            "and 85% chunk pool subsampling to measure citation stability."
        ),
        heading="Stochastic Retrieval Simulation",
        path="Guide > Stochastic Retrieval Simulation",
        pos=0.4,
        is_target=True,
        has_list=False,
    )
    c3 = _build_chunk(
        text=(
            "Competitor benchmark showing 99.4% unauthorized chunk filtering using ColBERT MaxSim late interaction."
        ),
        heading="Competitor Vector Security Benchmarks",
        path="Competitor > Benchmarks",
        pos=0.2,
        is_target=False,
        has_list=True,
    )

    chunks = [c1, c2, c3]
    cfg = AuditConfig(
        retrieval_method=RetrievalMethod.JEV,
        query_mode=QueryGenerationMode.TEMPLATES,
        simulation_runs=10,
        top_k=2,
        noise_sigma=0.01,
        pool_sample_ratio=0.85,
        random_seed=42,
        enable_jev=True,
        enable_reranker=True,
    )

    sim = StochasticRetrievalSimulator()
    audit_res = sim.run_audit(
        job_id=job_id,
        topic="Zero Trust RAG Security",
        chunks=chunks,
        config=cfg,
    )

    assert audit_res.job_id == job_id
    assert audit_res.simulation_runs == 10
    assert audit_res.top_k == 2
    assert audit_res.retrieval_method == RetrievalMethod.JEV
    assert len(audit_res.query_variations) == 10
    assert len(audit_res.chunk_scores) == 3
    assert 0.0 < audit_res.geo_score <= 100.0
    assert 0.0 < audit_res.plain_retrieval_frequency <= 100.0
    assert audit_res.evidence_label == EvidenceLabel.SIMULATED

    # Verify Features 21–28 are populated in-place on all ContentChunk instances
    for ch in chunks:
        f = ch.features
        assert f.bm25_score >= 0.0
        assert 0.0 < f.dense_similarity <= 1.0
        assert 0.0 < f.hybrid_rrf_score <= 1.0
        assert 0.0 <= f.retrieval_frequency <= 1.0
        assert 1.0 <= f.avg_rank <= 3.0  # top_k=2 -> max penalty rank is K+1 = 3.0
        assert f.rank_consistency >= 0.0
        assert 0.0 < f.jev_colbert_maxsim <= 1.0
        assert 0.0 < f.jev_context_drift <= 1.0

