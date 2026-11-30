"""
Module 3 (B-03): Semantic Content Coverage Scorer (methodology.md §2.2 & §2.3).
For every sub-question Q and page P:
  1. Scores all chunks on page P against Q (using Dense cosine similarity + lexical concept alignment,
     or JEV Tri-Modal similarity when enable_jev=True).
  2. Retrieves the Top-3 chunks on page P.
  3. Coverage(Q, P) = max_{c in Top3(P)} Similarity(Q, c)
  4. Also records mean_{c in Top3(P)} Similarity(Q, c) for Type C Unstructured Gap detection.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence
from uuid import UUID

import numpy as np

from contracts.common import CoverageLevel
from contracts.core_schemas import AuditConfig, ContentChunk, SubQuestion
from core.chunker.chunk_features import STOPWORDS_EN, split_words
from core.embedder.bge_embedder import BGEEmbedder
from core.retrieval.interfaces import (
    EmbeddingModelProtocol,
    encode_content_chunk_jev,
    score_query_against_chunk_jev,
)
from core.retrieval.jev_engine import JEVRepresentation, JointEmbeddingEngine


@dataclass
class PageSubQuestionCoverage:
    """Intermediate coverage evaluation for a single (SubQuestion, Page) pair."""

    sub_question_id: UUID
    sub_question_text: str
    page_id: UUID
    page_url: str
    is_target: bool
    coverage_score: float
    mean_top3_similarity: float
    coverage_level: CoverageLevel
    best_matching_chunk_id: Optional[UUID]
    best_matching_similarity: float
    top3_chunk_ids: List[UUID]
    top3_similarities: List[float]


def map_score_to_coverage_level(
    score: float,
    strong_threshold: float = 0.80,
    partial_threshold: float = 0.65,
    weak_threshold: float = 0.50,
) -> CoverageLevel:
    """
    Map continuous similarity score in [0.0, 1.0] to discrete CoverageLevel (methodology.md §2.3):
      - >= 0.80: STRONG
      - >= 0.65: PARTIAL
      - >= 0.50: WEAK
      - <  0.50: NONE
    """
    val = float(score)
    if val >= strong_threshold:
        return CoverageLevel.STRONG
    if val >= partial_threshold:
        return CoverageLevel.PARTIAL
    if val >= weak_threshold:
        return CoverageLevel.WEAK
    return CoverageLevel.NONE


def _content_tokens(text: str) -> set[str]:
    return {
        w.lower()
        for w in split_words(text or "")
        if len(w) > 2 and w.lower() not in STOPWORDS_EN
    }


def _l2_unit(vec: np.ndarray) -> np.ndarray:
    arr = np.asarray(vec, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(arr))
    return (arr / norm) if norm > 1e-12 else arr


class CoverageChecker:
    """
    Evaluates sub-question semantic coverage across a page's ContentChunk list.
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        config: Optional[AuditConfig] = None,
    ) -> None:
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.config = config or AuditConfig()

    def score_question_against_chunks(
        self,
        sub_question: SubQuestion,
        page_chunks: Sequence[ContentChunk],
        page_id: UUID,
        page_url: str,
        is_target: bool,
        query_embedding: Optional[np.ndarray] = None,
        chunk_embeddings: Optional[Dict[str, np.ndarray]] = None,
        jev_engine: Optional[JointEmbeddingEngine] = None,
        jev_reps: Optional[Dict[str, JEVRepresentation]] = None,
    ) -> PageSubQuestionCoverage:
        """
        Compute Top-3 chunk similarities on `page_chunks` for `sub_question`
        and return `PageSubQuestionCoverage`.
        """
        if not page_chunks:
            return PageSubQuestionCoverage(
                sub_question_id=sub_question.sub_question_id,
                sub_question_text=sub_question.text,
                page_id=page_id,
                page_url=page_url,
                is_target=is_target,
                coverage_score=0.0,
                mean_top3_similarity=0.0,
                coverage_level=CoverageLevel.NONE,
                best_matching_chunk_id=None,
                best_matching_similarity=0.0,
                top3_chunk_ids=[],
                top3_similarities=[],
            )

        q_text = sub_question.text
        q_vec = (
            _l2_unit(query_embedding)
            if query_embedding is not None
            else _l2_unit(self.embedder.encode(q_text))
        )
        q_tokens = _content_tokens(q_text)

        use_jev = bool(self.config.enable_jev and jev_engine is not None)
        q_jev = (
            jev_engine.encode_query_jev(
                query_id=str(sub_question.sub_question_id),
                query_text=q_text,
            )
            if use_jev and jev_engine is not None
            else None
        )

        scored_chunks: List[tuple[float, UUID]] = []
        for chunk in page_chunks:
            cid_str = str(chunk.chunk_id)
            if chunk_embeddings and cid_str in chunk_embeddings:
                c_vec = _l2_unit(chunk_embeddings[cid_str])
            else:
                composite = (
                    f"{chunk.heading_path} {chunk.heading_text}: {chunk.text}".strip()
                    if (chunk.heading_path or chunk.heading_text)
                    else chunk.text
                )
                c_vec = _l2_unit(self.embedder.encode(composite))

            dense_sim = float(np.clip(np.dot(q_vec, c_vec), 0.0, 1.0))

            # Directional keyword recall for deterministic embedding calibration
            c_tokens = _content_tokens(
                f"{chunk.heading_path} {chunk.heading_text} {chunk.text}"
            )
            kw_recall = (
                len(q_tokens & c_tokens) / float(len(q_tokens))
                if q_tokens
                else 0.0
            )
            calibrated_sim = max(dense_sim, 0.45 * dense_sim + 0.55 * kw_recall)

            if use_jev and jev_engine is not None and q_jev is not None:
                c_jev = (
                    jev_reps[cid_str]
                    if (jev_reps and cid_str in jev_reps)
                    else encode_content_chunk_jev(jev_engine, chunk)
                )
                jev_res = score_query_against_chunk_jev(
                    jev_engine, q_jev, chunk, c_jev
                )
                jev_sim = float(np.clip(jev_res.jev_total_score, 0.0, 1.0))
                final_sim = max(calibrated_sim, jev_sim)
            else:
                final_sim = calibrated_sim

            scored_chunks.append((round(float(np.clip(final_sim, 0.0, 1.0)), 4), chunk.chunk_id))

        # Sort descending by similarity, tie-break by chunk_id hex
        scored_chunks.sort(key=lambda pair: (-pair[0], str(pair[1])))
        top3 = scored_chunks[:3]

        max_sim = top3[0][0]
        best_chunk_id = top3[0][1]
        mean_top3 = round(float(np.mean([s for s, _ in top3])), 4)
        level = map_score_to_coverage_level(
            score=max_sim,
            strong_threshold=self.config.coverage_threshold_strong,
            partial_threshold=self.config.coverage_threshold_partial,
            weak_threshold=self.config.coverage_threshold_weak,
        )

        return PageSubQuestionCoverage(
            sub_question_id=sub_question.sub_question_id,
            sub_question_text=sub_question.text,
            page_id=page_id,
            page_url=page_url,
            is_target=is_target,
            coverage_score=max_sim,
            mean_top3_similarity=mean_top3,
            coverage_level=level,
            best_matching_chunk_id=best_chunk_id,
            best_matching_similarity=max_sim,
            top3_chunk_ids=[cid for _, cid in top3],
            top3_similarities=[s for s, _ in top3],
        )

