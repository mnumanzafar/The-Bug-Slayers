"""
Module 3 (B-03): Content Coverage & Semantic Gap Analyzer package (`core/coverage/`).
"""
from core.coverage.coverage_checker import (
    CoverageChecker,
    PageSubQuestionCoverage,
    map_score_to_coverage_level,
)
from core.coverage.coverage_matrix import CoverageMatrixAnalyzer
from core.coverage.gap_detector import GapDetector
from core.coverage.opportunity_finder import (
    build_gold_opportunity_outline,
    compute_semantic_entity_coverage,
    extract_named_and_technical_entities,
    filter_gold_opportunities,
)

__all__ = [
    "CoverageChecker",
    "CoverageMatrixAnalyzer",
    "GapDetector",
    "PageSubQuestionCoverage",
    "build_gold_opportunity_outline",
    "compute_semantic_entity_coverage",
    "extract_named_and_technical_entities",
    "filter_gold_opportunities",
    "map_score_to_coverage_level",
]

