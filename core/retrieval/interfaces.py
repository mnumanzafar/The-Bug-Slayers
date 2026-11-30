"""
Core interfaces and contract bridges for Module 2 Retrieval and JEV Engine (`core/retrieval/jev_engine.py`).
Locks the interaction between `JointEmbeddingEngine`, `ContentChunk`, and `ChunkFeatures28` (Features 27 & 28).
"""
from __future__ import annotations

from typing import List, Optional, Protocol, Sequence, Tuple, Union, runtime_checkable

import numpy as np

from contracts.common import EvidenceLabel
from contracts.core_schemas import ChunkFeatures28, ContentChunk
from core.retrieval.jev_engine import JEVRepresentation, JEVScoreResult, JointEmbeddingEngine


@runtime_checkable
class EmbeddingModelProtocol(Protocol):
    """Protocol satisfied by SentenceTransformer, ONNX embedder, and test deterministic encoders."""

    def encode(self, sentences: Union[str, Sequence[str]]) -> np.ndarray:
        ...


@runtime_checkable
class RetrieverProtocol(Protocol):
    """Protocol satisfied by BM25, Dense, Hybrid RRF, and JEV retrievers."""

    def retrieve(self, query: str, top_k: int = 5) -> List[Tuple[str, float]]:
        ...


def split_chunk_sentences_for_jev(chunk_text: str) -> List[str]:
    """
    Splits chunk text using the exact sentence segmentation logic of
    `JointEmbeddingEngine.encode_chunk_jev` so `score_pair(..., chunk_sentences=...)`
    always matches `sim_matrix.shape[1]` for Pillar 4 sub-span evidence highlighting.
    """
    sentences = [
        s.strip()
        for s in chunk_text.replace("?", ".").replace("!", ".").split(".")
        if len(s.strip()) > 10
    ]
    if not sentences:
        return [chunk_text]
    return sentences


def encode_content_chunk_jev(
    engine: JointEmbeddingEngine,
    chunk: ContentChunk,
    anchor_questions: Optional[List[str]] = None,
) -> JEVRepresentation:
    """
    Encodes a validated `ContentChunk` contract into a `JEVRepresentation`
    and updates Feature 28 (`jev_context_drift`) in-place on `chunk.features`.
    """
    rep = engine.encode_chunk_jev(
        chunk_id=str(chunk.chunk_id),
        chunk_text=chunk.text,
        heading_path=chunk.heading_path,
        anchor_questions=anchor_questions,
        modality=chunk.modality,
    )
    drift_clamped = float(np.clip(rep.context_drift_score, 0.0, 1.0))
    chunk.features.jev_context_drift = round(drift_clamped, 4)
    return rep


def score_query_against_chunk_jev(
    engine: JointEmbeddingEngine,
    query_jev: JEVRepresentation,
    chunk: ContentChunk,
    chunk_jev: JEVRepresentation,
) -> JEVScoreResult:
    """
    Computes the Tri-Modal JEV score (`S_JEV`) between a query and a `ContentChunk`,
    extracts the Pillar 4 best-matching sentence span, and populates
    Features 27 (`jev_colbert_maxsim`) and 28 (`jev_context_drift`) on `chunk.features`.
    """
    sentences = split_chunk_sentences_for_jev(chunk.text)
    result = engine.score_pair(
        query_jev=query_jev,
        chunk_jev=chunk_jev,
        chunk_sentences=sentences,
    )
    chunk.features.jev_colbert_maxsim = float(np.clip(result.colbert_maxsim_score, 0.0, 1.0))
    chunk.features.jev_context_drift = float(np.clip(result.context_drift, 0.0, 1.0))
    result.evidence_label = EvidenceLabel.SIMULATED.value
    return result


def update_features_with_jev_result(
    features: ChunkFeatures28,
    jev_result: JEVScoreResult,
) -> ChunkFeatures28:
    """
    Returns an updated `ChunkFeatures28` instance with JEV Features 27 & 28 populated.
    """
    features.jev_colbert_maxsim = float(np.clip(jev_result.colbert_maxsim_score, 0.0, 1.0))
    features.jev_context_drift = float(np.clip(jev_result.context_drift, 0.0, 1.0))
    return features

