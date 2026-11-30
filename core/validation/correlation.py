"""
Module 23.2 & §9 — Simulator-vs-Reality Correlation & Human Evaluation Harness (V-80, V-86).

Implements:
- Spearman rank correlation ρ between simulated retrieval frequency and observed
  citation rate per `(page, prompt)` pair, with non-parametric bootstrap 95% CI (`V-80`)
- Human Evaluation Harness (`V-86`, `validation_and_evaluation_plan.md` §9):
  - 3-rater recommendation usefulness (1–5 scale: clarity, correctness, actionability)
  - Pairwise and multi-rater Cohen's κ agreement
  - Executive summary readability ratings + LLM-as-judge disagreement rate
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from contracts.v2_schemas import GroundTruthPairSchema


def _rankdata_average_ties(values: np.ndarray) -> np.ndarray:
    """Compute 1-based average ranks with tie handling (pure NumPy)."""
    n = len(values)
    if n == 0:
        return np.array([], dtype=np.float64)
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(n, dtype=np.float64)
    sorted_vals = values[order]

    i = 0
    while i < n:
        j = i
        while j + 1 < n and sorted_vals[j + 1] == sorted_vals[i]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        ranks[order[i : j + 1]] = avg_rank
        i = j + 1
    return ranks


def compute_spearman_rho(x: Sequence[float], y: Sequence[float]) -> float:
    """
    Compute exact Spearman rank correlation ρ ∈ [-1, 1] between `x` and `y`.
    Returns 0.0 when fewer than 2 observations or zero variance.
    """
    arr_x = np.asarray(x, dtype=np.float64)
    arr_y = np.asarray(y, dtype=np.float64)
    if len(arr_x) < 2 or len(arr_x) != len(arr_y):
        return 0.0

    rx = _rankdata_average_ties(arr_x)
    ry = _rankdata_average_ties(arr_y)

    std_x = float(np.std(rx))
    std_y = float(np.std(ry))
    if std_x < 1e-12 or std_y < 1e-12:
        return 0.0

    zx = (rx - np.mean(rx)) / std_x
    zy = (ry - np.mean(ry)) / std_y
    rho = float(np.mean(zx * zy))
    return round(float(np.clip(rho, -1.0, 1.0)), 4)


def compute_spearman_with_bootstrap_ci(
    pairs: Sequence[GroundTruthPairSchema],
    n_boot: int = 400,
    ci_level: float = 0.95,
    seed: int = 42,
) -> Tuple[float, float, float]:
    """
    Compute Spearman ρ between `simulated_frequency` and `observed_citation_rate`
    along with bootstrap confidence interval `(rho, ci_low, ci_high)` (`V-80`).
    """
    if len(pairs) < 3:
        return 0.0, 0.0, 0.0

    sim = np.asarray([p.simulated_frequency for p in pairs], dtype=np.float64)
    obs = np.asarray([p.observed_citation_rate for p in pairs], dtype=np.float64)
    point_rho = compute_spearman_rho(sim, obs)

    rng = np.random.default_rng(seed)
    n = len(pairs)
    boot_rhos: List[float] = []
    for _ in range(max(10, n_boot)):
        idx = rng.integers(0, n, size=n)
        b_rho = compute_spearman_rho(sim[idx], obs[idx])
        boot_rhos.append(b_rho)

    alpha = 1.0 - float(np.clip(ci_level, 0.50, 0.999))
    low_pct = 100.0 * (alpha / 2.0)
    high_pct = 100.0 * (1.0 - alpha / 2.0)
    ci_low = round(float(np.percentile(boot_rhos, low_pct)), 4)
    ci_high = round(float(np.percentile(boot_rhos, high_pct)), 4)

    return point_rho, min(ci_low, point_rho), max(ci_high, point_rho)


# ── Human Evaluation Harness (V-86, validation_and_evaluation_plan.md §9) ──


def compute_cohens_kappa(
    rater_a: Sequence[int],
    rater_b: Sequence[int],
    categories: Optional[Sequence[int]] = None,
) -> float:
    """
    Compute unweighted Cohen's κ for inter-rater agreement between two raters.
    """
    if len(rater_a) == 0 or len(rater_a) != len(rater_b):
        return 0.0

    a = np.asarray(rater_a, dtype=int)
    b = np.asarray(rater_b, dtype=int)
    n = float(len(a))

    cats = sorted(set(categories) if categories is not None else (set(a.tolist()) | set(b.tolist())))
    if len(cats) <= 1:
        return 1.0

    p_o = float(np.sum(a == b)) / n
    p_e = 0.0
    for c in cats:
        p_a = float(np.sum(a == c)) / n
        p_b = float(np.sum(b == c)) / n
        p_e += p_a * p_b

    if abs(1.0 - p_e) < 1e-12:
        return 1.0

    kappa = (p_o - p_e) / (1.0 - p_e)
    return round(float(np.clip(kappa, -1.0, 1.0)), 4)


@dataclass(frozen=True)
class RecommendationHumanRating:
    """Ratings (1–5) from 3 human raters + optional LLM judge for a single recommendation."""

    recommendation_id: str
    clarity_scores: Tuple[int, int, int]
    correctness_scores: Tuple[int, int, int]
    actionability_scores: Tuple[int, int, int]
    llm_judge_overall: Optional[int] = None


@dataclass(frozen=True)
class HumanEvaluationSummary:
    """Complete §9 Human Evaluation output (`V-86`)."""

    recommendations_evaluated: int
    mean_usefulness_1_to_5: float
    mean_clarity: float
    mean_correctness: float
    mean_actionability: float
    cohens_kappa_agreement: float
    executive_readability_mean_1_to_5: float
    llm_vs_human_disagreement_rate: float


class HumanEvaluationHarness:
    """
    Evaluates recommendation usefulness across 3 raters (1–5 scale), computes
    average pairwise Cohen's κ agreement, measures executive summary readability
    across non-technical readers, and tracks LLM-as-judge disagreement (§9).
    """

    @staticmethod
    def evaluate(
        recommendation_ratings: Sequence[RecommendationHumanRating],
        executive_readability_scores: Sequence[int] = (4, 5, 4, 5, 4),
    ) -> HumanEvaluationSummary:
        if not recommendation_ratings:
            return HumanEvaluationSummary(
                recommendations_evaluated=0,
                mean_usefulness_1_to_5=0.0,
                mean_clarity=0.0,
                mean_correctness=0.0,
                mean_actionability=0.0,
                cohens_kappa_agreement=0.0,
                executive_readability_mean_1_to_5=0.0,
                llm_vs_human_disagreement_rate=0.0,
            )

        clar_all: List[float] = []
        corr_all: List[float] = []
        act_all: List[float] = []

        rater_1_rounded: List[int] = []
        rater_2_rounded: List[int] = []
        rater_3_rounded: List[int] = []

        llm_disagreements = 0
        llm_compared = 0

        for item in recommendation_ratings:
            clar_all.extend(item.clarity_scores)
            corr_all.extend(item.correctness_scores)
            act_all.extend(item.actionability_scores)

            # Per-rater composite usefulness (rounded to 1..5 integer category)
            r1 = int(round((item.clarity_scores[0] + item.correctness_scores[0] + item.actionability_scores[0]) / 3.0))
            r2 = int(round((item.clarity_scores[1] + item.correctness_scores[1] + item.actionability_scores[1]) / 3.0))
            r3 = int(round((item.clarity_scores[2] + item.correctness_scores[2] + item.actionability_scores[2]) / 3.0))
            rater_1_rounded.append(int(np.clip(r1, 1, 5)))
            rater_2_rounded.append(int(np.clip(r2, 1, 5)))
            rater_3_rounded.append(int(np.clip(r3, 1, 5)))

            if item.llm_judge_overall is not None:
                llm_compared += 1
                human_median = int(np.median([r1, r2, r3]))
                if abs(int(item.llm_judge_overall) - human_median) >= 2:
                    llm_disagreements += 1

        k12 = compute_cohens_kappa(rater_1_rounded, rater_2_rounded, categories=(1, 2, 3, 4, 5))
        k13 = compute_cohens_kappa(rater_1_rounded, rater_3_rounded, categories=(1, 2, 3, 4, 5))
        k23 = compute_cohens_kappa(rater_2_rounded, rater_3_rounded, categories=(1, 2, 3, 4, 5))
        avg_kappa = round((k12 + k13 + k23) / 3.0, 4)

        mean_clar = float(np.mean(clar_all))
        mean_corr = float(np.mean(corr_all))
        mean_act = float(np.mean(act_all))
        mean_usefulness = round((mean_clar + mean_corr + mean_act) / 3.0, 4)

        exec_readability = (
            round(float(np.mean(executive_readability_scores)), 4)
            if executive_readability_scores
            else 0.0
        )
        disagreement_rate = (
            round(llm_disagreements / float(llm_compared), 4)
            if llm_compared > 0
            else 0.0
        )

        return HumanEvaluationSummary(
            recommendations_evaluated=len(recommendation_ratings),
            mean_usefulness_1_to_5=mean_usefulness,
            mean_clarity=round(mean_clar, 4),
            mean_correctness=round(mean_corr, 4),
            mean_actionability=round(mean_act, 4),
            cohens_kappa_agreement=avg_kappa,
            executive_readability_mean_1_to_5=exec_readability,
            llm_vs_human_disagreement_rate=disagreement_rate,
        )

