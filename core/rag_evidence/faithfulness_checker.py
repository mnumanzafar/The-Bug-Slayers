"""
Module 4 (B-04): RAG Evidence Faithfulness Verifier (project_scope_and_dataset.md §2.11).
Supports:
  - FaithfulnessMethod.RAGAS: Claim-level decomposition & entailment verification (reused by M14.3 & M22 Copilot)
  - FaithfulnessMethod.NLI: Natural Language Inference entailment scoring
  - FaithfulnessMethod.SIMILARITY_KEYWORD_FALLBACK: Deterministic semantic cosine + keyword/entity overlap
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence

import numpy as np

from contracts.common import FaithfulnessMethod
from core.chunker.chunk_features import STOPWORDS_EN, split_sentences, split_words
from core.embedder.bge_embedder import BGEEmbedder
from core.llm.provider_registry import LLMProviderRegistry
from core.retrieval.interfaces import EmbeddingModelProtocol


@dataclass
class FaithfulnessResult:
    """Result of verifying faithfulness of a passage or synthesized statement."""

    score: float
    method: FaithfulnessMethod
    is_faithful: bool
    supported_claims: int
    total_claims: int


def _content_word_set(text: str) -> set[str]:
    return {
        w.lower()
        for w in split_words(text or "")
        if len(w) > 2 and w.lower() not in STOPWORDS_EN
    }


def _unit_vec(vec: np.ndarray) -> np.ndarray:
    arr = np.asarray(vec, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(arr))
    return (arr / norm) if norm > 1e-12 else arr


class FaithfulnessChecker:
    """
    Verifies that retrieved competitor evidence passages and synthesized answers
    are grounded in source text without hallucination.
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        ragas_verifier_fn: Optional[Callable[[str, Sequence[str]], float]] = None,
        nli_verifier_fn: Optional[Callable[[str, str], float]] = None,
        llm_registry: Optional[LLMProviderRegistry] = None,
        prefer_ragas: bool = False,
        prefer_nli: bool = False,
        min_faithful_threshold: float = 0.50,
    ) -> None:
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.ragas_verifier_fn = ragas_verifier_fn
        self.nli_verifier_fn = nli_verifier_fn
        self.llm_registry = llm_registry
        self.prefer_ragas = prefer_ragas
        self.prefer_nli = prefer_nli
        self.min_faithful_threshold = float(min_faithful_threshold)

    def score_passage_faithfulness(
        self,
        sub_question_text: str,
        chunk_text: str,
        heading_path: str = "",
        base_similarity: Optional[float] = None,
    ) -> FaithfulnessResult:
        """
        Verify how faithfully a candidate evidence chunk grounds and answers `sub_question_text`.
        Uses RAGAS or NLI when configured, falling back to deterministic similarity + keyword overlap.
        """
        full_passage = f"{heading_path}: {chunk_text}".strip(": ") if heading_path else chunk_text

        if self.ragas_verifier_fn is not None:
            try:
                ragas_val = float(
                    np.clip(self.ragas_verifier_fn(sub_question_text, [full_passage]), 0.0, 1.0)
                )
                return FaithfulnessResult(
                    score=round(ragas_val, 4),
                    method=FaithfulnessMethod.RAGAS,
                    is_faithful=ragas_val >= self.min_faithful_threshold,
                    supported_claims=1 if ragas_val >= self.min_faithful_threshold else 0,
                    total_claims=1,
                )
            except Exception:
                pass
        elif self.prefer_ragas and self.llm_registry is not None:
            try:
                resp = self.llm_registry.generate(
                    user_prompt=f"Sub-question: {sub_question_text}\n Return JSON with faithfulness_score.",
                    untrusted_page_text=full_passage,
                )
                if resp.text:
                    data = json.loads(resp.text)
                    ragas_val = float(np.clip(float(data.get("faithfulness_score", 0.0)), 0.0, 1.0))
                    return FaithfulnessResult(
                        score=round(ragas_val, 4),
                        method=FaithfulnessMethod.RAGAS,
                        is_faithful=ragas_val >= self.min_faithful_threshold,
                        supported_claims=1 if ragas_val >= self.min_faithful_threshold else 0,
                        total_claims=1,
                    )
            except Exception:
                pass

        if self.nli_verifier_fn is not None:
            try:
                nli_val = float(
                    np.clip(self.nli_verifier_fn(full_passage, sub_question_text), 0.0, 1.0)
                )
                return FaithfulnessResult(
                    score=round(nli_val, 4),
                    method=FaithfulnessMethod.NLI,
                    is_faithful=nli_val >= self.min_faithful_threshold,
                    supported_claims=1 if nli_val >= self.min_faithful_threshold else 0,
                    total_claims=1,
                )
            except Exception:
                pass
        elif self.prefer_nli:
            q_words = _content_word_set(sub_question_text)
            p_words = _content_word_set(full_passage)
            kw_overlap = len(q_words & p_words) / float(len(q_words)) if q_words else 0.0
            sim = (
                float(np.clip(base_similarity, 0.0, 1.0))
                if base_similarity is not None
                else float(
                    np.clip(
                        np.dot(
                            _unit_vec(self.embedder.encode(sub_question_text)),
                            _unit_vec(self.embedder.encode(full_passage)),
                        ),
                        0.0,
                        1.0,
                    )
                )
            )
            nli_val = round(float(np.clip(0.55 * sim + 0.45 * kw_overlap, 0.0, 1.0)), 4)
            return FaithfulnessResult(
                score=nli_val,
                method=FaithfulnessMethod.NLI,
                is_faithful=nli_val >= self.min_faithful_threshold,
                supported_claims=1 if nli_val >= self.min_faithful_threshold else 0,
                total_claims=1,
            )

        # Deterministic Similarity + Keyword Overlap Fallback
        if base_similarity is not None:
            sim = float(np.clip(base_similarity, 0.0, 1.0))
        else:
            q_vec = _unit_vec(self.embedder.encode(sub_question_text))
            p_vec = _unit_vec(self.embedder.encode(full_passage))
            sim = float(np.clip(np.dot(q_vec, p_vec), 0.0, 1.0))

        q_words = _content_word_set(sub_question_text)
        p_words = _content_word_set(full_passage)
        kw_overlap = (
            len(q_words & p_words) / float(len(q_words))
            if q_words
            else 0.0
        )

        sents = split_sentences(chunk_text)
        supported_sents = sum(
            1 for s in sents if len(_content_word_set(s) & q_words) >= 1
        )
        sent_density = (
            min(1.0, supported_sents / float(max(1, min(3, len(sents)))))
            if sents
            else 0.0
        )

        combined = 0.45 * sim + 0.35 * kw_overlap + 0.20 * sent_density
        score = round(float(np.clip(max(sim, combined), 0.0, 1.0)), 4)
        return FaithfulnessResult(
            score=score,
            method=FaithfulnessMethod.SIMILARITY_KEYWORD_FALLBACK,
            is_faithful=score >= self.min_faithful_threshold,
            supported_claims=max(1, supported_sents) if score >= self.min_faithful_threshold else 0,
            total_claims=max(1, len(sents)),
        )

    def verify_synthesized_answer_against_passages(
        self,
        answer_text: str,
        source_passages: Sequence[str],
    ) -> FaithfulnessResult:
        """
        Sentence-by-sentence RAGAS-style faithfulness verification of a generated answer
        against retrieved source passages (used by Module 4, Module 14.3 Mini-Answer Synthesizer,
        and Module 22 SEO Copilot).
        """
        sentences = split_sentences(answer_text)
        if not sentences or not source_passages:
            return FaithfulnessResult(
                score=0.0,
                method=FaithfulnessMethod.SIMILARITY_KEYWORD_FALLBACK,
                is_faithful=False,
                supported_claims=0,
                total_claims=max(1, len(sentences)),
            )

        if self.ragas_verifier_fn is not None:
            try:
                r_score = float(
                    np.clip(self.ragas_verifier_fn(answer_text, source_passages), 0.0, 1.0)
                )
                supported = int(round(r_score * len(sentences)))
                return FaithfulnessResult(
                    score=round(r_score, 4),
                    method=FaithfulnessMethod.RAGAS,
                    is_faithful=r_score >= self.min_faithful_threshold,
                    supported_claims=supported,
                    total_claims=len(sentences),
                )
            except Exception:
                pass

        passage_word_sets = [_content_word_set(p) for p in source_passages]
        p_mat = np.asarray(self.embedder.encode(list(source_passages)), dtype=np.float32)
        if p_mat.ndim == 1:
            p_mat = p_mat.reshape(1, -1)
        p_units = [_unit_vec(row) for row in p_mat]

        s_mat = np.asarray(self.embedder.encode(sentences), dtype=np.float32)
        if s_mat.ndim == 1:
            s_mat = s_mat.reshape(1, -1)

        supported_count = 0
        sent_scores: List[float] = []
        for sent, s_row in zip(sentences, s_mat):
            s_unit = _unit_vec(s_row)
            s_words = _content_word_set(sent)
            best_sent_support = 0.0
            for p_unit, p_words in zip(p_units, passage_word_sets):
                cos_sim = float(np.clip(np.dot(s_unit, p_unit), 0.0, 1.0))
                lex_cov = (
                    len(s_words & p_words) / float(len(s_words))
                    if s_words
                    else 0.0
                )
                support = max(cos_sim, 0.40 * cos_sim + 0.60 * lex_cov)
                if support > best_sent_support:
                    best_sent_support = support
            sent_scores.append(best_sent_support)
            if best_sent_support >= self.min_faithful_threshold:
                supported_count += 1

        overall = float(np.mean(sent_scores)) if sent_scores else 0.0
        return FaithfulnessResult(
            score=round(float(np.clip(overall, 0.0, 1.0)), 4),
            method=FaithfulnessMethod.SIMILARITY_KEYWORD_FALLBACK,
            is_faithful=overall >= self.min_faithful_threshold,
            supported_claims=supported_count,
            total_claims=len(sentences),
        )
