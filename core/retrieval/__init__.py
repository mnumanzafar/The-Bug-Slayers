"""
Module 2 Retrieval Engine package (`core/retrieval/`).
Exports BM25, Dense, Reciprocal Rank Fusion (RRF), Hybrid, JEV Engine,
QueryGenerator, FrequencyScorer, CrossEncoderReranker, AEOReadinessScorer,
StochasticRetrievalSimulator, IR evaluation metrics, and formal retrieval protocols.
"""
from core.retrieval.bm25_retriever import (
    BM25Retriever,
    normalize_urdu_text,
    tokenize_for_bm25,
)
from core.retrieval.dense_retriever import DenseRetriever
from core.retrieval.frequency_scorer import (
    ChunkSimulationStats,
    compute_baseline_chunk_quality_score,
    compute_geo_and_plain_retrieval_scores,
)
from core.retrieval.hybrid_retriever import HybridRetrievalHit, HybridRetriever
from core.retrieval.interfaces import (
    EmbeddingModelProtocol,
    RetrieverProtocol,
    encode_content_chunk_jev,
    score_query_against_chunk_jev,
    split_chunk_sentences_for_jev,
    update_features_with_jev_result,
)
from core.retrieval.jev_engine import (
    JEVRepresentation,
    JEVScoreResult,
    JointEmbeddingEngine,
)
from core.retrieval.query_generator import QueryGenerator
from core.retrieval.reranker import AEOReadinessScorer, CrossEncoderReranker
from core.retrieval.retrieval_metrics import (
    dcg_at_k,
    evaluate_retrieval_run,
    hit_at_k,
    mean_reciprocal_rank,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from core.retrieval.rrf import compute_rrf_scores, reciprocal_rank_fusion
from core.retrieval.stochastic_simulator import StochasticRetrievalSimulator

__all__ = [
    "AEOReadinessScorer",
    "BM25Retriever",
    "ChunkSimulationStats",
    "CrossEncoderReranker",
    "DenseRetriever",
    "EmbeddingModelProtocol",
    "HybridRetrievalHit",
    "HybridRetriever",
    "JEVRepresentation",
    "JEVScoreResult",
    "JointEmbeddingEngine",
    "QueryGenerator",
    "RetrieverProtocol",
    "StochasticRetrievalSimulator",
    "compute_baseline_chunk_quality_score",
    "compute_geo_and_plain_retrieval_scores",
    "compute_rrf_scores",
    "dcg_at_k",
    "encode_content_chunk_jev",
    "evaluate_retrieval_run",
    "hit_at_k",
    "mean_reciprocal_rank",
    "ndcg_at_k",
    "normalize_urdu_text",
    "precision_at_k",
    "recall_at_k",
    "reciprocal_rank",
    "reciprocal_rank_fusion",
    "score_query_against_chunk_jev",
    "split_chunk_sentences_for_jev",
    "tokenize_for_bm25",
    "update_features_with_jev_result",
]
