"""
M17.1 Content Playground — Live what-if re-scorer (V-50, v2_modules_spec.md §17.1).

On edited text: re-chunk → re-embed → re-score against reference pool →
compute SHAP deltas → generate counterfactual hints.
Target latency ≤ 1.5 s warm for a single chunk.
"""
from __future__ import annotations

import re
import time
from typing import Dict, List, Optional, Sequence
from uuid import UUID, uuid4

import numpy as np

from contracts.common import EvidenceLabel
from contracts.core_schemas import (
    AuditConfig,
    ContentChunk,
    ChunkFeatures28,
    SHAPFeatureContribution,
)
from contracts.v2_schemas import PlaygroundScoreResponse
from core.chunker.chunk_features import extract_chunk_features_1_to_20
from core.embedder.bge_embedder import BGEEmbedder
from core.ml_scorer.auto_labeler import CANONICAL_FEATURE_NAMES, features_to_vector
from core.ml_scorer.shap_explainer import BASELINE_FEATURE_WEIGHTS, SHAPChunkExplainer
from core.retrieval.frequency_scorer import (
    ChunkSimulationStats,
    compute_baseline_chunk_quality_score,
)
from core.retrieval.hybrid_retriever import HybridRetriever
from core.retrieval.interfaces import EmbeddingModelProtocol


# ── Counterfactual hint templates (labelled "Model estimate" per spec) ──────
_COUNTERFACTUAL_TEMPLATES: Dict[str, str] = {
    "avg_sentence_length": "Shorten sentences to ≤ 22 words → expected +{delta:.2f} score",
    "direct_answer_score": "Add a 40-60 word BLUF answer under the heading → expected +{delta:.2f} score",
    "has_list": "Convert prose into a bulleted/numbered list → expected +{delta:.2f} score",
    "has_table": "Add a comparison table → expected +{delta:.2f} score",
    "has_faq_pattern": "Format heading as a question with a direct answer → expected +{delta:.2f} score",
    "heading_relevance": "Rewrite heading to match the target query → expected +{delta:.2f} score",
    "entity_clarity": "Define key entities within 2-sentence window → expected +{delta:.2f} score",
    "scannability_score": "Break long paragraphs into 2-3 sentence blocks → expected +{delta:.2f} score",
    "structured_answer_density": "Add structured HTML (list/table/FAQ) → expected +{delta:.2f} score",
    "word_count": "Expand thin section to 120-250 words with evidence → expected +{delta:.2f} score",
}


