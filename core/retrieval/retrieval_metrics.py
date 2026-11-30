"""
Information Retrieval (IR) Evaluation Metrics (validation_and_evaluation_plan.md §6, Module 2 & Module 23).
Implements:
  - Reciprocal Rank (RR) & Mean Reciprocal Rank (MRR)
  - Discounted Cumulative Gain (DCG@K) & Normalized DCG (NDCG@K, binary & graded)
  - Hit@K (Success@K)
  - Precision@K
  - Recall@K
"""
from __future__ import annotations

import math
from typing import Dict, Mapping, Sequence, Set, Union

RelevanceInput = Union[Set[str], Sequence[str], Mapping[str, float]]


def _to_relevance_dict(relevant: RelevanceInput) -> Dict[str, float]:
    if isinstance(relevant, Mapping):
        return {str(k): float(v) for k, v in relevant.items() if float(v) > 0.0}
    return {str(doc_id): 1.0 for doc_id in relevant}


def reciprocal_rank(
    retrieved_ids: Sequence[str],
    relevant: RelevanceInput,
) -> float:
    """
    Compute Reciprocal Rank: 1 / rank_of_first_relevant_item (or 0.0 if none found).
    """
    rel_map = _to_relevance_dict(relevant)
    if not rel_map or not retrieved_ids:
        return 0.0
    for idx, doc_id in enumerate(retrieved_ids, start=1):
        if str(doc_id) in rel_map:
            return round(1.0 / float(idx), 6)
    return 0.0


def mean_reciprocal_rank(
    batch_retrieved_ids: Sequence[Sequence[str]],
    batch_relevant: Sequence[RelevanceInput],
) -> float:
    """
    Compute Mean Reciprocal Rank (MRR) across a batch of queries.
    """
    if not batch_retrieved_ids or not batch_relevant:
        return 0.0
    n = min(len(batch_retrieved_ids), len(batch_relevant))
    if n == 0:
        return 0.0
    total_rr = sum(
        reciprocal_rank(batch_retrieved_ids[i], batch_relevant[i]) for i in range(n)
    )
    return round(total_rr / float(n), 6)


def dcg_at_k(relevances: Sequence[float], k: int = 10) -> float:
    """
    Compute Discounted Cumulative Gain at cut-off k:
      DCG@k = sum_{i=1}^{k} (2^{rel_i} - 1) / log2(i + 1)
    """
    limit = max(1, int(k))
    score = 0.0
    for idx, rel in enumerate(relevances[:limit], start=1):
        gain = (2.0 ** float(rel)) - 1.0
        discount = math.log2(float(idx) + 1.0)
        score += gain / discount
    return score


def ndcg_at_k(
    retrieved_ids: Sequence[str],
    relevant: RelevanceInput,
    k: int = 10,
) -> float:
    """
    Compute Normalized Discounted Cumulative Gain at cut-off k (NDCG@k) in [0.0, 1.0].
    Supports both binary sets of relevant IDs and graded {chunk_id: relevance_grade} dicts.
    """
    rel_map = _to_relevance_dict(relevant)
    if not rel_map or not retrieved_ids:
        return 0.0
    limit = max(1, int(k))
    actual_rels = [rel_map.get(str(doc_id), 0.0) for doc_id in retrieved_ids[:limit]]
    ideal_rels = sorted(rel_map.values(), reverse=True)[:limit]

    idcg = dcg_at_k(ideal_rels, k=limit)
    if idcg <= 1e-12:
        return 0.0
    dcg = dcg_at_k(actual_rels, k=limit)
    return round(min(1.0, max(0.0, dcg / idcg)), 6)


def hit_at_k(
    retrieved_ids: Sequence[str],
    relevant: RelevanceInput,
    k: int = 5,
) -> float:
    """
    Return 1.0 if at least one relevant item appears in top k, else 0.0.
    """
    rel_map = _to_relevance_dict(relevant)
    if not rel_map or not retrieved_ids:
        return 0.0
    limit = max(1, int(k))
    for doc_id in retrieved_ids[:limit]:
        if str(doc_id) in rel_map:
            return 1.0
    return 0.0


def precision_at_k(
    retrieved_ids: Sequence[str],
    relevant: RelevanceInput,
    k: int = 5,
) -> float:
    """
    Compute Precision@k = (# relevant items in top k) / k.
    """
    rel_map = _to_relevance_dict(relevant)
    limit = max(1, int(k))
    if not rel_map or not retrieved_ids:
        return 0.0
    hits = sum(1 for doc_id in retrieved_ids[:limit] if str(doc_id) in rel_map)
    return round(float(hits) / float(limit), 6)


def recall_at_k(
    retrieved_ids: Sequence[str],
    relevant: RelevanceInput,
    k: int = 5,
) -> float:
    """
    Compute Recall@k = (# relevant items in top k) / (total # relevant items).
    """
    rel_map = _to_relevance_dict(relevant)
    if not rel_map or not retrieved_ids:
        return 0.0
    limit = max(1, int(k))
    hits = sum(1 for doc_id in retrieved_ids[:limit] if str(doc_id) in rel_map)
    return round(float(hits) / float(len(rel_map)), 6)


def evaluate_retrieval_run(
    retrieved_ids: Sequence[str],
    relevant: RelevanceInput,
) -> Dict[str, float]:
    """
    Compute the standard IR evaluation suite (MRR, NDCG@5, NDCG@10, Hit@5, Precision@5, Recall@5).
    """
    return {
        "mrr": reciprocal_rank(retrieved_ids, relevant),
        "ndcg_at_5": ndcg_at_k(retrieved_ids, relevant, k=5),
        "ndcg_at_10": ndcg_at_k(retrieved_ids, relevant, k=10),
        "hit_at_5": hit_at_k(retrieved_ids, relevant, k=5),
        "precision_at_5": precision_at_k(retrieved_ids, relevant, k=5),
        "recall_at_5": recall_at_k(retrieved_ids, relevant, k=5),
    }

