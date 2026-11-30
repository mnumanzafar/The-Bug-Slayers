"""
Reciprocal Rank Fusion (RRF) Engine (Module 2 B-02, methodology.md §1.3.3).
Formula:
  RRF(d) = sum_{m in M} 1 / (k + r_m(d)),  default k = 60
where r_m(d) >= 1 is the 1-based rank of chunk d in ranked list m.
"""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple


def compute_rrf_scores(
    ranked_lists: Sequence[Sequence[Tuple[str, float]]],
    k: int = 60,
    normalize: bool = False,
) -> Dict[str, float]:
    """
    Compute Reciprocal Rank Fusion scores across M ranked lists of (chunk_id, score).
    Each input list is assumed sorted from rank 1 (best) to rank N.
    If normalize=True, scales scores by theoretical maximum (M / (k + 1)) into [0.0, 1.0].
    """
    if not ranked_lists:
        return {}
    k_val = max(1, int(k))
    num_lists = len(ranked_lists)
    max_possible = float(num_lists) / float(k_val + 1)

    fused: Dict[str, float] = {}
    for r_list in ranked_lists:
        for rank_idx, (doc_id, _raw_score) in enumerate(r_list, start=1):
            contribution = 1.0 / float(k_val + rank_idx)
            fused[doc_id] = fused.get(doc_id, 0.0) + contribution

    if normalize and max_possible > 0.0:
        return {
            doc_id: round(min(1.0, val / max_possible), 6)
            for doc_id, val in fused.items()
        }
    return {doc_id: round(val, 6) for doc_id, val in fused.items()}


def reciprocal_rank_fusion(
    ranked_lists: Sequence[Sequence[Tuple[str, float]]],
    k: int = 60,
    top_k: int = 5,
    normalize: bool = False,
) -> List[Tuple[str, float]]:
    """
    Fuse multiple ranked retrieval lists using RRF (k=60) and return top_k (chunk_id, rrf_score) pairs.
    Deterministic tie-breaking: higher RRF score first, then lexicographical chunk_id.
    """
    scores = compute_rrf_scores(ranked_lists=ranked_lists, k=k, normalize=normalize)
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    return ranked[: max(1, int(top_k))]

