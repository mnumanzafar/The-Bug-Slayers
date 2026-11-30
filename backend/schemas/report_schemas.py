"""Re-exports recommendation and unified report schemas from `contracts` (architecture.md §3.0)."""
from contracts.common import ConformalInterval, EvidenceLabel, PriorityLevel
from contracts.core_schemas import (
    BeforeAfterComparison,
    RecommendationItem,
    Roadmap306090,
    ScoreComparisonDelta,
    UnifiedReport,
)
from contracts.v2_schemas import UnifiedScoreV2Breakdown

__all__ = [
    "BeforeAfterComparison",
    "ConformalInterval",
    "EvidenceLabel",
    "PriorityLevel",
    "RecommendationItem",
    "Roadmap306090",
    "ScoreComparisonDelta",
    "UnifiedReport",
    "UnifiedScoreV2Breakdown",
]

