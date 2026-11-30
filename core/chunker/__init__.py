"""
Module 0 (Part B): Semantic Heading-Aware Chunker & 28 Feature Extractor Package.
"""
from __future__ import annotations

from core.chunker.chunk_features import (
    compute_direct_answer_bluf_score,
    compute_entity_clarity_score,
    compute_flesch_reading_ease,
    compute_heading_relevance,
    compute_keyword_density,
    compute_scannability_score,
    compute_structured_answer_density,
    detect_question_and_faq_pattern,
    extract_chunk_features_1_to_20,
    populate_retrieval_and_jev_features,
    split_sentences,
    split_words,
)
from core.chunker.chunk_validator import ChunkValidationError, ChunkValidator
from core.chunker.heading_aware_chunker import HeadingAwareChunker, RawSectionBlock

__all__ = [
    "ChunkValidationError",
    "ChunkValidator",
    "HeadingAwareChunker",
    "RawSectionBlock",
    "compute_direct_answer_bluf_score",
    "compute_entity_clarity_score",
    "compute_flesch_reading_ease",
    "compute_heading_relevance",
    "compute_keyword_density",
    "compute_scannability_score",
    "compute_structured_answer_density",
    "detect_question_and_faq_pattern",
    "extract_chunk_features_1_to_20",
    "populate_retrieval_and_jev_features",
    "split_sentences",
    "split_words",
]

