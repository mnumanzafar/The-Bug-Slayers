"""
Module 9 (B-09 & NIAI Module 6 Unsupervised Learning): Content Strategy Planner.
Implements:
  1. Unsupervised Topic Clustering (K-Means++ / Density-based HDBSCAN-style clustering)
  2. 2D SVD/PCA Dimensionality Reduction (`x_2d`, `y_2d`) & Exact Silhouette Score in [-1, 1]
  3. Keyword & Section Cannibalization Detector (`CannibalizationIssue`)
  4. Outdated Content Refresh Recommender (`RefreshRecommendation`)
  5. 12-Week Prioritized Content Calendar (`ContentCalendarItem`)
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional, Sequence, Tuple
from uuid import UUID

import numpy as np

from contracts.common import GapType
from contracts.core_schemas import (
    CannibalizationIssue,
    ContentCalendarItem,
    ContentChunk,
    ContentStrategyResult,
    CoverageAuditResult,
    GapItem,
    PageData,
    RefreshRecommendation,
    SubQuestion,
    TopicClusterNode,
)
from core.authenticity.trust_signals import _parse_date_candidate, detect_freshness_signal
from core.embedder.bge_embedder import BGEEmbedder
from core.retrieval.interfaces import EmbeddingModelProtocol


def _unit_rows(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.where(norms < 1e-12, 1.0, norms)
    return (mat / norms).astype(np.float32)


def project_embeddings_2d_svd(embeddings: np.ndarray) -> np.ndarray:
    """
    NIAI Module 6 Dimensionality Reduction:
    Project `(N, D)` embeddings onto their top-2 principal components via centered SVD.
    Returns `(N, 2)` float32 coordinates scaled to `[-1.0, 1.0]`.
    """
    n = len(embeddings)
    if n == 0:
        return np.zeros((0, 2), dtype=np.float32)
    if n == 1:
        return np.zeros((1, 2), dtype=np.float32)

    centered = embeddings.astype(np.float64) - np.mean(embeddings, axis=0, keepdims=True)
    try:
        u, s, _vt = np.linalg.svd(centered, full_matrices=False)
        coords = u[:, :2] * s[:2]
        if coords.shape[1] < 2:
            coords = np.pad(coords, ((0, 0), (0, 2 - coords.shape[1])))
    except Exception:
        coords = centered[:, :2]

    max_abs = np.max(np.abs(coords), axis=0, keepdims=True)
    max_abs = np.where(max_abs < 1e-9, 1.0, max_abs)
    scaled = np.clip(coords / max_abs, -1.0, 1.0)
    return np.round(scaled.astype(np.float32), 4)


def kmeans_plus_plus_cosine(
    embeddings: np.ndarray,
    n_clusters: int,
    random_state: int = 42,
    max_iter: int = 40,
) -> np.ndarray:
    """
    NIAI Module 6 Unsupervised K-Means++ clustering over L2-normalized embeddings.
    Returns cluster labels in `0 .. K-1` of shape `(N,)`.
    """
    n = len(embeddings)
    k = max(1, min(int(n_clusters), n))
    if k == 1:
        return np.zeros((n,), dtype=np.int32)
    if k == n:
        return np.arange(n, dtype=np.int32)

    X = _unit_rows(embeddings)
    rng = np.random.default_rng(random_state)

    # K-Means++ initialization
    centers = np.zeros((k, X.shape[1]), dtype=np.float32)
    first_idx = int(rng.integers(0, n))
    centers[0] = X[first_idx]

    for c_i in range(1, k):
        sims = X @ centers[:c_i].T
        min_dists = np.maximum(0.0, 1.0 - np.max(sims, axis=1))
        dist_sq = min_dists**2
        total = float(np.sum(dist_sq))
        if total <= 1e-12:
            idx = int(rng.integers(0, n))
        else:
            probs = dist_sq / total
            idx = int(rng.choice(n, p=probs))
        centers[c_i] = X[idx]

    labels = np.zeros((n,), dtype=np.int32)
    for _ in range(max_iter):
        sims = X @ centers.T
        new_labels = np.argmax(sims, axis=1).astype(np.int32)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for c_i in range(k):
            mask = labels == c_i
            if np.any(mask):
                c_vec = np.mean(X[mask], axis=0, keepdims=True)
                centers[c_i] = _unit_rows(c_vec)[0]

    return labels


def compute_silhouette_score_cosine(
    embeddings: np.ndarray,
    labels: np.ndarray,
) -> Optional[float]:
    """
    Compute exact Silhouette Score in [-1.0, 1.0] using cosine distance d(x, y) = 1 - cos(x, y):
      s(i) = (b(i) - a(i)) / max(a(i), b(i))
    Returns `None` if fewer than 2 clusters or all points are singletons.
    """
    n = len(embeddings)
    unique_labels = np.unique(labels)
    if n < 3 or len(unique_labels) < 2 or len(unique_labels) >= n:
        return None

    X = _unit_rows(embeddings)
    dist_mat = np.clip(1.0 - (X @ X.T), 0.0, 2.0)
    np.fill_diagonal(dist_mat, 0.0)

    s_vals: List[float] = []
    for i in range(n):
        own_cluster = labels[i]
        own_mask = (labels == own_cluster) & (np.arange(n) != i)
        if not np.any(own_mask):
            s_vals.append(0.0)
            continue
        a_i = float(np.mean(dist_mat[i, own_mask]))

        b_i = float("inf")
        for other_c in unique_labels:
            if other_c == own_cluster:
                continue
            other_mask = labels == other_c
            if np.any(other_mask):
                mean_other = float(np.mean(dist_mat[i, other_mask]))
                if mean_other < b_i:
                    b_i = mean_other

        denom = max(a_i, b_i)
        s_i = ((b_i - a_i) / denom) if denom > 1e-12 else 0.0
        s_vals.append(float(np.clip(s_i, -1.0, 1.0)))

    return round(float(np.clip(np.mean(s_vals), -1.0, 1.0)), 4)


class ContentStrategyPlanner:
    """
    Executes Module 9 (`B-09`) Content Strategy: Topic Cluster Mapping, Cannibalization
    Detection, Content Refresh Recommendations, and 12-Week Content Calendar.
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        cannibalization_threshold: float = 0.82,
        staleness_threshold_days: int = 180,
        random_state: int = 42,
    ) -> None:
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.cannibalization_threshold = float(cannibalization_threshold)
        self.staleness_threshold_days = int(staleness_threshold_days)
        self.random_state = int(random_state)

    def build_topic_clusters(
        self,
        topic: str,
        sub_questions: Sequence[SubQuestion],
        coverage_result: Optional[CoverageAuditResult] = None,
        n_clusters: Optional[int] = None,
    ) -> Tuple[List[TopicClusterNode], Optional[float]]:
        """
        Cluster sub-questions into semantic TopicClusterNodes with 2D SVD coordinates
        and compute the Silhouette Score.
        """
        sq_list = list(sub_questions)
        if not sq_list:
            return [], None

        texts = [sq.text for sq in sq_list]
        emb = _unit_rows(np.asarray(self.embedder.encode(texts), dtype=np.float32))
        n = len(sq_list)
        k = n_clusters or max(2, min(5, int(round(np.sqrt(n)))))
        k = min(k, n)

        labels = kmeans_plus_plus_cosine(emb, n_clusters=k, random_state=self.random_state)
        sil_score = compute_silhouette_score_cosine(emb, labels)

        # Map sub_question_id -> target coverage score
        target_cov_by_sq: Dict[UUID, float] = {}
        if coverage_result is not None:
            for cell in coverage_result.matrix_cells:
                if cell.is_target:
                    target_cov_by_sq[cell.sub_question_id] = float(cell.coverage_score)
            for gap in coverage_result.gaps:
                if gap.sub_question_id not in target_cov_by_sq:
                    target_cov_by_sq[gap.sub_question_id] = float(gap.target_score)

        unique_clusters = sorted(set(int(x) for x in labels))
        centroids: List[np.ndarray] = []
        cluster_sq_lists: List[List[SubQuestion]] = []

        for c_id in unique_clusters:
            idxs = [i for i, lbl in enumerate(labels) if int(lbl) == c_id]
            c_sqs = [sq_list[i] for i in idxs]
            cluster_sq_lists.append(c_sqs)
            centroids.append(np.mean(emb[idxs], axis=0))

        centroid_mat = _unit_rows(np.vstack(centroids))
        coords_2d = project_embeddings_2d_svd(centroid_mat)

        # Identify pillar cluster (largest cluster or highest average importance)
        pillar_idx = int(
            np.argmax([len(grp) for grp in cluster_sq_lists])
        )

        nodes: List[TopicClusterNode] = []
        for idx, c_sqs in enumerate(cluster_sq_lists):
            cov_vals = [target_cov_by_sq.get(sq.sub_question_id, 0.60) for sq in c_sqs]
            mean_cov = round(float(np.clip(np.mean(cov_vals), 0.0, 1.0)), 4)

            if idx == pillar_idx:
                role = "pillar"
                label_str = f"Pillar: {topic or c_sqs[0].text[:45]}"
            elif mean_cov < 0.50:
                role = "missing"
                label_str = f"Missing Cluster: {c_sqs[0].text[:48]}"
            else:
                role = "cluster"
                label_str = f"Cluster {idx + 1}: {c_sqs[0].text[:48]}"

            nodes.append(
                TopicClusterNode(
                    cluster_id=f"cluster_{idx + 1}",
                    label=label_str,
                    role=role,  # type: ignore[arg-type]
                    coverage_score=mean_cov,
                    x_2d=float(coords_2d[idx, 0]),
                    y_2d=float(coords_2d[idx, 1]),
                    sub_questions=[sq.text for sq in c_sqs],
                )
            )

        return nodes, sil_score

    def detect_cannibalization(
        self,
        target_pages: Sequence[PageData],
        target_chunks: Sequence[ContentChunk],
    ) -> List[CannibalizationIssue]:
        """
        Detect keyword/topic cannibalization across multiple target pages or duplicate sections
        within the target site (`embedding_similarity >= cannibalization_threshold`).
        """
        issues: List[CannibalizationIssue] = []

        # 1. Cross-page cannibalization when multiple target pages exist
        t_pages = [p for p in target_pages if p.is_target]
        if len(t_pages) >= 2:
            page_texts = [
                f"{p.title} {' '.join(p.h1_tags)} {' '.join(p.h2_tags)} {p.clean_text[:600]}"
                for p in t_pages
            ]
            p_emb = _unit_rows(np.asarray(self.embedder.encode(page_texts), dtype=np.float32))
            sim_mat = p_emb @ p_emb.T
            for i in range(len(t_pages)):
                for j in range(i + 1, len(t_pages)):
                    sim = float(np.clip(sim_mat[i, j], 0.0, 1.0))
                    if sim >= self.cannibalization_threshold:
                        shared_topic = t_pages[i].title or t_pages[j].title or "Overlapping Target Pages"
                        issues.append(
                            CannibalizationIssue(
                                topic_or_query=shared_topic[:90],
                                competing_urls=[t_pages[i].url, t_pages[j].url],
                                embedding_similarity=round(sim, 4),
                                recommendation=(
                                    f"Consolidate '{t_pages[j].url}' into '{t_pages[i].url}' with a 301 redirect "
                                    "or differentiate their H1/title search intent."
                                ),
                            )
                        )

        # 2. Intra-page or multi-chunk section cannibalization
        t_chunks = [c for c in target_chunks if c.is_target and c.heading_text.strip()]
        if len(t_chunks) >= 2 and not issues:
            c_texts = [f"{c.heading_text}: {c.text[:350]}" for c in t_chunks]
            c_emb = _unit_rows(np.asarray(self.embedder.encode(c_texts), dtype=np.float32))
            sim_mat = c_emb @ c_emb.T
            for i in range(len(t_chunks)):
                for j in range(i + 1, len(t_chunks)):
                    sim = float(np.clip(sim_mat[i, j], 0.0, 1.0))
                    if sim >= self.cannibalization_threshold:
                        issues.append(
                            CannibalizationIssue(
                                topic_or_query=f"Competing Sections: '{t_chunks[i].heading_text}' vs '{t_chunks[j].heading_text}'",
                                competing_urls=[
                                    f"{t_chunks[i].source_url}#{t_chunks[i].heading_text[:30]}",
                                    f"{t_chunks[j].source_url}#{t_chunks[j].heading_text[:30]}",
                                ],
                                embedding_similarity=round(sim, 4),
                                recommendation=(
                                    f"Merge duplicate sections '{t_chunks[i].heading_text}' and "
                                    f"'{t_chunks[j].heading_text}' into a single authoritative answer block."
                                ),
                            )
                        )

        return issues

    def generate_refresh_recommendations(
        self,
        target_pages: Sequence[PageData],
        gaps: Sequence[GapItem],
        reference_now: Optional[datetime] = None,
    ) -> List[RefreshRecommendation]:
        """
        Evaluate page freshness and Type D / outdated gaps to build `RefreshRecommendation` items.
        """
        now = reference_now or datetime.now(timezone.utc)
        recs: List[RefreshRecommendation] = []

        for page in target_pages:
            if not page.is_target:
                continue
            date_str, _f_score = detect_freshness_signal(page, reference_now=now)
            if date_str is not None:
                dt = _parse_date_candidate(date_str)
                staleness = max(0, (now - dt).days) if dt is not None else 365
            else:
                staleness = 365

            if staleness >= self.staleness_threshold_days or date_str is None:
                updates = [
                    "Update publication/modification date in Schema.org (`dateModified`) and visible byline.",
                    "Refresh statistics, benchmarks, and external citations to current year primary sources.",
                ]
                for g in gaps[:3]:
                    updates.append(f"Expand '{g.sub_question_text}' ({g.gap_type.value}).")
                recs.append(
                    RefreshRecommendation(
                        url=page.url,
                        detected_date=date_str,
                        staleness_days=staleness,
                        recommended_updates=updates,
                    )
                )

        return recs

    def build_content_calendar(
        self,
        gaps: Sequence[GapItem],
        max_weeks: int = 12,
    ) -> List[ContentCalendarItem]:
        """
        Schedule top detected content gaps across a 12-week editorial calendar (`ContentCalendarItem`).
        """
        if not gaps:
            return []

        gap_order = {
            GapType.GOLD: 0,
            GapType.TYPE_A: 1,
            GapType.TYPE_C: 2,
            GapType.TYPE_B: 3,
            GapType.TYPE_D: 4,
        }
        sorted_gaps = sorted(
            gaps,
            key=lambda g: (
                gap_order.get(g.gap_type, 5),
                -(g.best_competitor_score - g.target_score),
            ),
        )

        calendar: List[ContentCalendarItem] = []
        for idx, g in enumerate(sorted_gaps[: max(1, min(52, int(max_weeks)))]):
            week_num = idx + 1
            deficit = max(0.25, g.best_competitor_score - g.target_score)
            est_impact = round(
                float(np.clip((85.0 if g.gap_type == GapType.GOLD else 75.0 * deficit), 15.0, 95.0)),
                2,
            )
            action_verb = (
                "Publish First-Mover Authority Guide"
                if g.gap_type == GapType.GOLD
                else (
                    "Restructure into BLUF + HTML Table"
                    if g.gap_type == GapType.TYPE_C
                    else "Create Deep-Dive Section"
                )
            )
            calendar.append(
                ContentCalendarItem(
                    week_number=week_num,
                    title=f"Week {week_num}: {action_verb} — {g.sub_question_text[:70]}",
                    target_gap_type=g.gap_type,
                    target_sub_question=g.sub_question_text,
                    estimated_impact=est_impact,
                )
            )
        return calendar

    def generate_strategy(
        self,
        job_id: UUID,
        topic: str,
        target_pages: Sequence[PageData],
        target_chunks: Sequence[ContentChunk],
        sub_questions: Sequence[SubQuestion],
        coverage_result: Optional[CoverageAuditResult] = None,
        reference_now: Optional[datetime] = None,
    ) -> ContentStrategyResult:
        """
        Produce the complete Module 9 `ContentStrategyResult` for Page 10.
        """
        clusters, sil_score = self.build_topic_clusters(
            topic=topic,
            sub_questions=sub_questions,
            coverage_result=coverage_result,
        )
        cannibalization = self.detect_cannibalization(
            target_pages=target_pages,
            target_chunks=target_chunks,
        )
        gaps = coverage_result.gaps if coverage_result is not None else []
        refresh_recs = self.generate_refresh_recommendations(
            target_pages=target_pages,
            gaps=gaps,
            reference_now=reference_now,
        )
        calendar = self.build_content_calendar(gaps=gaps)

        return ContentStrategyResult(
            job_id=job_id,
            clusters=clusters,
            silhouette_score=sil_score,
            cannibalization_issues=cannibalization,
            refresh_recommendations=refresh_recs,
            calendar=calendar,
        )

