"""
Retrieval Frequency, Rank Consistency, Baseline Quality Score & Canonical Rank-Weighted GEO_Score
(Module 2 B-02, methodology.md §1.4, §1.5 & §3.2).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from contracts.core_schemas import ContentChunk
from core.chunker.chunk_features import DEFINITIONAL_PATTERNS


@dataclass
class ChunkSimulationStats:
    """Aggregated retrieval statistics for a single chunk across N simulation runs."""

    chunk_id: str
    times_retrieved: int = 0
    ranks_observed: List[int] = field(default_factory=list)
    bm25_scores: List[float] = field(default_factory=list)
    dense_scores: List[float] = field(default_factory=list)
    rrf_scores: List[float] = field(default_factory=list)
    jev_total_scores: List[float] = field(default_factory=list)
    jev_maxsim_scores: List[float] = field(default_factory=list)
    jev_drift_scores: List[float] = field(default_factory=list)

    def retrieval_frequency(self, total_runs: int) -> float:
        if total_runs <= 0:
            return 0.0
        return round(min(1.0, max(0.0, float(self.times_retrieved) / float(total_runs))), 4)

    def avg_rank(self, top_k: int) -> float:
        """
        Mean rank across runs where the chunk was retrieved.
        Never-retrieved chunks (times_retrieved == 0) receive penalty rank K + 1 (methodology.md §1.5).
        """
        if not self.ranks_observed:
            return float(max(1, int(top_k)) + 1)
        return round(float(np.mean(self.ranks_observed)), 4)

    def rank_consistency(self) -> float:
        """Standard deviation of observed ranks (lower is more consistent)."""
        if len(self.ranks_observed) <= 1:
            return 0.0
        return round(float(np.std(self.ranks_observed, ddof=0)), 4)

    def mean_bm25(self) -> float:
        return round(float(np.mean(self.bm25_scores)), 4) if self.bm25_scores else 0.0

    def mean_dense(self) -> float:
        return (
            round(float(np.clip(np.mean(self.dense_scores), 0.0, 1.0)), 4)
            if self.dense_scores
            else 0.0
        )

    def mean_rrf(self) -> float:
        return (
            round(float(np.clip(np.mean(self.rrf_scores), 0.0, 1.0)), 4)
            if self.rrf_scores
            else 0.0
        )

    def mean_jev_total(self) -> Optional[float]:
        if not self.jev_total_scores:
            return None
        return round(float(np.clip(np.mean(self.jev_total_scores), 0.0, 1.0)), 4)

    def mean_jev_maxsim(self) -> float:
        if not self.jev_maxsim_scores:
            return 0.0
        return round(float(np.clip(np.mean(self.jev_maxsim_scores), 0.0, 1.0)), 4)

    def mean_jev_drift(self) -> float:
        if not self.jev_drift_scores:
            return 0.0
        return round(float(np.clip(np.mean(self.jev_drift_scores), 0.0, 1.0)), 4)


def compute_baseline_chunk_quality_score(
    chunk: ContentChunk,
    dense_similarity: float,
) -> float:
    """
    Deterministic Baseline Chunk Score (methodology.md §3.2):
      Score_Base = 0.4 * Similarity + 0.3 * HeadingRelevance + 0.2 * StructureScore + 0.1 * PositionScore
    where:
      - Similarity in [0, 1]
      - HeadingRelevance in [0, 1]
      - StructureScore = 0.5 * Scannability + 0.5 * StructuredReadiness_chunk
        (StructuredReadiness_chunk = 1 if chunk contains list, table, or definition pattern, else 0)
      - PositionScore = 1 - 0.5 * position_ratio in [0.5, 1.0]
    """
    f = chunk.features
    sim = float(np.clip(dense_similarity, 0.0, 1.0))
    heading_rel = float(np.clip(f.heading_relevance, 0.0, 1.0))
    scannability = float(np.clip(f.scannability_score, 0.0, 1.0))

    has_def = bool(DEFINITIONAL_PATTERNS.search(chunk.text))
    chunk_structured_readiness = (
        1.0 if (chunk.has_list or chunk.has_table or f.has_faq_pattern or has_def) else 0.0
    )
    structure_score = 0.5 * scannability + 0.5 * chunk_structured_readiness
    position_score = 1.0 - 0.5 * float(np.clip(chunk.position_ratio, 0.0, 1.0))

    score_base = (
        0.40 * sim
        + 0.30 * heading_rel
        + 0.20 * structure_score
        + 0.10 * position_score
    )
    return round(float(np.clip(score_base, 0.0, 1.0)), 4)


def compute_geo_and_plain_retrieval_scores(
    target_chunks: Sequence[ContentChunk],
    stats_by_chunk_id: Dict[str, ChunkSimulationStats],
    total_runs: int,
    top_k: int,
) -> Tuple[float, float]:
    """
    Compute canonical v2.1 page-level GEO_Score and Plain Retrieval Frequency (%)
    over target page chunks T (methodology.md §1.5):
      GEO_Score = 100 * (sum_{c in T} Frequency(c) * (1 / Rank(c))) / (sum_{c in T} (1 / Rank(c)))
    Never-retrieved chunks (Frequency(c) == 0) get penalty rank Rank(c) = K + 1 so they still
    enter the denominator.
    Returns (geo_score_0_to_100, plain_frequency_pct_0_to_100).
    """
    if not target_chunks or total_runs <= 0:
        return 0.0, 0.0

    k_val = max(1, int(top_k))
    penalty_rank = float(k_val + 1)

    weighted_num = 0.0
    weight_denom = 0.0
    freqs: List[float] = []

    for chunk in target_chunks:
        cid = str(chunk.chunk_id)
        st = stats_by_chunk_id.get(cid)
        if st is None or st.times_retrieved == 0:
            freq = 0.0
            rank_c = penalty_rank
        else:
            freq = st.retrieval_frequency(total_runs)
            rank_c = max(1.0, st.avg_rank(k_val))

        inv_rank = 1.0 / rank_c
        weighted_num += freq * inv_rank
        weight_denom += inv_rank
        freqs.append(freq)

    geo_score = (weighted_num / max(weight_denom, 1e-9)) * 100.0
    plain_freq_pct = (sum(freqs) / float(len(freqs))) * 100.0
    return (
        round(float(np.clip(geo_score, 0.0, 100.0)), 2),
        round(float(np.clip(plain_freq_pct, 0.0, 100.0)), 2),
    )

