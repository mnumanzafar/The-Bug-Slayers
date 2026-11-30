"""
Module 4 (B-04): RAG Evidence Formatter & Orchestration Engine.
Assembles GapEvidenceCard and EvidenceCollection contracts with competitor-grounded
passages, JEV Pillar 3 cross-modal visual OCR chunks, JEV Pillar 4 sub-span highlights,
faithfulness verification scores, and Gold Opportunity outlines.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Union
from uuid import UUID

from contracts.common import EvidenceLabel, GapType, RetrievalMethod
from contracts.core_schemas import (
    AuditConfig,
    ContentChunk,
    CoverageAuditResult,
    EvidenceCollection,
    EvidencePassage,
    GapEvidenceCard,
    GapItem,
    PageData,
    SubQuestion,
)
from core.coverage.coverage_checker import map_score_to_coverage_level
from core.coverage.opportunity_finder import build_gold_opportunity_outline
from core.embedder.bge_embedder import BGEEmbedder
from core.llm.provider_registry import LLMProviderRegistry
from core.rag_evidence.evidence_ranker import EvidenceRanker
from core.rag_evidence.evidence_retriever import EvidenceRetriever
from core.rag_evidence.faithfulness_checker import FaithfulnessChecker
from core.rag_evidence.relevance_checker import RelevanceChecker
from core.retrieval.interfaces import EmbeddingModelProtocol


class RAGEvidenceEngine:
    """
    End-to-end Module 4 RAG Evidence Engine (`B-04`).
    Produces an `EvidenceCollection` containing `GapEvidenceCard` items for every gap
    detected in Module 3.
    """

    def __init__(
        self,
        config: Optional[AuditConfig] = None,
        embedder: Optional[EmbeddingModelProtocol] = None,
        llm_registry: Optional[LLMProviderRegistry] = None,
        prefer_ragas: bool = False,
        prefer_nli: bool = False,
    ) -> None:
        self.config = config or AuditConfig()
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.llm_registry = llm_registry
        self.faithfulness_checker = FaithfulnessChecker(
            llm_registry=llm_registry,
            prefer_ragas=prefer_ragas,
            prefer_nli=prefer_nli,
        )
        self.relevance_checker = RelevanceChecker()
        self.ranker = EvidenceRanker(
            faithfulness_checker=self.faithfulness_checker,
            relevance_checker=self.relevance_checker,
        )

    def _build_competitor_grounded_outline(
        self,
        gap: GapItem,
        passages: Sequence[EvidencePassage],
    ) -> List[str]:
        """
        Build a structured outline grounded in the retrieved competitor passages.
        """
        outline: List[str] = [
            f"H2: {gap.sub_question_text}",
            "Direct Answer Capsule (40–60 words): Open immediately with an entity-dense, declarative answer.",
        ]
        if passages:
            top_p = passages[0]
            outline.append(
                f"Evidence Benchmark ({top_p.page_title} — {top_p.heading_path}): "
                f"Address key claim \"{top_p.best_matching_span[:160]}\""
            )
            has_visual = any(p.modality == "visual_ocr" for p in passages)
            if has_visual:
                outline.append(
                    "Visual/Diagram Parity: Include an architecture diagram or HTML comparison table "
                    "(competitor covers this via visual/infographic content)."
                )
        if gap.gap_type == GapType.TYPE_C:
            outline.append(
                "Structural Upgrade: Convert existing prose into a semantic HTML <table> or <ol>/<ul> "
                "and attach FAQPage / HowTo JSON-LD."
            )
        elif gap.gap_type == GapType.TYPE_D:
            outline.append(
                "Freshness & Verification Update: Replace outdated figures with current primary sources, "
                "explicit publication dates, and verifiable citations."
            )
        else:
            outline.append(
                "Supporting Evidence Table: Add quantitative benchmarks, citations, and concrete examples."
            )
        return outline

    def _build_recommendation_summary(
        self,
        gap: GapItem,
        passages: Sequence[EvidencePassage],
    ) -> str:
        """
        Synthesize an evidence-grounded recommendation summary for the GapEvidenceCard.
        """
        if gap.is_gold_opportunity or gap.gap_type == GapType.GOLD:
            return (
                f"Gold Opportunity (First-Mover Advantage): Neither target nor any analyzed competitor "
                f"answers '{gap.sub_question_text}' (best competitor score {gap.best_competitor_score:.2f}). "
                f"Publishing a dedicated H2 answer block with primary data and FAQPage JSON-LD positions "
                f"your page as the sole citation source for AI answer engines."
            )

        if not passages:
            return gap.recommended_action

        top_p = passages[0]
        modality_note = (
            " (extracted via Cross-Modal Visual OCR)"
            if top_p.modality == "visual_ocr"
            else ""
        )
        if gap.gap_type == GapType.TYPE_A:
            return (
                f"Type A Missing Subtopic: Top competitor '{top_p.page_title}' covers '{gap.sub_question_text}' "
                f"under '{top_p.heading_path}'{modality_note} (similarity {top_p.similarity_score:.2f}, "
                f"faithfulness {top_p.faithfulness_score:.2f}). Add a dedicated section addressing: "
                f"\"{top_p.best_matching_span[:180]}\"."
            )
        if gap.gap_type == GapType.TYPE_B:
            return (
                f"Type B Shallow Coverage: Target covers '{gap.sub_question_text}' only superficially "
                f"({gap.target_score:.2f} vs competitor {gap.best_competitor_score:.2f}). Expand depth "
                f"using competitor benchmark '{top_p.page_title}' ({top_p.heading_path}){modality_note} as reference."
            )
        if gap.gap_type == GapType.TYPE_C:
            return (
                f"Type C Unstructured Coverage: Target addresses '{gap.sub_question_text}' in prose but lacks "
                f"AI-extractable formatting. Restructure into a 40–60 word opening answer capsule + HTML table/list "
                f"matching benchmark '{top_p.page_title}'."
            )
        return (
            f"Type D Outdated/Unverified Coverage: Update claims for '{gap.sub_question_text}' with fresh "
            f"dated statistics and primary citations to surpass '{top_p.page_title}' ({top_p.heading_path})."
        )

    def build_evidence_collection(
        self,
        job_id: UUID,
        gap_report: Union[CoverageAuditResult, Sequence[GapItem]],
        reference_chunks: Sequence[ContentChunk],
        target_chunks: Optional[Sequence[ContentChunk]] = None,
        pages: Optional[Sequence[PageData]] = None,
        sub_questions: Optional[Sequence[SubQuestion]] = None,
        topic: str = "",
        top_k_passages: int = 5,
    ) -> EvidenceCollection:
        """
        Generate the complete Module 4 `EvidenceCollection` across all gaps in `gap_report`.
        """
        retriever = EvidenceRetriever(
            reference_chunks=reference_chunks,
            target_chunks=target_chunks,
            pages=pages,
            embedder=self.embedder,
            config=self.config,
        )

        gaps: Sequence[GapItem] = (
            gap_report.gaps
            if isinstance(gap_report, CoverageAuditResult)
            else list(gap_report)
        )
        active_method: RetrievalMethod = self.config.retrieval_method

        cards: List[GapEvidenceCard] = []
        all_faithfulness_scores: List[float] = []

        for gap in gaps:
            target_cov = float(gap.target_score)
            comp_cov = float(gap.best_competitor_score)

            if gap.is_gold_opportunity or gap.gap_type == GapType.GOLD:
                gold_outline = build_gold_opportunity_outline(
                    question_text=gap.sub_question_text,
                    topic=topic,
                )
                card = GapEvidenceCard(
                    sub_question_id=gap.sub_question_id,
                    sub_question_text=gap.sub_question_text,
                    gap_type=GapType.GOLD,
                    target_coverage=target_cov,
                    best_competitor_coverage=comp_cov,
                    passages=[],
                    recommendation_summary=self._build_recommendation_summary(gap, []),
                    suggested_outline=gold_outline,
                )
                cards.append(card)
                continue

            candidates = retriever.retrieve_candidates_for_gap(
                gap=gap,
                top_k=max(top_k_passages * 2, 8),
                method=active_method,
            )
            ranked_passages = self.ranker.rank_and_build_passages(
                job_id=job_id,
                gap=gap,
                candidates=candidates,
                page_title_resolver=retriever.resolve_page_title,
                retrieval_method=active_method,
                max_passages=top_k_passages,
            )

            for p in ranked_passages:
                all_faithfulness_scores.append(p.faithfulness_score)

            outline = self._build_competitor_grounded_outline(gap, ranked_passages)
            rec_summary = self._build_recommendation_summary(gap, ranked_passages)

            card = GapEvidenceCard(
                sub_question_id=gap.sub_question_id,
                sub_question_text=gap.sub_question_text,
                gap_type=gap.gap_type,
                target_coverage=target_cov,
                best_competitor_coverage=comp_cov,
                passages=ranked_passages,
                recommendation_summary=rec_summary,
                suggested_outline=outline,
            )
            cards.append(card)

        avg_faith = (
            round(float(sum(all_faithfulness_scores) / len(all_faithfulness_scores)), 4)
            if all_faithfulness_scores
            else 1.0
        )

        return EvidenceCollection(
            job_id=job_id,
            cards=cards,
            avg_faithfulness=avg_faith,
            evidence_label=EvidenceLabel.SIMULATED,
        )
