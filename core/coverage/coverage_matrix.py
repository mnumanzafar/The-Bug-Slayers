"""
Module 3 (B-03): Content Coverage Matrix & Gap Audit Orchestrator (methodology.md §2.1–§2.4).
Builds the full SubQuestion x Page CoverageCell matrix, runs GapDetector (Types A, B, C, D + Gold),
computes importance-weighted Target Coverage Score (0–100) and Semantic Entity Coverage,
and returns a validated CoverageAuditResult.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence
from uuid import UUID

import numpy as np

from contracts.common import EvidenceLabel
from contracts.core_schemas import (
    AuditConfig,
    ContentChunk,
    CoverageAuditResult,
    CoverageCell,
    GapItem,
    PageData,
    SubQuestion,
)
from core.coverage.coverage_checker import CoverageChecker, PageSubQuestionCoverage
from core.coverage.gap_detector import GapDetector
from core.coverage.opportunity_finder import compute_semantic_entity_coverage
from core.embedder.bge_embedder import BGEEmbedder
from core.retrieval.interfaces import EmbeddingModelProtocol, encode_content_chunk_jev
from core.retrieval.jev_engine import JEVRepresentation, JointEmbeddingEngine
from core.topic_decomposer.decomposer import TopicDecomposer


class CoverageMatrixAnalyzer:
    """
    Executes the complete Module 3 Content Coverage & Semantic Gap Audit.
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        decomposer: Optional[TopicDecomposer] = None,
        config: Optional[AuditConfig] = None,
    ) -> None:
        self.config = config or AuditConfig()
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.decomposer = decomposer or TopicDecomposer(embedder=self.embedder)

    def run_coverage_audit(
        self,
        job_id: UUID,
        topic: str,
        target_page: PageData,
        chunks: Sequence[ContentChunk],
        reference_pages: Optional[Sequence[PageData]] = None,
        sub_questions: Optional[Sequence[SubQuestion]] = None,
        config: Optional[AuditConfig] = None,
    ) -> CoverageAuditResult:
        """
        Compute the SubQuestion x Page Coverage Matrix, detect all GapTypes (A, B, C, D, Gold),
        and return CoverageAuditResult.
        """
        cfg = config or self.config
        ref_pages = list(reference_pages) if reference_pages else []
        all_pages: List[PageData] = [target_page] + ref_pages

        # Resolve sub-questions (10–25)
        if sub_questions and len(sub_questions) > 0:
            resolved_questions = list(sub_questions)
        else:
            resolved_questions = self.decomposer.decompose(
                topic=topic,
                job_id=job_id,
                target_page=target_page,
                reference_pages=ref_pages,
                min_questions=10,
                max_questions=25,
                provider_name=cfg.llm_provider,
                language=cfg.language if cfg.language != "auto" else "en",
            )

        # Group chunks by page_id
        chunks_by_page: Dict[UUID, List[ContentChunk]] = {p.page_id: [] for p in all_pages}
        target_chunks: List[ContentChunk] = []
        reference_chunks: List[ContentChunk] = []

        for chunk in chunks:
            if chunk.page_id in chunks_by_page:
                chunks_by_page[chunk.page_id].append(chunk)
            elif chunk.is_target:
                chunks_by_page[target_page.page_id].append(chunk)
            if chunk.is_target or chunk.page_id == target_page.page_id:
                target_chunks.append(chunk)
            else:
                reference_chunks.append(chunk)

        # Precompute chunk embeddings once for fast matrix evaluation
        chunk_embeddings: Dict[str, np.ndarray] = {}
        if chunks:
            composite_texts = [
                f"{c.heading_path} {c.heading_text}: {c.text}".strip()
                if (c.heading_path or c.heading_text)
                else c.text
                for c in chunks
            ]
            mat = np.asarray(self.embedder.encode(composite_texts), dtype=np.float32)
            if mat.ndim == 1:
                mat = mat.reshape(1, -1)
            for c, row in zip(chunks, mat):
                chunk_embeddings[str(c.chunk_id)] = row

        # Precompute question embeddings once
        q_texts = [q.text for q in resolved_questions]
        q_mat = (
            np.asarray(self.embedder.encode(q_texts), dtype=np.float32)
            if q_texts
            else np.zeros((0, 384), dtype=np.float32)
        )
        if q_mat.ndim == 1 and q_texts:
            q_mat = q_mat.reshape(1, -1)

        jev_engine: Optional[JointEmbeddingEngine] = None
        jev_reps: Dict[str, JEVRepresentation] = {}
        if cfg.enable_jev and chunks:
            jev_engine = JointEmbeddingEngine(embedding_model=self.embedder)
            for c in chunks:
                jev_reps[str(c.chunk_id)] = encode_content_chunk_jev(jev_engine, c)

        checker = CoverageChecker(embedder=self.embedder, config=cfg)
        detector = GapDetector(config=cfg)

        matrix_cells: List[CoverageCell] = []
        detected_gaps: List[GapItem] = []

        weighted_target_sum = 0.0
        total_q_weight = 0.0

        for q_idx, sq in enumerate(resolved_questions):
            q_vec = q_mat[q_idx] if q_idx < len(q_mat) else None

            # Evaluate target page coverage
            t_cov = checker.score_question_against_chunks(
                sub_question=sq,
                page_chunks=chunks_by_page.get(target_page.page_id, []),
                page_id=target_page.page_id,
                page_url=target_page.final_url or target_page.url,
                is_target=True,
                query_embedding=q_vec,
                chunk_embeddings=chunk_embeddings,
                jev_engine=jev_engine,
                jev_reps=jev_reps,
            )

            # Evaluate all reference pages
            ref_covs: List[PageSubQuestionCoverage] = []
            for rp in ref_pages:
                r_cov = checker.score_question_against_chunks(
                    sub_question=sq,
                    page_chunks=chunks_by_page.get(rp.page_id, []),
                    page_id=rp.page_id,
                    page_url=rp.final_url or rp.url,
                    is_target=False,
                    query_embedding=q_vec,
                    chunk_embeddings=chunk_embeddings,
                    jev_engine=jev_engine,
                    jev_reps=jev_reps,
                )
                ref_covs.append(r_cov)

            # Classify gap (Type A, B, C, D, or Gold)
            gap_item = detector.classify_sub_question_gap(
                sub_question=sq,
                target_cov=t_cov,
                ref_covs=ref_covs,
            )
            if gap_item is not None:
                detected_gaps.append(gap_item)

            # Append Target CoverageCell
            matrix_cells.append(
                CoverageCell(
                    sub_question_id=sq.sub_question_id,
                    sub_question_text=sq.text,
                    page_id=t_cov.page_id,
                    page_url=t_cov.page_url,
                    is_target=True,
                    coverage_score=t_cov.coverage_score,
                    mean_top3_similarity=t_cov.mean_top3_similarity,
                    coverage_level=t_cov.coverage_level,
                    best_matching_chunk_id=t_cov.best_matching_chunk_id,
                    best_matching_similarity=t_cov.best_matching_similarity,
                    gap_type=gap_item.gap_type if gap_item else None,
                    is_gold_opportunity=bool(
                        gap_item.is_gold_opportunity if gap_item else False
                    ),
                )
            )

            # Append Reference CoverageCells
            for r_cov in ref_covs:
                matrix_cells.append(
                    CoverageCell(
                        sub_question_id=sq.sub_question_id,
                        sub_question_text=sq.text,
                        page_id=r_cov.page_id,
                        page_url=r_cov.page_url,
                        is_target=False,
                        coverage_score=r_cov.coverage_score,
                        mean_top3_similarity=r_cov.mean_top3_similarity,
                        coverage_level=r_cov.coverage_level,
                        best_matching_chunk_id=r_cov.best_matching_chunk_id,
                        best_matching_similarity=r_cov.best_matching_similarity,
                        gap_type=None,
                        is_gold_opportunity=False,
                    )
                )

            w_q = float(sq.importance_weight)
            weighted_target_sum += w_q * t_cov.coverage_score
            total_q_weight += w_q

        sorted_gaps = detector.sort_gaps(detected_gaps)
        gold_count = sum(1 for g in sorted_gaps if g.is_gold_opportunity)

        page_coverage_score = (
            round(
                float(
                    np.clip((weighted_target_sum / max(total_q_weight, 1e-9)) * 100.0, 0.0, 100.0)
                ),
                2,
            )
            if total_q_weight > 0.0
            else 0.0
        )

        entity_ratio, missing_ents = compute_semantic_entity_coverage(
            target_chunks=target_chunks,
            reference_chunks=reference_chunks,
        )

        return CoverageAuditResult(
            job_id=job_id,
            coverage_score=page_coverage_score,
            sub_questions=resolved_questions,
            matrix_cells=matrix_cells,
            gaps=sorted_gaps,
            gold_opportunities_count=gold_count,
            entity_coverage_ratio=entity_ratio,
            missing_entities=missing_ents,
            evidence_label=EvidenceLabel.SIMULATED,
        )

