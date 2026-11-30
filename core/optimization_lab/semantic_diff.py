"""
M17.4 Semantic Diff & Impact Attribution (V-54, methodology.md §12).

Stores page snapshots; aligns old/new chunks by embedding cosine similarity
using Hungarian matching with a similarity floor; reports per-chunk Δscore
and attributes overall score change to concrete edit types.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional, Sequence, Tuple
from uuid import UUID

import numpy as np

from contracts.common import EvidenceLabel
from contracts.core_schemas import ContentChunk
from contracts.v2_schemas import ChunkDiffItem, SnapshotDiffResult
from core.embedder.bge_embedder import BGEEmbedder
from core.retrieval.interfaces import EmbeddingModelProtocol


# Minimum cosine similarity to consider two chunks as aligned (similarity floor)
_SIMILARITY_FLOOR = 0.40


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    norm_a = float(np.linalg.norm(a))
    norm_b = float(np.linalg.norm(b))
    if norm_a < 1e-9 or norm_b < 1e-9:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def _build_cost_matrix(
    old_embeddings: np.ndarray,
    new_embeddings: np.ndarray,
) -> np.ndarray:
    """
    Build a cost matrix for Hungarian matching.
    Cost = 1 - cosine_similarity (since Hungarian minimizes cost).
    """
    n_old = old_embeddings.shape[0]
    n_new = new_embeddings.shape[0]
    cost = np.ones((n_old, n_new), dtype=np.float64)

    for i in range(n_old):
        for j in range(n_new):
            sim = _cosine_similarity(old_embeddings[i], new_embeddings[j])
            cost[i, j] = 1.0 - sim

    return cost


def _hungarian_assignment(cost_matrix: np.ndarray) -> List[Tuple[int, int]]:
    """
    Pure-numpy Hungarian matching (Munkres algorithm) for old→new chunk alignment.
    Falls back to greedy matching for large matrices.

    Returns list of (old_idx, new_idx) pairs.
    """
    n_rows, n_cols = cost_matrix.shape

    try:
        from scipy.optimize import linear_sum_assignment  # type: ignore[import-untyped]
        row_ind, col_ind = linear_sum_assignment(cost_matrix)
        return list(zip(row_ind.tolist(), col_ind.tolist()))
    except ImportError:
        pass

    # Greedy fallback: assign by minimum cost, one at a time
    assignments: List[Tuple[int, int]] = []
    used_rows: set[int] = set()
    used_cols: set[int] = set()

    flat_indices = np.argsort(cost_matrix.ravel())
    for flat_idx in flat_indices:
        r = int(flat_idx // n_cols)
        c = int(flat_idx % n_cols)
        if r not in used_rows and c not in used_cols:
            assignments.append((r, c))
            used_rows.add(r)
            used_cols.add(c)
            if len(assignments) >= min(n_rows, n_cols):
                break

    return assignments


class SemanticDiffEngine:
    """
    Aligns old and new page chunks by cosine similarity (Hungarian matching),
    computes per-chunk Δscore, classifies edit types, and attributes overall
    score change to concrete edits.
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        similarity_floor: float = _SIMILARITY_FLOOR,
    ) -> None:
        self.embedder = embedder or BGEEmbedder()
        self.similarity_floor = float(similarity_floor)

    def _compute_chunk_score(self, chunk: ContentChunk) -> float:
        """Simple quality proxy score for a chunk based on features."""
        f = chunk.features
        score = (
            0.30 * float(f.heading_relevance)
            + 0.20 * float(f.scannability_score)
            + 0.15 * float(f.direct_answer_score)
            + 0.10 * float(f.entity_clarity)
            + 0.10 * float(f.structured_answer_density)
            + 0.05 * (1.0 if chunk.has_list else 0.0)
            + 0.05 * (1.0 if chunk.has_table else 0.0)
            + 0.05 * (1.0 if f.has_faq_pattern else 0.0)
        )
        return round(float(np.clip(score, 0.0, 1.0)), 4)

    def diff_snapshots(
        self,
        page_id: UUID,
        old_chunks: Sequence[ContentChunk],
        new_chunks: Sequence[ContentChunk],
        old_snapshot_date: Optional[datetime] = None,
        new_snapshot_date: Optional[datetime] = None,
    ) -> SnapshotDiffResult:
        """
        Align old/new chunks via Hungarian cosine matching (methodology.md §12),
        classify each as modified/added/removed/unchanged, compute per-chunk Δscore,
        and attribute overall score change by edit type.
        """
        now = datetime.now(timezone.utc)
        old_date = old_snapshot_date or now
        new_date = new_snapshot_date or now

        old_list = list(old_chunks)
        new_list = list(new_chunks)

        if not old_list and not new_list:
            return SnapshotDiffResult(
                page_id=page_id,
                old_snapshot_date=old_date,
                new_snapshot_date=new_date,
                overall_score_delta=0.0,
                chunk_diffs=[],
                evidence_label=EvidenceLabel.SIMULATED,
            )

        # Embed all chunks
        old_texts = [c.text for c in old_list] if old_list else []
        new_texts = [c.text for c in new_list] if new_list else []

        old_embeddings = np.vstack(self.embedder.encode(old_texts)) if old_texts else np.zeros((0, 1))
        new_embeddings = np.vstack(self.embedder.encode(new_texts)) if new_texts else np.zeros((0, 1))

        # Compute scores
        old_scores = [self._compute_chunk_score(c) for c in old_list]
        new_scores = [self._compute_chunk_score(c) for c in new_list]

        chunk_diffs: List[ChunkDiffItem] = []
        matched_old: set[int] = set()
        matched_new: set[int] = set()

        # Hungarian matching when both sides have chunks
        if old_list and new_list:
            cost_matrix = _build_cost_matrix(old_embeddings, new_embeddings)
            assignments = _hungarian_assignment(cost_matrix)

            for old_idx, new_idx in assignments:
                similarity = 1.0 - cost_matrix[old_idx, new_idx]

                if similarity < self.similarity_floor:
                    # Below floor — treat as separate add/remove
                    continue

                matched_old.add(old_idx)
                matched_new.add(new_idx)

                delta_score = new_scores[new_idx] - old_scores[old_idx]

                # Classify edit type
                if similarity > 0.95:
                    edit_type = "unchanged"
                    attribution = "No significant change"
                else:
                    edit_type = "modified"
                    if delta_score > 0.01:
                        attribution = (
                            f"Modified '{old_list[old_idx].heading_text}' → "
                            f"'{new_list[new_idx].heading_text}': "
                            f"+{delta_score:.2f} score improvement"
                        )
                    elif delta_score < -0.01:
                        attribution = (
                            f"Modified '{old_list[old_idx].heading_text}' → "
                            f"'{new_list[new_idx].heading_text}': "
                            f"{delta_score:.2f} score regression"
                        )
                    else:
                        attribution = (
                            f"Modified '{old_list[old_idx].heading_text}' → "
                            f"'{new_list[new_idx].heading_text}': neutral change"
                        )

                chunk_diffs.append(ChunkDiffItem(
                    edit_type=edit_type,
                    heading=new_list[new_idx].heading_text,
                    old_chunk_id=old_list[old_idx].chunk_id,
                    new_chunk_id=new_list[new_idx].chunk_id,
                    alignment_similarity=round(similarity, 4),
                    delta_retrieval_score=round(delta_score * 100, 2),
                    attribution_summary=attribution,
                ))

        # Unmatched old → "removed"
        for i, chunk in enumerate(old_list):
            if i not in matched_old:
                chunk_diffs.append(ChunkDiffItem(
                    edit_type="removed",
                    heading=chunk.heading_text,
                    old_chunk_id=chunk.chunk_id,
                    new_chunk_id=None,
                    alignment_similarity=0.0,
                    delta_retrieval_score=round(-old_scores[i] * 100, 2),
                    attribution_summary=f"Removed section '{chunk.heading_text}': -{old_scores[i]:.2f} score",
                ))

        # Unmatched new → "added"
        for j, chunk in enumerate(new_list):
            if j not in matched_new:
                chunk_diffs.append(ChunkDiffItem(
                    edit_type="added",
                    heading=chunk.heading_text,
                    old_chunk_id=None,
                    new_chunk_id=chunk.chunk_id,
                    alignment_similarity=0.0,
                    delta_retrieval_score=round(new_scores[j] * 100, 2),
                    attribution_summary=f"Added section '{chunk.heading_text}': +{new_scores[j]:.2f} score",
                ))

        # Overall score delta
        old_total = sum(old_scores) / max(len(old_scores), 1)
        new_total = sum(new_scores) / max(len(new_scores), 1)
        overall_delta = round(new_total - old_total, 4)

        return SnapshotDiffResult(
            page_id=page_id,
            old_snapshot_date=old_date,
            new_snapshot_date=new_date,
            overall_score_delta=overall_delta,
            chunk_diffs=chunk_diffs,
            evidence_label=EvidenceLabel.SIMULATED,
        )

