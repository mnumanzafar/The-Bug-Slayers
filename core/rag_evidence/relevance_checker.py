"""
Module 4 (B-04): Passage Relevance Checker & Sub-Span Sentence Extractor (JEV Pillar 4).
Evaluates whether a candidate competitor chunk is substantively relevant to a SubQuestion
and extracts the single highest-matching sentence span for teal UI highlighting on Page 6.
"""
from __future__ import annotations

from typing import Optional

import numpy as np

from contracts.core_schemas import ContentChunk
from core.chunker.chunk_features import STOPWORDS_EN, split_sentences, split_words
from core.embedder.bge_embedder import BGEEmbedder
from core.retrieval.interfaces import EmbeddingModelProtocol


def _content_words(text: str) -> set[str]:
    return {
        w.lower()
        for w in split_words(text or "")
        if len(w) > 2 and w.lower() not in STOPWORDS_EN
    }


def _unit(vec: np.ndarray) -> np.ndarray:
    arr = np.asarray(vec, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(arr))
    return (arr / norm) if norm > 1e-12 else arr


class RelevanceChecker:
    """
    Scores passage relevance and extracts the best matching sentence span (JEV Pillar 4).
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        min_relevance_threshold: float = 0.20,
    ) -> None:
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.min_relevance_threshold = float(min_relevance_threshold)

    def compute_relevance(
        self,
        sub_question_text: str,
        chunk: ContentChunk,
        base_similarity: float,
    ) -> float:
        """
        Compute composite relevance score in [0.0, 1.0] combining retrieval similarity,
        query keyword recall, and structural/visual informativeness.
        """
        sim = float(np.clip(base_similarity, 0.0, 1.0))
        q_words = _content_words(sub_question_text)
        c_words = _content_words(
            f"{chunk.heading_path} {chunk.heading_text} {chunk.text}"
        )
        kw_recall = (
            len(q_words & c_words) / float(len(q_words)) if q_words else 0.0
        )

        structural_bonus = 0.05 if (chunk.has_list or chunk.has_table) else 0.0
        visual_bonus = 0.05 if chunk.modality == "visual_ocr" else 0.0

        score = max(sim, 0.50 * sim + 0.40 * kw_recall + structural_bonus + visual_bonus)
        return round(float(np.clip(score, 0.0, 1.0)), 4)

    def extract_best_sentence_span(
        self,
        sub_question_text: str,
        chunk_text: str,
        existing_span: str = "",
    ) -> str:
        """
        Return the single sentence inside `chunk_text` that most closely answers `sub_question_text`
        (JEV Pillar 4 sub-span evidence highlighting).
        """
        if existing_span and len(existing_span.strip()) > 10:
            return existing_span.strip()

        sentences = [s.strip() for s in split_sentences(chunk_text) if len(s.strip()) > 10]
        if not sentences:
            return chunk_text.strip()[:240]
        if len(sentences) == 1:
            return sentences[0]

        q_vec = _unit(self.embedder.encode(sub_question_text))
        q_words = _content_words(sub_question_text)

        s_mat = np.asarray(self.embedder.encode(sentences), dtype=np.float32)
        if s_mat.ndim == 1:
            s_mat = s_mat.reshape(1, -1)

        best_sent = sentences[0]
        best_score = -1.0
        for sent, s_row in zip(sentences, s_mat):
            s_unit = _unit(s_row)
            cos_sim = float(np.clip(np.dot(q_vec, s_unit), 0.0, 1.0))
            s_words = _content_words(sent)
            kw_overlap = (
                len(q_words & s_words) / float(len(q_words))
                if q_words
                else 0.0
            )
            combined = 0.55 * cos_sim + 0.45 * kw_overlap
            if combined > best_score:
                best_score = combined
                best_sent = sent

        return best_sent

