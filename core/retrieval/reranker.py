"""
Cross-Encoder Second-Stage Reranker & AEO Structural Readiness / Chunk Fix Scorer
(Module 2 B-02, V-16, methodology.md §3.4, §5.1 & §5.2).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from contracts.common import EvidenceLabel
from contracts.core_schemas import ChunkFixSuggestion, ContentChunk
from core.chunker.chunk_features import (
    DEFINITIONAL_PATTERNS,
    STOPWORDS_EN,
    split_sentences,
    split_words,
)
from core.retrieval.hybrid_retriever import HybridRetrievalHit
from core.retrieval.interfaces import EmbeddingModelProtocol


def _content_word_set(text: str) -> set[str]:
    return {
        w.lower()
        for w in split_words(text or "")
        if len(w) > 1 and w.lower() not in STOPWORDS_EN
    }


def _bigrams(tokens: Sequence[str]) -> set[Tuple[str, str]]:
    if len(tokens) < 2:
        return set()
    return {(tokens[i], tokens[i + 1]) for i in range(len(tokens) - 1)}


class CrossEncoderReranker:
    """
    Second-stage Cross-Encoder reranker (default model: cross-encoder/ms-marco-MiniLM-L-6-v2).
    Uses local SentenceTransformers CrossEncoder when cached on disk; otherwise uses a
    deterministic lexical + bigram + heading + semantic interaction scorer in [0.0, 1.0].
    """

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        prefer_local_cross_encoder: bool = False,
    ) -> None:
        self.model_name = model_name
        self.prefer_local_cross_encoder = prefer_local_cross_encoder
        self._ce_model: Optional[object] = None
        self.backend_name: str = "deterministic_interaction"

        if self.prefer_local_cross_encoder:
            try:
                from sentence_transformers import CrossEncoder  # type: ignore

                self._ce_model = CrossEncoder(self.model_name, local_files_only=True)
                self.backend_name = "sentence_transformers_cross_encoder"
            except Exception:
                self._ce_model = None
                self.backend_name = "deterministic_interaction"

    def score_pair(
        self,
        query: str,
        chunk: ContentChunk,
        base_dense_sim: float = 0.0,
    ) -> float:
        """
        Compute Cross-Encoder interaction score in [0.0, 1.0] between query and chunk.
        """
        if self._ce_model is not None:
            try:
                raw_logit = float(
                    self._ce_model.predict([(query, f"{chunk.heading_path}: {chunk.text}")])[0]  # type: ignore[attr-defined]
                )
                prob = 1.0 / (1.0 + float(np.exp(-np.clip(raw_logit, -20.0, 20.0))))
                return round(float(np.clip(prob, 0.0, 1.0)), 6)
            except Exception:
                pass

        q_tokens = [w.lower() for w in split_words(query) if w.lower() not in STOPWORDS_EN]
        c_tokens = [
            w.lower()
            for w in split_words(f"{chunk.heading_path} {chunk.text}")
            if w.lower() not in STOPWORDS_EN
        ]
        if not q_tokens or not c_tokens:
            return round(float(np.clip(base_dense_sim, 0.0, 1.0)), 6)

        q_set = set(q_tokens)
        c_set = set(c_tokens)
        unigram_cov = len(q_set & c_set) / float(len(q_set))

        q_bi = _bigrams(q_tokens)
        c_bi = _bigrams(c_tokens)
        bigram_cov = (len(q_bi & c_bi) / float(len(q_bi))) if q_bi else unigram_cov

        h_set = _content_word_set(f"{chunk.heading_path} {chunk.heading_text}")
        heading_cov = (len(q_set & h_set) / float(len(q_set))) if h_set else 0.0

        bluf_bonus = 0.10 if chunk.features.direct_answer_score >= 0.55 else 0.0
        combined = (
            0.40 * float(np.clip(base_dense_sim, 0.0, 1.0))
            + 0.30 * unigram_cov
            + 0.15 * bigram_cov
            + 0.15 * heading_cov
            + bluf_bonus
        )
        return round(float(np.clip(combined, 0.0, 1.0)), 6)

    def rerank(
        self,
        query: str,
        hits: Sequence[HybridRetrievalHit],
        chunk_map: Dict[str, ContentChunk],
        top_k: int = 5,
    ) -> List[HybridRetrievalHit]:
        """
        Rerank candidate retrieval hits using Cross-Encoder interaction scores and return top_k.
        """
        if not hits:
            return []

        scored: List[Tuple[float, HybridRetrievalHit]] = []
        for h in hits:
            chunk = chunk_map.get(h.chunk_id)
            if chunk is None:
                scored.append((h.primary_score, h))
                continue
            ce_score = self.score_pair(query, chunk, base_dense_sim=h.dense_similarity)
            blended = round(0.65 * ce_score + 0.35 * h.primary_score, 6)
            scored.append((blended, h))

        scored.sort(key=lambda pair: (-pair[0], pair[1].chunk_id))
        reranked: List[HybridRetrievalHit] = []
        for new_rank, (new_score, hit) in enumerate(
            scored[: max(1, int(top_k))], start=1
        ):
            reranked.append(
                HybridRetrievalHit(
                    chunk_id=hit.chunk_id,
                    rank=new_rank,
                    primary_score=new_score,
                    bm25_score=hit.bm25_score,
                    dense_similarity=hit.dense_similarity,
                    hybrid_rrf_score=hit.hybrid_rrf_score,
                    jev_total_score=hit.jev_total_score,
                    jev_colbert_maxsim=hit.jev_colbert_maxsim,
                    jev_context_drift=hit.jev_context_drift,
                    best_sentence_span=hit.best_sentence_span,
                )
            )
        return reranked


class AEOReadinessScorer:
    """
    Computes AEO Direct Answer Score (§5.1), Structured Answer Readiness (§5.2),
    BLUF Section Ratio, and Grounded Chunk Fix Suggestions (§3.4).
    """

    @staticmethod
    def is_chunk_structured_ready(chunk: ContentChunk) -> bool:
        """
        Return True if chunk contains a list, table, FAQ pattern, or definitional statement (§5.2).
        """
        if chunk.has_list or chunk.has_table or chunk.features.has_faq_pattern:
            return True
        return bool(DEFINITIONAL_PATTERNS.search(chunk.text))

    @classmethod
    def compute_page_aeo_metrics(
        cls,
        target_chunks: Sequence[ContentChunk],
    ) -> Tuple[float, float, float]:
        """
        Return (bluf_section_ratio, avg_direct_answer_score, structured_answer_readiness) in [0.0, 1.0].
        """
        if not target_chunks:
            return 0.0, 0.0, 0.0

        n = float(len(target_chunks))
        bluf_passed_count = sum(
            1 for c in target_chunks if c.features.direct_answer_score >= 0.55
        )
        direct_scores = [c.features.direct_answer_score for c in target_chunks]
        structured_count = sum(
            1 for c in target_chunks if cls.is_chunk_structured_ready(c)
        )

        bluf_ratio = round(min(1.0, max(0.0, bluf_passed_count / n)), 4)
        avg_direct = round(min(1.0, max(0.0, sum(direct_scores) / n)), 4)
        structured_readiness = round(min(1.0, max(0.0, structured_count / n)), 4)
        return bluf_ratio, avg_direct, structured_readiness

    @staticmethod
    def compute_direct_answer_score_for_query(
        query: str,
        target_chunks: Sequence[ContentChunk],
        embedder: EmbeddingModelProtocol,
    ) -> float:
        """
        Methodology §5.1 Direct Answer(Q):
          1. Identify the section whose heading has highest semantic similarity to Q.
          2. Extract the first 2 sentences of that section.
          3. Compute cosine similarity between those sentences and Q.
        """
        if not target_chunks or not query.strip():
            return 0.0

        q_vec = np.asarray(embedder.encode(query), dtype=np.float32).reshape(-1)
        q_norm = float(np.linalg.norm(q_vec))
        if q_norm > 1e-12:
            q_vec = q_vec / q_norm

        headings = [
            c.heading_text or c.heading_path or c.text[:80] for c in target_chunks
        ]
        h_mat = np.asarray(embedder.encode(headings), dtype=np.float32)
        if h_mat.ndim == 1:
            h_mat = h_mat.reshape(1, -1)

        best_idx = 0
        best_h_sim = -1.0
        for idx, h_row in enumerate(h_mat):
            norm = float(np.linalg.norm(h_row))
            h_unit = (h_row / norm) if norm > 1e-12 else h_row
            sim = float(np.dot(q_vec, h_unit))
            if sim > best_h_sim:
                best_h_sim = sim
                best_idx = idx

        best_chunk = target_chunks[best_idx]
        first_two_sents = " ".join(split_sentences(best_chunk.text)[:2])
        s_vec = np.asarray(embedder.encode(first_two_sents), dtype=np.float32).reshape(-1)
        s_norm = float(np.linalg.norm(s_vec))
        if s_norm > 1e-12:
            s_vec = s_vec / s_norm
        ans_sim = float(np.clip(np.dot(q_vec, s_vec), 0.0, 1.0))

        q_words = _content_word_set(query)
        s_words = _content_word_set(first_two_sents)
        kw_cov = (len(q_words & s_words) / float(len(q_words))) if q_words else 0.0
        def_bonus = 0.15 if DEFINITIONAL_PATTERNS.search(first_two_sents) else 0.0
        blended = min(1.0, 0.55 * ans_sim + 0.30 * kw_cov + def_bonus)
        return round(max(ans_sim, blended), 4)

    @staticmethod
    def generate_chunk_fix_suggestions(
        target_chunks: Sequence[ContentChunk],
        retrieval_frequencies: Dict[str, float],
        chunk_quality_scores: Dict[str, float],
        reference_chunks: Optional[Sequence[ContentChunk]] = None,
        max_suggestions: int = 10,
    ) -> List[ChunkFixSuggestion]:
        """
        Methodology §3.4: For poorly performing target chunks, identify the lowest-scoring
        structural/semantic feature and map it to an actionable fix with optional competitor evidence.
        """
        suggestions: List[ChunkFixSuggestion] = []
        ref_example: Optional[str] = None
        if reference_chunks:
            best_ref = max(
                reference_chunks,
                key=lambda rc: rc.features.direct_answer_score + rc.features.scannability_score,
            )
            ref_example = (
                f"[{best_ref.heading_text or 'Competitor Section'}]: "
                f"{best_ref.text[:160].strip()}..."
            )

        # Sort target chunks by lowest retrieval_frequency first, then lowest quality_score
        sorted_targets = sorted(
            target_chunks,
            key=lambda c: (
                retrieval_frequencies.get(str(c.chunk_id), 0.0),
                chunk_quality_scores.get(str(c.chunk_id), 0.0),
            ),
        )

        for chunk in sorted_targets:
            cid = str(chunk.chunk_id)
            freq = retrieval_frequencies.get(cid, 0.0)
            q_score = chunk_quality_scores.get(cid, 0.0)
            if freq >= 0.80 and q_score >= 0.70:
                continue

            f = chunk.features
            candidates: List[Tuple[str, float, str]] = []

            if f.direct_answer_score < 0.55:
                candidates.append(
                    (
                        "direct_answer_score",
                        f.direct_answer_score,
                        "Lead this section with a 40-60 word Bottom-Line-Up-Front (BLUF) definition in the first 2 sentences before background context.",
                    )
                )
            if not chunk.has_list and not chunk.has_table and f.avg_sentence_length > 22.0:
                candidates.append(
                    (
                        "structured_answer_density",
                        f.structured_answer_density,
                        "Convert dense prose paragraphs into a bulleted list or comparison table so AI engines can extract structured facts.",
                    )
                )
            if f.heading_relevance < 0.45:
                candidates.append(
                    (
                        "heading_relevance",
                        f.heading_relevance,
                        "Rewrite the H2/H3 section heading to explicitly include the primary topic entity and user question keywords.",
                    )
                )
            if f.entity_clarity < 0.45:
                candidates.append(
                    (
                        "entity_clarity",
                        f.entity_clarity,
                        "Replace ambiguous leading pronouns ('It', 'This', 'They') with explicit named entities and definitional appositives.",
                    )
                )
            if f.scannability_score < 0.50:
                candidates.append(
                    (
                        "scannability_score",
                        f.scannability_score,
                        "Shorten sentences to <= 20 words, keep paragraphs <= 4 sentences, and add bullet points for scannability.",
                    )
                )

            if not candidates:
                candidates.append(
                    (
                        "keyword_density",
                        f.keyword_density,
                        "Strengthen topical terminology, concrete benchmarks, and definitional phrasing in this section.",
                    )
                )

            # Pick the weakest feature (lowest value)
            weak_name, weak_val, rec_text = min(candidates, key=lambda item: item[1])
            suggestions.append(
                ChunkFixSuggestion(
                    chunk_id=chunk.chunk_id,
                    heading=chunk.heading_text or chunk.heading_path or "Introduction",
                    retrieval_frequency=round(freq, 4),
                    chunk_score=round(q_score, 4),
                    weak_feature=weak_name,
                    weak_feature_value=round(float(weak_val), 4),
                    recommendation=rec_text,
                    competitor_evidence=ref_example,
                    evidence_label=EvidenceLabel.SIMULATED,
                )
            )
            if len(suggestions) >= max_suggestions:
                break

        return suggestions
