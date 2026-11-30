"""Re-exports coverage and gap schemas from `contracts` (architecture.md §3.0)."""
from contracts.common import CoverageLevel, GapType, QueryIntent
from contracts.core_schemas import (
    CoverageAuditResult,
    CoverageCell,
    GapItem,
    SubQuestion,
)

__all__ = [
    "CoverageAuditResult",
    "CoverageCell",
    "CoverageLevel",
    "GapItem",
    "GapType",
    "QueryIntent",
    "SubQuestion",
]

