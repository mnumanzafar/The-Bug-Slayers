"""
Module 10 (B-10): Content Authenticity, Trust & E-E-A-T v1 Composite Auditor.
Produces `AuthenticityV1Result` combining:
  - Author detection & credentials
  - Content freshness (recency decay)
  - Credible primary/academic citations (.gov, .edu, peer-reviewed, standards)
  - Originality score (near-duplicate shingle check)
  - Expert quotes & sourced statistics counts
  - FAQ content pattern score
  - AIO Entity Clarity score (2-sentence window)
  - SXO Content Scannability score (ParagraphBrevity + BulletRatio + SubheadingDensity)
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional, Sequence
from uuid import UUID

import numpy as np

from contracts.common import EvidenceLabel
from contracts.core_schemas import AuthenticityV1Result, ContentChunk, PageData
from core.authenticity.trust_signals import (
    compute_faq_pattern_score,
    compute_originality_score,
    count_expert_quotes,
    count_sourced_statistics,
    detect_author_signal,
    detect_freshness_signal,
    evaluate_credible_citations,
)
from core.chunker.chunk_features import (
    compute_entity_clarity_score,
    compute_scannability_score,
    split_sentences,
    split_words,
)


class AuthenticityV1Auditor:
    """
    Executes the Module 10 (`B-10`) Content Authenticity, Trust & E-E-A-T v1 audit on a page.
    """

    def audit_page(
        self,
        job_id: UUID,
        page: PageData,
        target_chunks: Optional[Sequence[ContentChunk]] = None,
        reference_chunks: Optional[Sequence[ContentChunk]] = None,
        reference_now: Optional[datetime] = None,
    ) -> AuthenticityV1Result:
        """
        Evaluate all Module 10 trust, authenticity, entity clarity, and scannability signals
        and return a validated `AuthenticityV1Result`.
        """
        chunks = list(target_chunks or [])
        refs = list(reference_chunks or [])

        author_detected, author_name = detect_author_signal(page)
        last_updated_date, freshness_score = detect_freshness_signal(
            page=page,
            reference_now=reference_now,
        )
        credible_count, credible_score = evaluate_credible_citations(page)

        if chunks:
            originality_score = compute_originality_score(
                target_chunks=chunks,
                reference_chunks=refs,
            )
        else:
            originality_score = 1.0 if (page.clean_text and len(page.clean_text.strip()) >= 100) else 0.0

        full_text = page.clean_text or " ".join(c.text for c in chunks)
        expert_quotes_count = count_expert_quotes(full_text)
        sourced_stats_count = count_sourced_statistics(full_text)

        faq_pattern_score = compute_faq_pattern_score(page=page, target_chunks=chunks)

        if chunks:
            total_words = sum(max(1, c.word_count) for c in chunks)
            entity_clarity = (
                sum(c.features.entity_clarity * max(1, c.word_count) for c in chunks)
                / float(total_words)
            )
            scannability = (
                sum(c.features.scannability_score * max(1, c.word_count) for c in chunks)
                / float(total_words)
            )
        else:
            words = split_words(full_text)
            sents = split_sentences(full_text)
            entity_clarity = compute_entity_clarity_score(full_text)
            scannability = compute_scannability_score(
                chunk_text=full_text,
                word_count=len(words),
                sentence_count=len(sents),
                heading_depth=2 if page.h2_tags else (1 if page.h1_tags else 0),
                has_list=bool("<ul" in (page.html_raw or "").lower() or "<ol" in (page.html_raw or "").lower()),
                has_table=bool("<table" in (page.html_raw or "").lower()),
            )

        entity_clarity_score = round(float(np.clip(entity_clarity, 0.0, 1.0)), 4)
        scannability_score = round(float(np.clip(scannability, 0.0, 1.0)), 4)

        author_norm = 1.0 if author_detected else 0.0
        quotes_norm = min(1.0, expert_quotes_count / 2.0)
        stats_norm = min(1.0, sourced_stats_count / 3.0)

        # Weighted E-E-A-T & Trust composite score (0-100)
        composite_0_1 = (
            0.16 * author_norm
            + 0.14 * freshness_score
            + 0.18 * credible_score
            + 0.14 * originality_score
            + 0.09 * quotes_norm
            + 0.09 * stats_norm
            + 0.06 * faq_pattern_score
            + 0.07 * entity_clarity_score
            + 0.07 * scannability_score
        )
        eeat_composite_score = round(float(np.clip(composite_0_1 * 100.0, 0.0, 100.0)), 2)

        return AuthenticityV1Result(
            job_id=job_id,
            page_id=page.page_id,
            author_detected=author_detected,
            author_name=author_name,
            last_updated_date=last_updated_date,
            freshness_score=freshness_score,
            credible_citations_count=credible_count,
            credible_citation_score=credible_score,
            originality_score=originality_score,
            expert_quotes_count=expert_quotes_count,
            sourced_stats_count=sourced_stats_count,
            faq_pattern_score=faq_pattern_score,
            entity_clarity_score=entity_clarity_score,
            scannability_score=scannability_score,
            eeat_composite_score=eeat_composite_score,
            evidence_label=EvidenceLabel.RULE,
        )

