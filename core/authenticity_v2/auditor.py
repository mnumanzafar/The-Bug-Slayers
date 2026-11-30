"""
Module 16 — Content Authenticity v2 Auditor (V-04, V-05, V-06, V-53, V-55, V-56).
Assembles signals S1–S7, the AI-likeness band, Information Gain, the Generic Content Score,
the entity graph and expert-interview questions into AuthenticityV2Result, and aggregates
page results into the site-level band distribution.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Sequence
from uuid import UUID

from contracts.common import AILikenessBand, EvidenceLabel
from contracts.core_schemas import ContentChunk
from contracts.v2_schemas import AILikenessSignals, AuthenticityV2Result
from core.authenticity_v2.calibration import AILikenessCalibrator
from core.authenticity_v2.entity_graph_and_questions import (
    build_entity_graph,
    generate_expert_interview_questions,
)
from core.authenticity_v2.signals_and_scoring import (
    classify_ai_likeness_band,
    compute_generic_content_score,
    compute_s1_predictability,
    compute_s2_burstiness_low_variance,
    compute_s3_low_lexical_diversity,
    compute_s4_stock_phrase_density,
    compute_s5_template_skeleton_similarity,
    compute_s6_first_hand_evidence_absence,
    compute_section_information_gains,
    _tokenize_words,
)
from core.retrieval.interfaces import EmbeddingModelProtocol

SUPPORTED_BAND_LANGUAGES = {"en", "ur"}
TEMPLATE_SIMILARITY_THRESHOLD = 0.70
MAX_EVIDENCE_SENTENCES = 5


@dataclass
class SiteAuthenticityDistribution:
    """Site-level view: band distribution and template-skeleton similarity share (V-06)."""

    pages_total: int
    band_counts: Dict[str, int] = field(default_factory=dict)
    band_shares: Dict[str, float] = field(default_factory=dict)
    template_similar_share: float = 0.0
    template_similar_page_ids: List[UUID] = field(default_factory=list)
    mean_generic_content_score: float = 0.0


class AuthenticityV2Auditor:
    """Module 16 page-level and site-level authenticity auditor."""

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        calibrator: Optional[AILikenessCalibrator] = None,
    ) -> None:
        self.embedder = embedder
        self.calibrator = calibrator

    def audit_page(
        self,
        job_id: UUID,
        page_id: UUID,
        topic: str,
        target_chunks: Sequence[ContentChunk],
        competitor_chunks: Sequence[ContentChunk],
        language: Literal["en", "ur", "roman_ur", "other"] = "en",
        target_skeleton: Optional[Sequence[str]] = None,
        other_site_skeletons: Optional[Sequence[Sequence[str]]] = None,
        target_jsonld: Optional[Sequence[Dict[str, Any]]] = None,
        has_named_author: bool = False,
        has_original_media: bool = False,
        has_expert_quotes: bool = False,
    ) -> AuthenticityV2Result:
        """Run the full Module 16 analysis for one page."""
        page_text = "\n".join(c.text for c in target_chunks)
        word_count = len(_tokenize_words(page_text))

        s1, s1_sents = compute_s1_predictability(page_text)
        s2, s2_sents = compute_s2_burstiness_low_variance(page_text)
        s3 = compute_s3_low_lexical_diversity(page_text)
        s4, s4_sents = compute_s4_stock_phrase_density(page_text)
        s5 = compute_s5_template_skeleton_similarity(target_skeleton or [], other_site_skeletons)
        s6 = compute_s6_first_hand_evidence_absence(
            page_text,
            has_named_author=has_named_author,
            has_original_media=has_original_media,
            has_expert_quotes=has_expert_quotes,
        )
        section_gains, mean_ig, unique_facts = compute_section_information_gains(
            target_chunks, competitor_chunks, embedder=self.embedder
        )
        signals = AILikenessSignals(
            s1_predictability_perplexity=s1,
            s2_burstiness_low_variance=s2,
            s3_low_lexical_diversity=s3,
            s4_stock_phrase_density=s4,
            s5_template_skeleton_similarity=s5,
            s6_first_hand_evidence_absence=s6,
            s7_low_information_gain=round(1.0 - mean_ig, 4),
        )

        probability_fn = (
            self.calibrator.predict_proba if self.calibrator is not None and self.calibrator.is_fitted else None
        )
        band, confidence = classify_ai_likeness_band(
            signals,
            word_count=word_count,
            language_supported=language in SUPPORTED_BAND_LANGUAGES,
            probability_fn=probability_fn,
        )

        evidence: List[str] = []
        for sent in s4_sents + s1_sents + s2_sents:
            if sent not in evidence:
                evidence.append(sent)

        nodes, edges, gaps = build_entity_graph(
            target_text=page_text,
            competitor_texts=[c.text for c in competitor_chunks],
            target_jsonld=target_jsonld,
        )
        questions = generate_expert_interview_questions(
            topic=topic,
            s6_first_hand_absence=s6,
            mean_information_gain=mean_ig,
            section_gains=section_gains,
            entity_gaps=gaps,
        )

        fpr_kwargs: Dict[str, Any] = {}
        report = self.calibrator.report if self.calibrator is not None else None
        if report is not None:
            fpr_kwargs = {
                "published_human_fpr_overall": report.human_fpr_overall,
                "published_human_fpr_subgroups": dict(report.human_fpr_by_subgroup),
            }

        return AuthenticityV2Result(
            job_id=job_id,
            page_id=page_id,
            ai_likeness_band=band,
            calibrated_confidence=confidence,
            signals=signals,
            evidence_sentences=evidence[:MAX_EVIDENCE_SENTENCES],
            generic_content_score=compute_generic_content_score(mean_ig, s4, s6),
            information_gain_mean=mean_ig,
            unique_facts_total=unique_facts,
            section_information_gains=section_gains,
            entity_nodes=nodes,
            entity_edges=edges,
            competitor_entity_gaps=gaps,
            expert_interview_questions=questions,
            evidence_label=EvidenceLabel.MODEL_ESTIMATE,
            **fpr_kwargs,
        )

    @staticmethod
    def site_distribution(results: Sequence[AuthenticityV2Result]) -> SiteAuthenticityDistribution:
        """Aggregate page results into the site-level band distribution and template share (V-06)."""
        total = len(results)
        counts = {band.value: 0 for band in AILikenessBand}
        for r in results:
            counts[r.ai_likeness_band.value] += 1
        similar = [
            r.page_id for r in results if r.signals.s5_template_skeleton_similarity >= TEMPLATE_SIMILARITY_THRESHOLD
        ]
        return SiteAuthenticityDistribution(
            pages_total=total,
            band_counts=counts,
            band_shares={k: round(v / total, 4) if total else 0.0 for k, v in counts.items()},
            template_similar_share=round(len(similar) / total, 4) if total else 0.0,
            template_similar_page_ids=similar,
            mean_generic_content_score=(
                round(sum(r.generic_content_score for r in results) / total, 2) if total else 0.0
            ),
        )

