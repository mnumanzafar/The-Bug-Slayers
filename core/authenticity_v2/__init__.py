"""
Module 16 — Content Authenticity v2 package.
"""
from core.authenticity_v2.auditor import AuthenticityV2Auditor, SiteAuthenticityDistribution
from core.authenticity_v2.calibration import (
    AILikenessCalibrator,
    AILikenessEvaluationReport,
    evaluate_scores,
    select_preferred_model,
)
from core.authenticity_v2.entity_graph_and_questions import (
    build_entity_graph,
    extract_entities,
    generate_expert_interview_questions,
    is_entity_defined,
)
from core.authenticity_v2.signals_and_scoring import (
    LEXICON_VERSION,
    classify_ai_likeness_band,
    compute_generic_content_score,
    compute_section_information_gains,
)

__all__ = [
    "AILikenessCalibrator",
    "AILikenessEvaluationReport",
    "AuthenticityV2Auditor",
    "LEXICON_VERSION",
    "SiteAuthenticityDistribution",
    "build_entity_graph",
    "classify_ai_likeness_band",
    "compute_generic_content_score",
    "compute_section_information_gains",
    "evaluate_scores",
    "extract_entities",
    "generate_expert_interview_questions",
    "is_entity_defined",
    "select_preferred_model",
]

