"""Re-exports RAG evidence schemas from `contracts` (architecture.md §3.0)."""
from contracts.common import FaithfulnessMethod
from contracts.core_schemas import (
    EvidenceCollection,
    EvidencePassage,
    GapEvidenceCard,
)

__all__ = [
    "EvidenceCollection",
    "EvidencePassage",
    "FaithfulnessMethod",
    "GapEvidenceCard",
]

