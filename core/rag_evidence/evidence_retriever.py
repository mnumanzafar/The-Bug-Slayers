"""
Module 4 (B-04 & V-16b Pillar 3/4): RAG Evidence Retriever.
Retrieves top-5 competitor ContentChunk passages (including text and cross-modal visual_ocr chunks)
for each detected semantic content gap.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence
from uuid import UUID

from contracts.common import GapType, RetrievalMethod
from contracts.core_schemas import AuditConfig, ContentChunk, GapItem, PageData
from core.embedder.bge_embedder import BGEEmbedder
from core.retrieval.hybrid_retriever import HybridRetrievalHit, HybridRetriever
from core.retrieval.interfaces import EmbeddingModelProtocol


class EvidenceRetriever:
    """
    Retrieves candidate evidence passages from competitor/reference pages (and target page
    fallback for Type C Unstructured gaps when no references are provided).
    """

    def __init__(
        self,
        reference_chunks: Sequence[ContentChunk],
        target_chunks: Optional[Sequence[ContentChunk]] = None,
        pages: Optional[Sequence[PageData]] = None,
        embedder: Optional[EmbeddingModelProtocol] = None,
        config: Optional[AuditConfig] = None,
    ) -> None:
        self.config = config or AuditConfig()
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.reference_chunks: List[ContentChunk] = list(reference_chunks)
        self.target_chunks: List[ContentChunk] = list(target_chunks or [])

        self.page_title_by_id: Dict[UUID, str] = {}
        self.page_title_by_url: Dict[str, str] = {}
        if pages:
            for p in pages:
                self.page_title_by_id[p.page_id] = p.title or p.url
                self.page_title_by_url[p.url] = p.title or p.url
                self.page_title_by_url[p.final_url] = p.title or p.final_url

        self._ref_retriever: Optional[HybridRetriever] = (
            HybridRetriever(
                chunks=self.reference_chunks,
                embedder=self.embedder,
                bm25_k1=self.config.bm25_k1,
                bm25_b=self.config.bm25_b,
                rrf_k=self.config.rrf_k,
                default_method=self.config.retrieval_method,
                enable_jev=self.config.enable_jev,
            )
            if self.reference_chunks
            else None
        )
        self._target_retriever: Optional[HybridRetriever] = (
            HybridRetriever(
                chunks=self.target_chunks,
                embedder=self.embedder,
                bm25_k1=self.config.bm25_k1,
                bm25_b=self.config.bm25_b,
                rrf_k=self.config.rrf_k,
                default_method=self.config.retrieval_method,
                enable_jev=self.config.enable_jev,
            )
            if self.target_chunks
            else None
        )

    def resolve_page_title(self, chunk: ContentChunk) -> str:
        if chunk.page_id in self.page_title_by_id:
            return self.page_title_by_id[chunk.page_id]
        if chunk.source_url in self.page_title_by_url:
            return self.page_title_by_url[chunk.source_url]
        return chunk.heading_text or chunk.source_url

    def retrieve_candidates_for_gap(
        self,
        gap: GapItem,
        top_k: int = 5,
        method: Optional[RetrievalMethod] = None,
    ) -> List[tuple[ContentChunk, HybridRetrievalHit]]:
        """
        Retrieve up to `top_k` candidate (ContentChunk, HybridRetrievalHit) pairs for a GapItem.
        """
        if gap.is_gold_opportunity or gap.gap_type == GapType.GOLD:
            return []

        active_method = method or self.config.retrieval_method
        if self._ref_retriever is not None:
            hits = self._ref_retriever.retrieve_detailed(
                query=gap.sub_question_text,
                top_k=max(1, int(top_k)),
                method=active_method,
                normalize_rrf=True,
            )
            return [
                (self._ref_retriever.chunk_map[h.chunk_id], h)
                for h in hits
                if h.chunk_id in self._ref_retriever.chunk_map
            ]

        # Fallback for Type C Unstructured gaps when no competitor pages were supplied
        if gap.gap_type == GapType.TYPE_C and self._target_retriever is not None:
            hits = self._target_retriever.retrieve_detailed(
                query=gap.sub_question_text,
                top_k=max(1, int(top_k)),
                method=active_method,
                normalize_rrf=True,
            )
            return [
                (self._target_retriever.chunk_map[h.chunk_id], h)
                for h in hits
                if h.chunk_id in self._target_retriever.chunk_map
            ]

        return []

