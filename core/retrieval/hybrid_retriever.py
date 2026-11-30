"""
Unified Hybrid Retriever (Module 2 B-02 & V-16b JEV Engine).
Supports all four canonical retrieval modes:
  - RetrievalMethod.BM25: Okapi BM25 (k1=1.5, b=0.75)
  - RetrievalMethod.DENSE: BGE / Multilingual cosine similarity
  - RetrievalMethod.HYBRID: Reciprocal Rank Fusion (RRF, k=60) over BM25 + Dense
  - RetrievalMethod.JEV: 4-Pillar Joint Embedding Vector Engine (contextual + ColBERT MaxSim + RRF)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

from contracts.common import RetrievalMethod
from contracts.core_schemas import ContentChunk
from core.retrieval.bm25_retriever import BM25Retriever
from core.retrieval.dense_retriever import DenseRetriever
from core.retrieval.interfaces import (
    EmbeddingModelProtocol,
    encode_content_chunk_jev,
    score_query_against_chunk_jev,
)
from core.retrieval.jev_engine import JEVRepresentation, JointEmbeddingEngine
from core.retrieval.rrf import compute_rrf_scores


@dataclass
class HybridRetrievalHit:
    """Detailed per-chunk retrieval result across BM25, Dense, RRF, and JEV."""

    chunk_id: str
    rank: int
    primary_score: float
    bm25_score: float
    dense_similarity: float
    hybrid_rrf_score: float
    jev_total_score: Optional[float] = None
    jev_colbert_maxsim: float = 0.0
    jev_context_drift: float = 0.0
    best_sentence_span: str = ""


class HybridRetriever:
    """
    Combines BM25Retriever, DenseRetriever, Reciprocal Rank Fusion (k=60), and optional
    JointEmbeddingEngine (JEV 4-Pillar RAG) into a single unified interface.
    """

    def __init__(
        self,
        chunks: Sequence[ContentChunk],
        embedder: Optional[EmbeddingModelProtocol] = None,
        chunk_embeddings: Optional[Dict[str, np.ndarray]] = None,
        bm25_k1: float = 1.5,
        bm25_b: float = 0.75,
        rrf_k: int = 60,
        default_method: RetrievalMethod = RetrievalMethod.HYBRID,
        enable_jev: bool = False,
        jev_representations: Optional[Dict[str, JEVRepresentation]] = None,
    ) -> None:
        from core.embedder.bge_embedder import BGEEmbedder

        self.chunks: List[ContentChunk] = list(chunks)
        self.chunk_map: Dict[str, ContentChunk] = {str(c.chunk_id): c for c in self.chunks}
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.rrf_k = int(rrf_k)
        self.default_method = default_method
        self.enable_jev = enable_jev or (default_method == RetrievalMethod.JEV)

        self.bm25 = BM25Retriever(chunks=self.chunks, k1=bm25_k1, b=bm25_b)
        self.dense = DenseRetriever(
            chunks=self.chunks,
            embedder=self.embedder,
            chunk_embeddings=chunk_embeddings,
        )

        self.jev_engine: Optional[JointEmbeddingEngine] = None
        self.jev_reps: Dict[str, JEVRepresentation] = (
            dict(jev_representations) if jev_representations else {}
        )
        if self.enable_jev:
            self._ensure_jev_initialized()

    def _ensure_jev_initialized(self) -> None:
        if self.jev_engine is None:
            self.jev_engine = JointEmbeddingEngine(embedding_model=self.embedder)
        for chunk in self.chunks:
            cid = str(chunk.chunk_id)
            if cid not in self.jev_reps:
                self.jev_reps[cid] = encode_content_chunk_jev(self.jev_engine, chunk)

    def retrieve_detailed(
        self,
        query: str,
        top_k: int = 5,
        method: Optional[RetrievalMethod] = None,
        query_embedding: Optional[np.ndarray] = None,
        allowed_chunk_ids: Optional[Set[str]] = None,
        normalize_rrf: bool = False,
    ) -> List[HybridRetrievalHit]:
        """
        Execute retrieval and return detailed hits containing BM25, Dense, RRF, and JEV scores.
        """
        if not self.chunks:
            return []

        active_method = method or self.default_method
        pool_size = len(self.chunks)

        bm25_scores = self.bm25.score_all(query, allowed_chunk_ids=allowed_chunk_ids)
        dense_scores = self.dense.score_all(
            query,
            query_embedding=query_embedding,
            allowed_chunk_ids=allowed_chunk_ids,
        )

        bm25_ranked = sorted(bm25_scores.items(), key=lambda kv: (-kv[1], kv[0]))
        dense_ranked = sorted(dense_scores.items(), key=lambda kv: (-kv[1], kv[0]))

        rrf_raw_scores = compute_rrf_scores(
            [bm25_ranked[:pool_size], dense_ranked[:pool_size]],
            k=self.rrf_k,
            normalize=normalize_rrf,
        )

        jev_scores: Dict[str, float] = {}
        jev_maxsim: Dict[str, float] = {}
        jev_drift: Dict[str, float] = {}
        jev_spans: Dict[str, str] = {}

        if active_method == RetrievalMethod.JEV or self.enable_jev:
            self._ensure_jev_initialized()
            assert self.jev_engine is not None
            q_jev = self.jev_engine.encode_query_jev(query_id="q", query_text=query)
            for cid in bm25_scores.keys():
                chunk_obj = self.chunk_map[cid]
                c_jev = self.jev_reps[cid]
                res = score_query_against_chunk_jev(
                    self.jev_engine, q_jev, chunk_obj, c_jev
                )
                jev_scores[cid] = float(np.clip(res.jev_total_score, 0.0, 1.0))
                jev_maxsim[cid] = float(np.clip(res.colbert_maxsim_score, 0.0, 1.0))
                jev_drift[cid] = float(np.clip(res.context_drift, 0.0, 1.0))
                jev_spans[cid] = res.best_matching_span

        if active_method == RetrievalMethod.BM25:
            primary_map = bm25_scores
        elif active_method == RetrievalMethod.DENSE:
            primary_map = dense_scores
        elif active_method == RetrievalMethod.JEV:
            # Fuse RRF rank with JEV Tri-Modal score
            jev_ranked = sorted(jev_scores.items(), key=lambda kv: (-kv[1], kv[0]))
            rrf_with_jev = compute_rrf_scores(
                [bm25_ranked[:pool_size], dense_ranked[:pool_size], jev_ranked[:pool_size]],
                k=self.rrf_k,
                normalize=True,
            )
            primary_map = {
                cid: round(0.65 * jev_scores.get(cid, 0.0) + 0.35 * rrf_with_jev.get(cid, 0.0), 6)
                for cid in bm25_scores.keys()
            }
        else:
            primary_map = rrf_raw_scores

        sorted_ids = sorted(
            primary_map.keys(),
            key=lambda cid: (-primary_map[cid], -dense_scores.get(cid, 0.0), cid),
        )[: max(1, int(top_k))]

        hits: List[HybridRetrievalHit] = []
        for rank_idx, cid in enumerate(sorted_ids, start=1):
            hits.append(
                HybridRetrievalHit(
                    chunk_id=cid,
                    rank=rank_idx,
                    primary_score=round(primary_map[cid], 6),
                    bm25_score=round(bm25_scores.get(cid, 0.0), 6),
                    dense_similarity=round(dense_scores.get(cid, 0.0), 6),
                    hybrid_rrf_score=round(rrf_raw_scores.get(cid, 0.0), 6),
                    jev_total_score=(
                        round(jev_scores[cid], 6) if cid in jev_scores else None
                    ),
                    jev_colbert_maxsim=round(jev_maxsim.get(cid, 0.0), 6),
                    jev_context_drift=round(jev_drift.get(cid, 0.0), 6),
                    best_sentence_span=jev_spans.get(cid, ""),
                )
            )
        return hits

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        method: Optional[RetrievalMethod] = None,
        query_embedding: Optional[np.ndarray] = None,
        allowed_chunk_ids: Optional[Set[str]] = None,
    ) -> List[Tuple[str, float]]:
        """
        Satisfies RetrieverProtocol: returns [(chunk_id, primary_score), ...] up to top_k.
        """
        hits = self.retrieve_detailed(
            query=query,
            top_k=top_k,
            method=method,
            query_embedding=query_embedding,
            allowed_chunk_ids=allowed_chunk_ids,
        )
        return [(h.chunk_id, h.primary_score) for h in hits]
