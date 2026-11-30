"""
Module 22 — SEO Copilot RAG Chatbot (V-70).

Answers natural-language questions over:
1. The current audit's findings and crawled content (`audit_item`)
2. Curated official documentation knowledge base (`official_docs` — Google Search
   Central, Schema.org, web.dev CWV, and Methodology v2.1 formulas)

Every answer is verified with Module 4's `FaithfulnessChecker`. When no passage
supports the question or faithfulness fails, Copilot refuses with:
"I don't have evidence for that".

v2_modules_spec.md §22, methodology.md §13.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Literal, Optional, Sequence, Tuple
from uuid import UUID

import numpy as np

from contracts.common import EvidenceLabel
from contracts.v2_schemas import (
    CopilotChatRequest,
    CopilotChatResponse,
    CopilotCitation,
)
from core.chunker.chunk_features import STOPWORDS_EN, split_words
from core.embedder.bge_embedder import BGEEmbedder
from core.rag_evidence.faithfulness_checker import FaithfulnessChecker
from core.retrieval.interfaces import EmbeddingModelProtocol

REFUSAL_MESSAGE = "I don't have evidence for that"


@dataclass(frozen=True)
class KnowledgeEntry:
    """Single indexed entry in the Copilot knowledge base."""

    source_type: Literal["audit_item", "official_docs"]
    label: str
    reference_id: str
    text: str


# Curated Official Documentation Knowledge Base (attributed, non-social, non-paywalled)
OFFICIAL_DOCS_KB: Tuple[KnowledgeEntry, ...] = (
    KnowledgeEntry(
        source_type="official_docs",
        label="[Docs ▸ Structured Data Intro (Google Search Central)]",
        reference_id="https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data",
        text=(
            "Google Search uses structured data in JSON-LD format to understand page content "
            "and enable rich results. Required properties must be present for eligibility, "
            "and @id entity identifiers link Organization, Person, and Article nodes."
        ),
    ),
    KnowledgeEntry(
        source_type="official_docs",
        label="[Docs ▸ Schema.org FAQPage & HowTo Specification]",
        reference_id="https://schema.org/FAQPage",
        text=(
            "FAQPage structured data contains a mainEntity array of Question items, each with "
            "an acceptedAnswer of type Answer. Direct, concise answers improve Answer Engine "
            "Optimization (AEO) and passage retrieval readiness."
        ),
    ),
    KnowledgeEntry(
        source_type="official_docs",
        label="[Docs ▸ Core Web Vitals Thresholds (web.dev)]",
        reference_id="https://web.dev/articles/vitals",
        text=(
            "Core Web Vitals measure page experience: Largest Contentful Paint (LCP) should be "
            "2.5 seconds or less, Interaction to Next Paint (INP) should be 200 milliseconds "
            "or less, and Cumulative Layout Shift (CLS) should be 0.1 or less."
        ),
    ),
    KnowledgeEntry(
        source_type="official_docs",
        label="[Docs ▸ Robots.txt & AI Crawlers Specification]",
        reference_id="https://developers.google.com/search/docs/crawling-indexing/robots/intro",
        text=(
            "robots.txt controls crawler access per User-agent such as GPTBot, Google-Extended, "
            "PerplexityBot, and ClaudeBot. Blocking AI crawlers prevents generative engines from "
            "indexing and citing target pages."
        ),
    ),
    KnowledgeEntry(
        source_type="official_docs",
        label="[Docs ▸ Methodology v2.1 — GEO Score & Hybrid RRF]",
        reference_id="methodology.md#section-1",
        text=(
            "Hybrid retrieval combines BM25 lexical ranks and Dense semantic ranks via Reciprocal "
            "Rank Fusion RRF_Score(C) = 1/(k + Rank_BM25) + 1/(k + Rank_Dense) with k=60. "
            "Stochastic simulation runs N=10 iterations with Gaussian noise sigma=0.01 and 85% pool subsampling."
        ),
    ),
    KnowledgeEntry(
        source_type="official_docs",
        label="[Docs ▸ Methodology v2.1 — Unified Visibility Score v2]",
        reference_id="methodology.md#section-14",
        text=(
            "Unified Visibility Score v2 weights Site Health (0.20), GEO Retrieval Readiness (0.20), "
            "Content Coverage (0.15), AI Visibility Share of Model (0.20), Content Authenticity (0.15), "
            "and Brand Truth (0.10), renormalizing weights over available components."
        ),
    ),
)


def _content_tokens(text: str) -> set[str]:
    return {
        w.lower()
        for w in split_words(text or "")
        if len(w) > 2 and w.lower() not in STOPWORDS_EN
    }


def _unit_vec(vec: np.ndarray) -> np.ndarray:
    arr = np.asarray(vec, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(arr))
    return (arr / norm) if norm > 1e-12 else arr


class SEOCopilot:
    """
    Module 22 Grounded RAG Chatbot over current audit findings and official docs.
    Reuses Module 4's `FaithfulnessChecker` and strictly refuses unsupported queries.
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        faithfulness_checker: Optional[FaithfulnessChecker] = None,
        min_retrieval_score: float = 0.22,
        min_lexical_overlap: int = 1,
    ) -> None:
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.faithfulness_checker = faithfulness_checker or FaithfulnessChecker(
            embedder=self.embedder,
            min_faithful_threshold=0.45,
        )
        self.min_retrieval_score = float(min_retrieval_score)
        self.min_lexical_overlap = int(min_lexical_overlap)
        self._audit_entries: Dict[UUID, List[KnowledgeEntry]] = {}

    def index_audit_items(
        self,
        job_id: UUID,
        items: Sequence[Dict[str, str]],
    ) -> int:
        """
        Index audit findings, chunks, or check results for a specific `job_id`.

        Each dict in `items` should provide:
        - `label`: e.g. `"[Audit ▸ Retrieval #12]"` or `"[Audit ▸ Tech Check #04]"`
        - `reference_id`: e.g. `"page-4-chunk-12"`
        - `text`: grounded text description of the finding
        """
        entries: List[KnowledgeEntry] = []
        for idx, item in enumerate(items, 1):
            text = (item.get("text") or "").strip()
            if not text:
                continue
            label = item.get("label") or f"[Audit ▸ Item #{idx}]"
            ref_id = item.get("reference_id") or f"audit-item-{idx}"
            entries.append(
                KnowledgeEntry(
                    source_type="audit_item",
                    label=label,
                    reference_id=ref_id,
                    text=text,
                )
            )
        self._audit_entries[job_id] = entries
        return len(entries)

    def _retrieve_candidates(
        self,
        job_id: UUID,
        question: str,
        top_k: int = 3,
    ) -> List[Tuple[KnowledgeEntry, float]]:
        """Retrieve top-K audit + official doc entries ranked by hybrid lexical + semantic score."""
        pool: List[KnowledgeEntry] = list(self._audit_entries.get(job_id, [])) + list(
            OFFICIAL_DOCS_KB
        )
        if not pool:
            return []

        q_tokens = _content_tokens(question)
        if not q_tokens:
            return []

        q_vec = _unit_vec(self.embedder.encode(question))
        texts = [entry.text for entry in pool]
        mat = np.asarray(self.embedder.encode(texts), dtype=np.float32)
        if mat.ndim == 1:
            mat = mat.reshape(1, -1)

        scored: List[Tuple[KnowledgeEntry, float]] = []
        for entry, row in zip(pool, mat):
            e_tokens = _content_tokens(entry.text) | _content_tokens(entry.label)
            overlap_count = len(q_tokens & e_tokens)
            if overlap_count < self.min_lexical_overlap:
                continue

            lex_ratio = overlap_count / float(max(1, len(q_tokens)))
            cos_sim = float(np.clip(np.dot(q_vec, _unit_vec(row)), 0.0, 1.0))
            combined = 0.55 * lex_ratio + 0.45 * cos_sim

            if combined >= self.min_retrieval_score:
                scored.append((entry, combined))

        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[: max(1, top_k)]

    def chat(self, request: CopilotChatRequest) -> CopilotChatResponse:
        """
        Answer a user question with strict grounding and faithfulness verification.
        If no supporting evidence exists or faithfulness fails, returns `REFUSAL_MESSAGE`.
        """
        candidates = self._retrieve_candidates(
            job_id=request.job_id,
            question=request.question,
            top_k=3,
        )

        if not candidates:
            return CopilotChatResponse(
                job_id=request.job_id,
                question=request.question,
                answer=REFUSAL_MESSAGE,
                citations=[],
                refused_for_lack_of_evidence=True,
                faithfulness_score=0.0,
                evidence_label=EvidenceLabel.RULE,
            )

        # Synthesize grounded answer strictly from retrieved passages
        top_entries = [entry for entry, _ in candidates]
        passages = [entry.text for entry in top_entries]

        synthesized_parts: List[str] = []
        citations: List[CopilotCitation] = []
        for entry in top_entries[:2]:
            synthesized_parts.append(f"{entry.text} {entry.label}")
            citations.append(
                CopilotCitation(
                    source_type=entry.source_type,
                    label=entry.label,
                    reference_id=entry.reference_id,
                    snippet=entry.text[:240],
                )
            )

        answer_text = " ".join(synthesized_parts)

        # Verify faithfulness using Module 4's FaithfulnessChecker
        verification = self.faithfulness_checker.verify_synthesized_answer_against_passages(
            answer_text=answer_text,
            source_passages=passages,
        )

        if not verification.is_faithful:
            return CopilotChatResponse(
                job_id=request.job_id,
                question=request.question,
                answer=REFUSAL_MESSAGE,
                citations=[],
                refused_for_lack_of_evidence=True,
                faithfulness_score=verification.score,
                evidence_label=EvidenceLabel.RULE,
            )

        has_audit_item = any(c.source_type == "audit_item" for c in citations)
        label = EvidenceLabel.OBSERVED if has_audit_item else EvidenceLabel.RULE

        return CopilotChatResponse(
            job_id=request.job_id,
            question=request.question,
            answer=answer_text,
            citations=citations,
            refused_for_lack_of_evidence=False,
            faithfulness_score=verification.score,
            evidence_label=label,
        )

