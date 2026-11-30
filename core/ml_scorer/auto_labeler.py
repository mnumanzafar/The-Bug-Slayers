"""
Engine 5 (B-11 & V-81): Weak-then-Real Auto-Labeling Pipeline & 28-Feature Vectorizer.
Converts ContentChunk objects with populated ChunkFeatures28 into TrainingSampleSchema
records and NumPy matrices (X, y, weights).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
from urllib.parse import urlparse
from uuid import UUID

import numpy as np

from contracts.core_schemas import ChunkFeatures28, ContentChunk, TrainingSampleSchema

CANONICAL_FEATURE_NAMES: Tuple[str, ...] = (
    "word_count",
    "sentence_count",
    "char_count",
    "heading_depth",
    "position_ratio",
    "has_list",
    "has_table",
    "has_code",
    "has_question",
    "keyword_density",
    "avg_sentence_length",
    "readability_score",
    "unique_word_ratio",
    "link_density",
    "heading_relevance",
    "has_faq_pattern",
    "direct_answer_score",
    "entity_clarity",
    "scannability_score",
    "structured_answer_density",
    "bm25_score",
    "dense_similarity",
    "hybrid_rrf_score",
    "retrieval_frequency",
    "avg_rank",
    "rank_consistency",
    "jev_colbert_maxsim",
    "jev_context_drift",
)

# Features used by ML classifier when predicting retrieval probability without target leakage
# (Features 24-25 retrieval_frequency and avg_rank define the weak supervision label y,
# so we zero or exclude direct label-leakage columns during supervised training while keeping all 28 dimensions).
LEAKAGE_FEATURE_INDICES: Tuple[int, ...] = (23, 24, 25)


def features_to_vector(
    features: ChunkFeatures28,
    mask_label_leakage: bool = False,
) -> np.ndarray:
    """
    Convert a `ChunkFeatures28` instance into a 28-dimensional float32 vector
    in the canonical feature order.
    """
    vec = np.array(
        [
            float(features.word_count),
            float(features.sentence_count),
            float(features.char_count),
            float(features.heading_depth),
            float(features.position_ratio),
            1.0 if features.has_list else 0.0,
            1.0 if features.has_table else 0.0,
            1.0 if features.has_code else 0.0,
            1.0 if features.has_question else 0.0,
            float(features.keyword_density),
            float(features.avg_sentence_length),
            float(features.readability_score),
            float(features.unique_word_ratio),
            float(features.link_density),
            float(features.heading_relevance),
            1.0 if features.has_faq_pattern else 0.0,
            float(features.direct_answer_score),
            float(features.entity_clarity),
            float(features.scannability_score),
            float(features.structured_answer_density),
            float(features.bm25_score),
            float(features.dense_similarity),
            float(features.hybrid_rrf_score),
            float(features.retrieval_frequency),
            float(features.avg_rank),
            float(features.rank_consistency),
            float(features.jev_colbert_maxsim),
            float(features.jev_context_drift),
        ],
        dtype=np.float32,
    )
    if mask_label_leakage:
        for idx in LEAKAGE_FEATURE_INDICES:
            vec[idx] = 0.0
    return vec


class AutoLabelingPipeline:
    """
    Generates labeled training samples from simulated retrieval runs (`simulator_weak`)
    and merges optional real observed citation labels (`ground_truth_real`, V-81).
    """

    def __init__(
        self,
        positive_freq_threshold: float = 0.70,
        negative_freq_threshold: float = 0.0,
        include_intermediate_weak: bool = False,
    ) -> None:
        self.positive_freq_threshold = float(positive_freq_threshold)
        self.negative_freq_threshold = float(negative_freq_threshold)
        self.include_intermediate_weak = include_intermediate_weak

    @staticmethod
    def _extract_domain(url: str) -> str:
        try:
            host = (urlparse(url).hostname or "").lower()
            return host or "unknown.local"
        except Exception:
            return "unknown.local"

    def label_chunks(
        self,
        audit_id: UUID,
        query: str,
        chunks: Sequence[ContentChunk],
        ground_truth_overrides: Optional[Dict[UUID, int]] = None,
    ) -> List[TrainingSampleSchema]:
        """
        Produce `TrainingSampleSchema` items from chunks:
          - If `chunk.chunk_id` is in `ground_truth_overrides`, assign `ground_truth_real` label (0 or 1)
            with confidence 1.0.
          - Else if `retrieval_frequency >= positive_freq_threshold` (default >= 0.70, i.e., >= 7/10 runs),
            assign `simulator_weak` label 1.
          - Else if `retrieval_frequency <= negative_freq_threshold` (default == 0.0, i.e., 0/10 runs),
            assign `simulator_weak` label 0.
        """
        gt_map = ground_truth_overrides or {}
        samples: List[TrainingSampleSchema] = []

        for chunk in chunks:
            domain = self._extract_domain(chunk.source_url)
            freq = float(chunk.features.retrieval_frequency)

            if chunk.chunk_id in gt_map:
                raw_lbl = 1 if gt_map[chunk.chunk_id] >= 1 else 0
                samples.append(
                    TrainingSampleSchema(
                        audit_id=audit_id,
                        site_domain=domain,
                        query=query,
                        chunk_id=chunk.chunk_id,
                        features=chunk.features,
                        label=raw_lbl,  # type: ignore[arg-type]
                        label_source="ground_truth_real",
                        confidence=1.0,
                    )
                )
                continue

            if freq >= self.positive_freq_threshold:
                conf = min(1.0, 0.70 + 0.30 * ((freq - self.positive_freq_threshold) / max(1e-6, 1.0 - self.positive_freq_threshold)))
                samples.append(
                    TrainingSampleSchema(
                        audit_id=audit_id,
                        site_domain=domain,
                        query=query,
                        chunk_id=chunk.chunk_id,
                        features=chunk.features,
                        label=1,
                        label_source="simulator_weak",
                        confidence=round(float(conf), 4),
                    )
                )
            elif freq <= self.negative_freq_threshold:
                samples.append(
                    TrainingSampleSchema(
                        audit_id=audit_id,
                        site_domain=domain,
                        query=query,
                        chunk_id=chunk.chunk_id,
                        features=chunk.features,
                        label=0,
                        label_source="simulator_weak",
                        confidence=0.90,
                    )
                )
            elif self.include_intermediate_weak:
                lbl = 1 if freq >= 0.40 else 0
                samples.append(
                    TrainingSampleSchema(
                        audit_id=audit_id,
                        site_domain=domain,
                        query=query,
                        chunk_id=chunk.chunk_id,
                        features=chunk.features,
                        label=lbl,  # type: ignore[arg-type]
                        label_source="simulator_weak",
                        confidence=0.55,
                    )
                )

        return samples

    @staticmethod
    def samples_to_matrices(
        samples: Sequence[TrainingSampleSchema],
        mask_label_leakage: bool = True,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Convert a sequence of `TrainingSampleSchema` into `(X, y, sample_weights)`:
          - `X`: shape `(N, 28)` float32
          - `y`: shape `(N,)` int32 in `{0, 1}`
          - `sample_weights`: shape `(N,)` float32 (real ground-truth samples weighted 1.5x over weak labels)
        """
        if not samples:
            return (
                np.zeros((0, len(CANONICAL_FEATURE_NAMES)), dtype=np.float32),
                np.zeros((0,), dtype=np.int32),
                np.zeros((0,), dtype=np.float32),
            )

        X_rows: List[np.ndarray] = []
        y_vals: List[int] = []
        w_vals: List[float] = []

        for s in samples:
            X_rows.append(features_to_vector(s.features, mask_label_leakage=mask_label_leakage))
            y_vals.append(int(s.label))
            mult = 1.5 if s.label_source == "ground_truth_real" else 1.0
            w_vals.append(float(s.confidence * mult))

        return (
            np.vstack(X_rows).astype(np.float32),
            np.array(y_vals, dtype=np.int32),
            np.array(w_vals, dtype=np.float32),
        )

