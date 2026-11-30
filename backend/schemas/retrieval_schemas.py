"""Re-exports retrieval schemas from `contracts` (architecture.md §3.0)."""
from contracts.common import QueryGenerationMode, RetrievalMethod
from contracts.core_schemas import (
    ChunkFixSuggestion,
    ChunkRetrievalScore,
    RetrievalAuditResult,
    SHAPFeatureContribution,
)

__all__ = [
    "ChunkFixSuggestion",
    "ChunkRetrievalScore",
    "QueryGenerationMode",
    "RetrievalAuditResult",
    "RetrievalMethod",
    "SHAPFeatureContribution",
]

