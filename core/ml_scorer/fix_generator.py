"""
Engine 5 (B-11): Grounded Chunk Fix Suggestion Generator.
Maps negative SHAP feature contributions and structural deficits on weak target chunks
into actionable, evidence-backed `ChunkFixSuggestion` contracts for Page 4.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence
from uuid import UUID

from contracts.common import EvidenceLabel
from contracts.core_schemas import (
    ChunkFixSuggestion,
    ContentChunk,
    SHAPFeatureContribution,
)

REMEDIATION_TEMPLATES: Dict[str, str] = {
    "direct_answer_score": (
        "Add a 40–60 word BLUF (Bottom Line Up Front) definitional answer in the first two sentences "
        "immediately following the heading so AI engines can extract a standalone snippet."
    ),
    "structured_answer_density": (
        "Convert dense prose into a semantic HTML <ul>/<ol> bulleted list or comparison <table> "
        "to increase structured answer extractability."
    ),
    "heading_relevance": (
        "Rewrite the H2/H3 heading into an explicit question or entity-rich phrase that directly "
        "mirrors the target topic query."
    ),
    "dense_similarity": (
        "Enrich the section with core domain terminology, concrete technical entities, and direct "
        "answers aligned with the primary search intent."
    ),
    "entity_clarity": (
        "Define key named entities and acronyms within a 2-sentence window and replace ambiguous "
        "sentence-initial pronouns ('It', 'This', 'They') with explicit nouns."
    ),
    "scannability_score": (
        "Break long paragraphs (> 120 words) into concise 2–3 sentence blocks with subheadings "
        "and bulleted takeaways."
    ),
    "has_faq_pattern": (
        "Format the heading as a direct user question ('How/What/Why ...?') followed immediately "
        "by a declarative answer and attach FAQPage JSON-LD."
    ),
    "jev_context_drift": (
        "Reduce semantic drift between the section heading and body text so the paragraph stays "
        "tightly focused on the heading's promise."
    ),
    "word_count": (
        "Expand thin section depth to 120–250 words with empirical metrics, examples, and primary citations."
    ),
}


class ChunkFixGenerator:
    """
    Generates `ChunkFixSuggestion` items for target chunks with low retrieval frequency
    or low quality scores.
    """

    def __init__(
        self,
        freq_threshold: float = 0.70,
        score_threshold: float = 0.65,
    ) -> None:
        self.freq_threshold = float(freq_threshold)
        self.score_threshold = float(score_threshold)

    def _select_weakest_feature(
        self,
        chunk: ContentChunk,
        shap_items: Sequence[SHAPFeatureContribution],
    ) -> tuple[str, float]:
        """
        Identify the primary actionable feature dragging down the chunk's score.
        """
        for item in shap_items:
            if item.shap_value < -0.005 and item.feature_name in REMEDIATION_TEMPLATES:
                return item.feature_name, float(item.feature_value)

        f = chunk.features
        candidates = [
            ("direct_answer_score", float(f.direct_answer_score)),
            ("structured_answer_density", float(f.structured_answer_density)),
            ("heading_relevance", float(f.heading_relevance)),
            ("entity_clarity", float(f.entity_clarity)),
            ("scannability_score", float(f.scannability_score)),
            ("dense_similarity", float(f.dense_similarity)),
        ]
        candidates.sort(key=lambda pair: pair[1])
        return candidates[0]

    def generate_fixes(
        self,
        target_chunks: Sequence[ContentChunk],
        quality_scores: Dict[UUID, float],
        shap_by_chunk_id: Dict[UUID, List[SHAPFeatureContribution]],
        reference_chunks: Optional[Sequence[ContentChunk]] = None,
        evidence_label: EvidenceLabel = EvidenceLabel.SIMULATED,
    ) -> List[ChunkFixSuggestion]:
        """
        Generate ranked `ChunkFixSuggestion` items for weak target chunks.
        """
        best_ref_snippet: Optional[str] = None
        if reference_chunks:
            sorted_refs = sorted(
                reference_chunks,
                key=lambda r: (
                    r.features.retrieval_frequency,
                    r.features.dense_similarity,
                    r.features.direct_answer_score,
                ),
                reverse=True,
            )
            top_ref = sorted_refs[0]
            best_ref_snippet = (
                f"[{top_ref.heading_text or top_ref.source_url}]: "
                f"{top_ref.text[:180].strip()}..."
            )

        suggestions: List[ChunkFixSuggestion] = []
        for chunk in target_chunks:
            freq = float(chunk.features.retrieval_frequency)
            q_score = float(quality_scores.get(chunk.chunk_id, 0.0))
            if freq >= self.freq_threshold and q_score >= self.score_threshold:
                continue

            shap_list = shap_by_chunk_id.get(chunk.chunk_id, [])
            weak_name, weak_val = self._select_weakest_feature(chunk, shap_list)
            rec_text = REMEDIATION_TEMPLATES.get(
                weak_name,
                REMEDIATION_TEMPLATES["direct_answer_score"],
            )

            suggestions.append(
                ChunkFixSuggestion(
                    chunk_id=chunk.chunk_id,
                    heading=chunk.heading_text or chunk.heading_path or "Untitled Section",
                    retrieval_frequency=round(freq, 4),
                    chunk_score=round(q_score, 4),
                    weak_feature=weak_name,
                    weak_feature_value=round(weak_val, 4),
                    recommendation=rec_text,
                    competitor_evidence=best_ref_snippet,
                    evidence_label=evidence_label,
                )
            )

        suggestions.sort(key=lambda s: (s.retrieval_frequency, s.chunk_score))
        return suggestions

