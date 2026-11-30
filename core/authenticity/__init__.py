"""
Module 10 (B-10): Content Authenticity, Trust & E-E-A-T v1 package.
"""
from core.authenticity.eeat_scorer import AuthenticityV1Auditor
from core.authenticity.trust_signals import (
    compute_faq_pattern_score,
    compute_originality_score,
    count_expert_quotes,
    count_sourced_statistics,
    detect_author_signal,
    detect_freshness_signal,
    evaluate_credible_citations,
    is_credible_authority_url,
)

__all__ = [
    "AuthenticityV1Auditor",
    "compute_faq_pattern_score",
    "compute_originality_score",
    "count_expert_quotes",
    "count_sourced_statistics",
    "detect_author_signal",
    "detect_freshness_signal",
    "evaluate_credible_citations",
    "is_credible_authority_url",
]

