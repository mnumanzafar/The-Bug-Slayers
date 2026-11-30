"""
Module 4 (B-04): RAG Evidence Engine package.
"""
from core.rag_evidence.evidence_formatter import RAGEvidenceEngine
from core.rag_evidence.evidence_ranker import EvidenceRanker
from core.rag_evidence.evidence_retriever import EvidenceRetriever
from core.rag_evidence.faithfulness_checker import FaithfulnessChecker, FaithfulnessResult
from core.rag_evidence.relevance_checker import RelevanceChecker

__all__ = [
    "RAGEvidenceEngine",
    "EvidenceRanker",
    "EvidenceRetriever",
    "FaithfulnessChecker",
    "FaithfulnessResult",
    "RelevanceChecker",
]

