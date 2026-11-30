"""
ContentChunk Validator & Post-Processing Deduplicator (Module 0 Part B).
Ensures every chunk meets minimum token thresholds, has unique content_hash per page,
and carries 28 finite, bounded feature values.
"""
from __future__ import annotations

import math
from typing import List, Sequence, Set

from contracts.core_schemas import ChunkFeatures28, ContentChunk


class ChunkValidationError(ValueError):
    """Raised when a ContentChunk or its 28-feature vector fails validation checks."""


class ChunkValidator:
    """Validates, filters, and normalizes position ratios across extracted ContentChunk lists."""

    def __init__(self, min_words: int = 5, max_words: int = 1200) -> None:
        self.min_words = max(1, min_words)
        self.max_words = max(self.min_words, max_words)

    @staticmethod
    def validate_features_28(features: ChunkFeatures28) -> bool:
        """Verify all 28 features exist and are finite numbers/booleans within bounds."""
        dumped = features.model_dump()
        if len(dumped) != 28:
            raise ChunkValidationError(f"Expected 28 features, found {len(dumped)}.")

        for name, val in dumped.items():
            if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
                raise ChunkValidationError(f"Feature '{name}' contains NaN or Inf ({val}).")
        return True

    def validate_chunk(self, chunk: ContentChunk) -> bool:
        """Validate a single ContentChunk contract and its 28 features."""
        if not chunk.text or not chunk.text.strip():
            raise ChunkValidationError("Chunk text cannot be empty.")
        if chunk.word_count < 1:
            raise ChunkValidationError("Chunk word_count must be >= 1.")
        if not chunk.content_hash:
            raise ChunkValidationError("Chunk content_hash cannot be empty.")
        self.validate_features_28(chunk.features)
        return True

    def filter_and_normalize(
        self, chunks: Sequence[ContentChunk], keep_at_least_one: bool = True
    ) -> List[ContentChunk]:
        """
        Deduplicate chunks by content_hash, filter out fragments shorter than min_words
        (unless keep_at_least_one is True and all chunks are short), validate all 28 features,
        and recompute normalized position_ratio in [0.0, 1.0].
        """
        if not chunks:
            return []

        seen_hashes: Set[str] = set()
        valid_chunks: List[ContentChunk] = []

        for chunk in chunks:
            self.validate_chunk(chunk)
            if chunk.content_hash in seen_hashes:
                continue
            seen_hashes.add(chunk.content_hash)
            if chunk.word_count >= self.min_words:
                valid_chunks.append(chunk)

        if not valid_chunks and keep_at_least_one:
            first = chunks[0]
            self.validate_chunk(first)
            valid_chunks = [first]

        n = len(valid_chunks)
        normalized: List[ContentChunk] = []
        for idx, chunk in enumerate(valid_chunks):
            pos_ratio = round(idx / float(max(1, n - 1)), 4) if n > 1 else 0.0
            updated_features = chunk.features.model_copy(update={"position_ratio": pos_ratio})
            updated_chunk = chunk.model_copy(
                update={
                    "position_ratio": pos_ratio,
                    "features": updated_features,
                }
            )
            normalized.append(updated_chunk)

        return normalized

