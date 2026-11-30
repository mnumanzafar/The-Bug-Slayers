"""
Module 4 (B-04): RAG Evidence Ranker.
Scores and ranks candidate competitor passages by combining retrieval similarity,
faithfulness verification, structural answer readiness, and JEV Pillar 4 sub-span matching.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple
from uuid import UUID, uuid4

import numpy as np

from contracts.common import EvidenceLabel, RetrievalMethod
from contracts.core_schemas import ContentChunk, EvidencePassage, GapItem
from core.rag_evidence.faithfulness_checker import FaithfulnessChecker
from core.rag_evidence.relevance_checker import RelevanceChecker
from core.retrieval.hybrid_retriever import HybridRetrievalHit


class EvidenceRanker:
    """
    Ranks candidate passages and builds validated EvidencePassage contracts.
    """

    def __init__(
        self,
        faithfulness_checker: Optional[FaithfulnessChecker] = None,
        relevance_checker: Optional[RelevanceChecker] = None,
    ) -> None:
        self.faithfulness_checker = faithfulness_checker or FaithfulnessChecker()
        self.relevance_checker = relevance_checker or RelevanceChecker()

    def rank_and_build_passages(
        self,
        job_id: UUID,
        gap: GapItem,
        candidates: Sequence[Tuple[ContentChunk, HybridRetrievalHit]],
        page_title_resolver,
        retrieval_method: RetrievalMethod = RetrievalMethod.HYBRID,
        max_passages: int = 5,
    ) -> List[EvidencePassage]:
        """
        Evaluate faithfulness, relevance, and JEV Pillar 4 sub-span highlight for each candidate,
        sort by composite evidence strength, and return up to `max_passages` EvidencePassage objects.
        """
        if not candidates:
            return []

        scored_items: List[Tuple[float, EvidencePassage]] = []

        for chunk, hit in candidates:
            base_sim = (
                hit.jev_total_score
                if hit.jev_total_score is not None
                else max(hit.dense_similarity, hit.hybrid_rrf_score)
            )
            relevance_score = self.relevance_checker.compute_relevance(
                sub_question_text=gap.sub_question_text,
                chunk=chunk,
                base_similarity=base_sim,
            )
            if relevance_score < self.relevance_checker.min_relevance_threshold:
                continue

            faith_res = self.faithfulness_checker.score_passage_faithfulness(
                sub_question_text=gap.sub_question_text,
                chunk_text=chunk.text,
                heading_path=chunk.heading_path or chunk.heading_text,
                base_similarity=relevance_score,
            )

            best_span = self.relevance_checker.extract_best_sentence_span(
                sub_question_text=gap.sub_question_text,
                chunk_text=chunk.text,
                existing_span=hit.best_sentence_span,
            )

            struct_bonus = 0.08 * chunk.features.structured_answer_density
            composite_rank_score = (
                0.50 * relevance_score + 0.42 * faith_res.score + struct_bonus
            )

            passage = EvidencePassage(
                evidence_id=uuid4(),
                job_id=job_id,
                sub_question_id=gap.sub_question_id,
                sub_question_text=gap.sub_question_text,
                gap_type=gap.gap_type,
                chunk_id=chunk.chunk_id,
                chunk_text=chunk.text,
                best_matching_span=best_span,
                source_url=chunk.source_url,
                page_title=str(page_title_resolver(chunk)),
                heading_path=chunk.heading_path or chunk.heading_text or "Section",
                similarity_score=round(float(np.clip(relevance_score, 0.0, 1.0)), 4),
                retrieval_method=retrieval_method,
                faithfulness_score=round(float(np.clip(faith_res.score, 0.0, 1.0)), 4),
                faithfulness_method=faith_res.method,
                modality=chunk.modality,
                rank=1,  # Assigned after sorting
                evidence_label=EvidenceLabel.SIMULATED,
            )
            scored_items.append((composite_rank_score, passage))

        scored_items.sort(key=lambda pair: (-pair[0], str(pair[1].chunk_id)))
        final_passages: List[EvidencePassage] = []
        for idx, (_score, p_obj) in enumerate(
            scored_items[: max(1, int(max_passages))], start=1
        ):
            p_obj.rank = idx
            final_passages.append(p_obj)

        return final_passages

