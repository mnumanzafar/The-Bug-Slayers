"""
Module 1 (B-01): Technical SEO, AEO & GEO Readiness Engine package.
"""
from core.technical_seo.auditor import TechnicalSEOAuditor
from core.technical_seo.consistency_checker import (
    ConsistencyAnalysis,
    InternalLinkAnalysis,
    evaluate_cross_page_consistency,
    evaluate_internal_link_quality,
)
from core.technical_seo.schema_validator import (
    SchemaEntityValidation,
    SchemaOrgValidator,
    SchemaValidationSummary,
)

__all__ = [
    "ConsistencyAnalysis",
    "InternalLinkAnalysis",
    "SchemaEntityValidation",
    "SchemaOrgValidator",
    "SchemaValidationSummary",
    "TechnicalSEOAuditor",
    "evaluate_cross_page_consistency",
    "evaluate_internal_link_quality",
]
