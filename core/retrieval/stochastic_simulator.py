"""
Stochastic Retrieval Simulator (Module 2 B-02, V-16, V-16b & methodology.md §1.2, §1.4, §1.5).
Executes N=10 simulation runs with:
  - Query variation generation (ORIGINAL, TEMPLATES, LLM_VARIATIONS, HYDE, FAN_OUT)
  - Isotropic Gaussian query embedding perturbation (sigma = 0.01)
  - 85% chunk pool subsampling per run (seeded for deterministic reproducibility)
  - Optional second-stage Cross-Encoder reranking
  - Full population of Features 21–28 on every ContentChunk
  - Canonical Rank-Weighted GEO_Score (with never-retrieved rank penalty K + 1)
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence
from uuid import UUID

import numpy as np

from contracts.common import EvidenceLabel
from contracts.core_schemas import (
    AuditConfig,
    ChunkRetrievalScore,
    ContentChunk,
    RetrievalAuditResult,
)
from core.chunker.chunk_features import populate_retrieval_and_jev_features
from core.retrieval.frequency_scorer import (
    ChunkSimulationStats,
    compute_baseline_chunk_quality_score,
    compute_geo_and_plain_retrieval_scores,
)
from core.retrieval.hybrid_retriever import HybridRetriever
from core.retrieval.interfaces import EmbeddingModelProtocol
from core.retrieval.query_generator import QueryGenerator
from core.retrieval.reranker import AEOReadinessScorer, CrossEncoderReranker


class StochasticRetrievalSimulator:
    """
    Runs the multi-query, noise-perturbed, pool-subsampled retrieval simulation
    and produces the complete Module 2 `RetrievalAuditResult`.
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        query_generator: Optional[QueryGenerator] = None,
        reranker: Optional[CrossEncoderReranker] = None,
    ) -> None:
        self.embedder = embedder
        self.query_generator = query_generator or QueryGenerator()
        self.reranker = reranker or CrossEncoderReranker()

    def run_audit(
        self,
        job_id: UUID,
        topic: str,
        chunks: Sequence[ContentChunk],
        config: Optional[AuditConfig] = None,
        custom_queries: Optional[Sequence[str]] = None,
    ) -> RetrievalAuditResult:
        """
        Execute N-run stochastic retrieval simulation over target + reference chunks,
        populate Features 21–28 in-place on all `chunks`, and return `RetrievalAuditResult`.
        """
        cfg = config or AuditConfig()
        all_chunks: List[ContentChunk] = list(chunks)
        target_chunks: List[ContentChunk] = [c for c in all_chunks if c.is_target]
        reference_chunks: List[ContentChunk] = [c for c in all_chunks if not c.is_target]

        n_runs = max(1, int(cfg.simulation_runs))
        top_k = max(1, int(cfg.top_k))

        if custom_queries and len(custom_queries) > 0:
            queries = [q.strip() for q in custom_queries if q and q.strip()]
            while len(queries) < n_runs:
                queries.append(queries[len(queries) % len(queries)])
            queries = queries[:n_runs]
        else:
            queries = self.query_generator.generate_queries(
                topic=topic,
                count=n_runs,
                mode=cfg.query_mode,
                language=cfg.language if cfg.language != "auto" else "en",
            )

        if not all_chunks:
            return RetrievalAuditResult(
                job_id=job_id,
                geo_score=0.0,
                plain_retrieval_frequency=0.0,
                simulation_runs=n_runs,
                top_k=top_k,
                retrieval_method=cfg.retrieval_method,
                scoring_mode="BASELINE",
                bluf_section_ratio=0.0,
                avg_direct_answer_score=0.0,
                structured_answer_readiness=0.0,
                query_variations=queries,
                chunk_scores=[],
                global_shap_importance=[],
                fix_suggestions=[],
                evidence_label=EvidenceLabel.SIMULATED,
            )

        retriever = HybridRetriever(
            chunks=all_chunks,
            embedder=self.embedder,
            bm25_k1=cfg.bm25_k1,
            bm25_b=cfg.bm25_b,
            rrf_k=cfg.rrf_k,
            default_method=cfg.retrieval_method,
            enable_jev=cfg.enable_jev,
        )

        all_ids = [str(c.chunk_id) for c in all_chunks]
        stats_map: Dict[str, ChunkSimulationStats] = {
            cid: ChunkSimulationStats(chunk_id=cid) for cid in all_ids
        }

        # First: evaluate canonical full-pool scores on the base topic query so every chunk
        # (even if never in top-K) gets accurate baseline BM25, Dense, RRF, and JEV scores.
        canonical_hits = retriever.retrieve_detailed(
            query=topic,
            top_k=len(all_chunks),
            method=cfg.retrieval_method,
            normalize_rrf=True,
        )
        for ch in canonical_hits:
            st = stats_map[ch.chunk_id]
            st.bm25_scores.append(ch.bm25_score)
            st.dense_scores.append(ch.dense_similarity)
            st.rrf_scores.append(ch.hybrid_rrf_score)
            if ch.jev_total_score is not None:
                st.jev_total_scores.append(ch.jev_total_score)
            st.jev_maxsim_scores.append(ch.jev_colbert_maxsim)
            st.jev_drift_scores.append(ch.jev_context_drift)

        # Second: Run N stochastic iterations (query variation + Gaussian noise + 85% pool subsample)
        master_rng = np.random.default_rng(cfg.random_seed)
        sample_size = max(1, int(round(cfg.pool_sample_ratio * len(all_ids))))
        sample_size = min(len(all_ids), sample_size)

        for run_idx in range(n_runs):
            q_text = queries[run_idx % len(queries)]
            if cfg. pool_sample_ratio < 1.0 and len(all_ids) > 1:
                sampled_indices = master_rng.choice(
                    len(all_ids), size=sample_size, replace=False
                )
                allowed_ids = {all_ids[int(i)] for i in sampled_indices}
            else:
                allowed_ids = set(all_ids)

            noisy_q_vec = retriever.dense.encode_query(
                q_text,
                noise_sigma=cfg.noise_sigma,
                rng=master_rng,
            )

            candidate_k = top_k * 3 if cfg.enable_reranker else top_k
            run_hits = retriever.retrieve_detailed(
                query=q_text,
                top_k=candidate_k,
                method=cfg.retrieval_method,
                query_embedding=noisy_q_vec,
                allowed_chunk_ids=allowed_ids,
                normalize_rrf=True,
            )

            if cfg.enable_reranker and run_hits:
                run_hits = self.reranker.rerank(
                    query=q_text,
                    hits=run_hits,
                    chunk_map=retriever.chunk_map,
                    top_k=top_k,
                )
            else:
                run_hits = run_hits[:top_k]

            for hit in run_hits:
                st = stats_map[hit.chunk_id]
                st.times_retrieved += 1
                st.ranks_observed.append(hit.rank)
                st.bm25_scores.append(hit.bm25_score)
                st.dense_scores.append(hit.dense_similarity)
                st.rrf_scores.append(hit.hybrid_rrf_score)
                if hit.jev_total_score is not None:
                    st.jev_total_scores.append(hit.jev_total_score)
                st.jev_maxsim_scores.append(hit.jev_colbert_maxsim)
                st.jev_drift_scores.append(hit.jev_context_drift)

        # Populate Features 21–28 in-place on every ContentChunk and build ChunkRetrievalScore list
        chunk_score_models: List[ChunkRetrievalScore] = []
        freq_by_id: Dict[str, float] = {}
        quality_by_id: Dict[str, float] = {}

        for chunk in all_chunks:
            cid = str(chunk.chunk_id)
            st = stats_map[cid]
            freq = st.retrieval_frequency(n_runs)
            avg_r = st.avg_rank(top_k)
            r_std = st.rank_consistency()
            m_bm25 = st.mean_bm25()
            m_dense = st.mean_dense()
            m_rrf = st.mean_rrf()
            m_jev_total = st.mean_jev_total()
            m_jev_maxsim = st.mean_jev_maxsim()
            m_jev_drift = st.mean_jev_drift()

            populate_retrieval_and_jev_features(
                features=chunk.features,
                bm25_score=m_bm25,
                dense_similarity=m_dense,
                hybrid_rrf_score=m_rrf,
                retrieval_frequency=freq,
                avg_rank=avg_r,
                rank_consistency=r_std,
                jev_colbert_maxsim=m_jev_maxsim,
                jev_context_drift=m_jev_drift,
            )

            base_quality = compute_baseline_chunk_quality_score(
                chunk=chunk,
                dense_similarity=m_dense,
            )
            freq_by_id[cid] = freq
            quality_by_id[cid] = base_quality

            chunk_score_models.append(
                ChunkRetrievalScore(
                    chunk_id=chunk.chunk_id,
                    page_id=chunk.page_id,
                    heading_text=chunk.heading_text or chunk.heading_path or "Section",
                    is_target=chunk.is_target,
                    retrieval_frequency=freq,
                    avg_rank=avg_r,
                    rank_consistency=r_std,
                    bm25_score=m_bm25,
                    dense_similarity=m_dense,
                    hybrid_rrf_score=m_rrf,
                    jev_total_score=m_jev_total,
                    jev_colbert_maxsim=m_jev_maxsim,
                    jev_context_drift=m_jev_drift,
                    quality_score=base_quality,
                    scoring_mode="BASELINE",
                    bluf_passed=bool(chunk.features.direct_answer_score >= 0.55),
                    direct_answer_score=chunk.features.direct_answer_score,
                    structured_answer_density=chunk.features.structured_answer_density,
                    shap_contributions=[],
                )
            )

        # Compute page-level GEO_Score (rank-weighted with K+1 penalty) & plain retrieval frequency
        scoring_pool = target_chunks if target_chunks else all_chunks
        geo_score, plain_freq = compute_geo_and_plain_retrieval_scores(
            target_chunks=scoring_pool,
            stats_by_chunk_id=stats_map,
            total_runs=n_runs,
            top_k=top_k,
        )

        # Compute AEO metrics & fix suggestions on target chunks
        bluf_ratio, avg_direct, structured_readiness = (
            AEOReadinessScorer.compute_page_aeo_metrics(scoring_pool)
        )
        fix_suggestions = AEOReadinessScorer.generate_chunk_fix_suggestions(
            target_chunks=scoring_pool,
            retrieval_frequencies=freq_by_id,
            chunk_quality_scores=quality_by_id,
            reference_chunks=reference_chunks,
        )

        return RetrievalAuditResult(
            job_id=job_id,
            geo_score=geo_score,
            plain_retrieval_frequency=plain_freq,
            simulation_runs=n_runs,
            top_k=top_k,
            retrieval_method=cfg.retrieval_method,
            scoring_mode="BASELINE",
            bluf_section_ratio=bluf_ratio,
            avg_direct_answer_score=avg_direct,
            structured_answer_readiness=structured_readiness,
            query_variations=queries,
            chunk_scores=chunk_score_models,
            global_shap_importance=[],
            fix_suggestions=fix_suggestions,
            conformal_interval=None,
            evidence_label=EvidenceLabel.SIMULATED,
        )