class ContentPlayground:
    """
    Live what-if editor backend: takes edited chunk text, re-processes it
    against a reference pool, and returns before/after scores with SHAP deltas
    and counterfactual improvement hints.
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        shap_explainer: Optional[SHAPChunkExplainer] = None,
        top_k: int = 10,
        simulation_runs: int = 10,
    ) -> None:
        self.embedder = embedder or BGEEmbedder()
        self.shap_explainer = shap_explainer or SHAPChunkExplainer(top_k_features=8)
        self.top_k = max(1, int(top_k))
        self.simulation_runs = max(1, int(simulation_runs))

    def _build_chunk_from_text(
        self,
        text: str,
        heading: str,
        chunk_id: Optional[UUID] = None,
        position_ratio: float = 0.0,
    ) -> ContentChunk:
        """Build a ContentChunk from raw edited text with extracted features."""
        cid = chunk_id or uuid4()
        import hashlib

        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]

        words = text.split()
        word_count = max(1, len(words))
        sentences = [s for s in re.split(r'[.!?]+', text) if s.strip()]
        sentence_count = max(1, len(sentences))

        # Detect structural elements
        has_list = bool(
            any(
                line.strip().startswith(("-", "*", "•"))
                or (len(line.strip()) > 2 and line.strip()[0].isdigit() and line.strip()[1] in ".)")
                for line in text.split("\n")
                if line.strip()
            )
        )
        has_table = "|" in text and text.count("|") >= 4
        has_code = "```" in text or "<code>" in text.lower()

        features = extract_chunk_features_1_to_20(
            chunk_text=text,
            heading_text=heading,
            heading_depth=2,
            position_ratio=position_ratio,
            has_list=has_list,
            has_table=has_table,
            has_code=has_code,
            topic="",
        )

        chunk = ContentChunk(
            chunk_id=cid,
            page_id=uuid4(),
            source_url="playground://edited",
            is_target=True,
            heading_text=heading,
            heading_path=f"H1 > {heading}",
            text=text,
            word_count=word_count,
            sentence_count=sentence_count,
            char_count=max(1, len(text)),
            position_ratio=position_ratio,
            has_list=has_list,
            has_table=has_table,
            has_code=has_code,
            content_hash=content_hash,
            chroma_id=f"playground_{cid}",
            features=features,
        )
        return chunk

    def _simulate_retrieval_frequency(
        self,
        chunk: ContentChunk,
        reference_chunks: Sequence[ContentChunk],
        topic: str,
    ) -> tuple[float, float]:
        """
        Lightweight retrieval frequency estimation for a single chunk
        against the reference pool. Returns (frequency_0_to_1, avg_rank).
        """
        if not reference_chunks:
            return 1.0, 1.0

        all_chunks = [chunk] + list(reference_chunks)
        retriever = HybridRetriever(
            chunks=all_chunks,
            embedder=self.embedder,
        )

        chunk_id_str = str(chunk.chunk_id)
        times_in_top_k = 0
        ranks: list[float] = []

        rng = np.random.default_rng(42)
        for run_idx in range(self.simulation_runs):
            noise = rng.normal(0, 0.01)
            query = topic if run_idx == 0 else f"{topic} (variation {run_idx})"
            hits = retriever.retrieve_detailed(
                query=query, top_k=self.top_k, normalize_rrf=True,
            )
            found = False
            for rank_pos, hit in enumerate(hits, 1):
                if hit.chunk_id == chunk_id_str:
                    times_in_top_k += 1
                    ranks.append(float(rank_pos))
                    found = True
                    break
            if not found:
                ranks.append(float(self.top_k + 1))

        freq = float(times_in_top_k) / float(self.simulation_runs)
        avg_rank = float(np.mean(ranks)) if ranks else float(self.top_k + 1)
        return round(freq, 4), round(avg_rank, 4)

    def _generate_counterfactual_hints(
        self,
        chunk: ContentChunk,
        shap_items: Sequence[SHAPFeatureContribution],
    ) -> List[str]:
        """
        Generate counterfactual improvement hints from negative SHAP values,
        labelled as 'Model estimate' per spec.
        """
        hints: List[str] = []
        for item in shap_items:
            if item.shap_value < -0.01 and item.feature_name in _COUNTERFACTUAL_TEMPLATES:
                estimated_delta = abs(item.shap_value) * 1.5
                template = _COUNTERFACTUAL_TEMPLATES[item.feature_name]
                hints.append(template.format(delta=estimated_delta))
        return hints[:5]  # Cap at 5 most impactful hints

    def score_edit(
        self,
        original_text: str,
        edited_text: str,
        heading: str,
        topic: str,
        reference_chunks: Optional[Sequence[ContentChunk]] = None,
        chunk_id: Optional[UUID] = None,
    ) -> PlaygroundScoreResponse:
        """
        Re-score edited text vs original against reference pool.
        Returns before/after scores, SHAP deltas, and counterfactual hints.
        """
        t0 = time.perf_counter()
        refs = list(reference_chunks) if reference_chunks else []
        cid = chunk_id or uuid4()

        # Build before and after chunks
        before_chunk = self._build_chunk_from_text(original_text, heading, chunk_id=uuid4())
        after_chunk = self._build_chunk_from_text(edited_text, heading, chunk_id=cid)

        # Embed both chunks
        before_emb = self.embedder.encode([original_text])[0]
        after_emb = self.embedder.encode([edited_text])[0]
        before_dense = float(np.clip(np.mean(before_emb), 0.0, 1.0))
        after_dense = float(np.clip(np.mean(after_emb), 0.0, 1.0))

        # Quality scores
        q_before = compute_baseline_chunk_quality_score(before_chunk, before_dense)
        q_after = compute_baseline_chunk_quality_score(after_chunk, after_dense)

        # Retrieval frequency estimation
        before_freq, before_rank = self._simulate_retrieval_frequency(
            before_chunk, refs, topic,
        )
        after_freq, after_rank = self._simulate_retrieval_frequency(
            after_chunk, refs, topic,
        )

        # SHAP deltas (difference in SHAP values between after and before)
        per_chunk_shap_before, _ = self.shap_explainer.explain_chunks([before_chunk])
        per_chunk_shap_after, _ = self.shap_explainer.explain_chunks([after_chunk])

        shap_deltas: Dict[str, float] = {}
        if per_chunk_shap_before and per_chunk_shap_after:
            before_map = {s.feature_name: s.shap_value for s in per_chunk_shap_before[0]}
            after_map = {s.feature_name: s.shap_value for s in per_chunk_shap_after[0]}
            all_features = set(before_map) | set(after_map)
            for fname in all_features:
                delta = after_map.get(fname, 0.0) - before_map.get(fname, 0.0)
                if abs(delta) > 0.001:
                    shap_deltas[fname] = round(delta, 4)

        # BLUF / answer-first check
        answer_first = after_chunk.features.direct_answer_score >= 0.5

        # Counterfactual hints from after chunk's SHAP values
        after_shap_items = per_chunk_shap_after[0] if per_chunk_shap_after else []
        hints = self._generate_counterfactual_hints(after_chunk, after_shap_items)

        elapsed_ms = int((time.perf_counter() - t0) * 1000)

        return PlaygroundScoreResponse(
            chunk_id=cid,
            heading=heading,
            before_retrieval_freq=before_freq,
            after_retrieval_freq=after_freq,
            before_rank=max(1.0, before_rank),
            after_rank=max(1.0, after_rank),
            answer_first_passed=answer_first,
            quality_score_before=q_before,
            quality_score_after=q_after,
            shap_deltas=shap_deltas,
            counterfactual_hints=hints,
            latency_ms=elapsed_ms,
            evidence_label=EvidenceLabel.SIMULATED,
        )

