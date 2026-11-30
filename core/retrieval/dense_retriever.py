"""
Dense Cosine Similarity Vector Retriever (Module 2 B-02, methodology.md §1.3.2).
Supports:
  - Precomputed L2-normalized chunk embedding matrix for sub-millisecond cosine scoring
  - Optional query embedding perturbation (Gaussian noise sigma=0.01) & pool subsampling (85%)
    for Stochastic Retrieval Simulation
  - BGEEmbedder / EmbeddingModelProtocol integration
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

from contracts.core_schemas import ContentChunk
from core.retrieval.interfaces import EmbeddingModelProtocol


def _l2_normalize_row(vec: np.ndarray) -> np.ndarray:
    arr = np.asarray(vec, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(arr))
    if norm > 1e-12:
        return arr / norm
    return arr


class DenseRetriever:
    """
    Dense Semantic Retriever using Cosine Similarity over L2-normalized embeddings.
    """

    def __init__(
        self,
        chunks: Sequence[ContentChunk],
        embedder: Optional[EmbeddingModelProtocol] = None,
        chunk_embeddings: Optional[Dict[str, np.ndarray]] = None,
    ) -> None:
        from core.embedder.bge_embedder import BGEEmbedder

        self.chunks: List[ContentChunk] = list(chunks)
        self.chunk_ids: List[str] = [str(c.chunk_id) for c in self.chunks]
        self.chunk_map: Dict[str, ContentChunk] = {str(c.chunk_id): c for c in self.chunks}
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()

        self.embeddings_by_id: Dict[str, np.ndarray] = {}
        if chunk_embeddings:
            for cid, vec in chunk_embeddings.items():
                self.embeddings_by_id[str(cid)] = _l2_normalize_row(vec)

        missing_chunks = [
            c for c in self.chunks if str(c.chunk_id) not in self.embeddings_by_id
        ]
        if missing_chunks:
            texts = [
                f"{c.heading_path} {c.heading_text}: {c.text}".strip()
                if (c.heading_path or c.heading_text)
                else c.text
                for c in missing_chunks
            ]
            mat = self.embedder.encode(texts)
            if mat.ndim == 1:
                mat = mat.reshape(1, -1)
            for c, row in zip(missing_chunks, mat):
                self.embeddings_by_id[str(c.chunk_id)] = _l2_normalize_row(row)

        if self.chunks:
            first_vec = self.embeddings_by_id[self.chunk_ids[0]]
            self.dimension = int(first_vec.shape[0])
            self.matrix = np.vstack(
                [self.embeddings_by_id[cid] for cid in self.chunk_ids]
            ).astype(np.float32)
        else:
            self.dimension = 384
            self.matrix = np.zeros((0, 384), dtype=np.float32)

    def encode_query(
        self,
        query: str,
        noise_sigma: float = 0.0,
        rng: Optional[np.random.Generator] = None,
    ) -> np.ndarray:
        """
        Encode a query string into an L2-normalized vector, optionally adding
        isotropic Gaussian noise N(0, sigma^2 I) and re-normalizing (methodology.md §1.4).
        """
        raw = self.embedder.encode(query)
        vec = _l2_normalize_row(raw)
        if noise_sigma > 0.0:
            gen = rng if rng is not None else np.random.default_rng()
            noise = gen.normal(loc=0.0, scale=float(noise_sigma), size=vec.shape).astype(
                np.float32
            )
            vec = _l2_normalize_row(vec + noise)
        return vec

    def score_all(
        self,
        query: str,
        query_embedding: Optional[np.ndarray] = None,
        allowed_chunk_ids: Optional[Set[str]] = None,
    ) -> Dict[str, float]:
        """
        Compute cosine similarity in [0.0, 1.0] between query and all chunks
        (or the subset in allowed_chunk_ids).
        """
        if not self.chunks:
            return {}
        q_vec = (
            _l2_normalize_row(query_embedding)
            if query_embedding is not None
            else self.encode_query(query)
        )
        raw_sims = np.dot(self.matrix, q_vec)
        scores: Dict[str, float] = {}
        for idx, cid in enumerate(self.chunk_ids):
            if allowed_chunk_ids is not None and cid not in allowed_chunk_ids:
                continue
            sim = float(np.clip(raw_sims[idx], 0.0, 1.0))
            scores[cid] = round(sim, 6)
        return scores

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        query_embedding: Optional[np.ndarray] = None,
        allowed_chunk_ids: Optional[Set[str]] = None,
    ) -> List[Tuple[str, float]]:
        """
        Retrieve top_k chunks sorted by descending cosine similarity.
        """
        scores = self.score_all(
            query=query,
            query_embedding=query_embedding,
            allowed_chunk_ids=allowed_chunk_ids,
        )
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        return ranked[: max(1, int(top_k))]
