"""
Module 11 (V-01, V-02, V-03): Competitor Discovery Agent package.
"""
from core.competitor_discovery.classifier_and_scorer import (
    AUTHORITY_REFERENCE_DOMAINS,
    SERP_AGGREGATOR_DOMAINS,
    classify_candidate_domain,
    compute_comp_score,
    compute_entity_jaccard_overlap,
    compute_semantic_similarity_metrics,
    compute_sub_question_overlap,
    evaluate_competitor_confirmation,
)
from core.competitor_discovery.discovery_agent import CompetitorDiscoveryAgent

__all__ = [
    "AUTHORITY_REFERENCE_DOMAINS",
    "SERP_AGGREGATOR_DOMAINS",
    "classify_candidate_domain",
    "compute_comp_score",
    "compute_entity_jaccard_overlap",
    "compute_semantic_similarity_metrics",
    "compute_sub_question_overlap",
    "evaluate_competitor_confirmation",
    "CompetitorDiscoveryAgent",
]

