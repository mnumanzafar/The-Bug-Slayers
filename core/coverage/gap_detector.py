"""
Module 3 (B-03): Content Gap Detector (methodology.md §2.4).
Implements the exact v2.1 gap classification and precedence rules:
  - Gold Opportunity (GapType.GOLD): Target < 0.50 AND all References < 0.50
  - Type A (GapType.TYPE_A — Missing): Target < 0.50 AND at least one Reference >= 0.65
    (also covers Target < 0.50 when best Reference is in [0.50, 0.65))
  - Type B (GapType.TYPE_B — Weak): 0.50 <= Target < 0.65 AND at least one Reference >= 0.80
    (Takes strict precedence over Type C when both conditions hold!)
  - Type C (GapType.TYPE_C — Unstructured): max_{c in T} Sim(Q, c) < 0.65 AND mean_{c in Top3(T)} Sim(Q, c) >= 0.52
  - Type D (GapType.TYPE_D — Competitive): Target >= 0.50 AND (BestRef - Target) >= 0.20
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from contracts.common import GapType, PriorityLevel
from contracts.core_schemas import AuditConfig, GapItem, SubQuestion
from core.coverage.coverage_checker import PageSubQuestionCoverage


class GapDetector:
    """
    Classifies semantic content gaps comparing Target page coverage against Reference pages.
    """

    def __init__(self, config: Optional[AuditConfig] = None) -> None:
        self.config = config or AuditConfig()

    def classify_sub_question_gap(
        self,
        sub_question: SubQuestion,
        target_cov: PageSubQuestionCoverage,
        ref_covs: Sequence[PageSubQuestionCoverage],
        unstructured_mean_top3_threshold: float = 0.52,
        competitive_delta_threshold: float = 0.20,
    ) -> Optional[GapItem]:
        """
        Evaluate a single SubQuestion's Target vs Reference coverage and return a GapItem
        if a gap or Gold Opportunity exists, or None if the target page strongly covers it.
        Each gap carries at most ONE GapType label following methodology.md §2.4 precedence.
        """
        strong_th = self.config.coverage_threshold_strong   # default 0.80
        partial_th = self.config.coverage_threshold_partial  # default 0.65
        weak_th = self.config.coverage_threshold_weak        # default 0.50

        t_score = float(target_cov.coverage_score)
        t_mean_top3 = float(target_cov.mean_top3_similarity)

        best_ref_score = 0.0
        best_ref_url: Optional[str] = None
        if ref_covs:
            best_ref = max(ref_covs, key=lambda rc: rc.coverage_score)
            best_ref_score = float(best_ref.coverage_score)
            best_ref_url = best_ref.page_url

        gap_type: Optional[GapType] = None
        is_gold = False
        priority = PriorityLevel.MEDIUM
        action = ""

        # Case 1: Target < 0.50 (Not Covered on Target)
        if t_score < weak_th:
            if not ref_covs or best_ref_score < weak_th:
                # Gold Opportunity: Target < 0.50 AND all References < 0.50
                gap_type = GapType.GOLD
                is_gold = True
                priority = PriorityLevel.HIGH
                action = (
                    f"Gold Opportunity: Neither your page nor any competitor covers '{sub_question.text}'. "
                    f"Add a dedicated H2 section with a 50-word BLUF definition and bulleted facts to become the sole authoritative citation source."
                )
            elif best_ref_score >= partial_th:
                # Type A (Missing): Target < 0.50 AND at least one Reference >= 0.65
                gap_type = GapType.TYPE_A
                priority = PriorityLevel.HIGH
                action = (
                    f"Missing Topic (Type A): Target coverage is {t_score:.2f} while {best_ref_url or 'competitor'} "
                    f"scores {best_ref_score:.2f}. Author a new H2/H3 section directly answering '{sub_question.text}'."
                )
            elif t_mean_top3 >= unstructured_mean_top3_threshold:
                # Type C (Unstructured) when scattered mentions exist below 0.50 max
                gap_type = GapType.TYPE_C
                priority = PriorityLevel.MEDIUM
                action = (
                    f"Unstructured Content (Type C): Scattered mentions (mean Top-3 = {t_mean_top3:.2f}) lack a single cohesive section. "
                    f"Consolidate into a dedicated heading and answer-first paragraph."
                )
            else:
                # Target < 0.50 and best reference is in [0.50, 0.65)
                gap_type = GapType.TYPE_A
                priority = PriorityLevel.HIGH
                action = (
                    f"Missing Topic (Type A): Target fails minimum coverage ({t_score:.2f} < {weak_th:.2f}). "
                    f"Add a dedicated section answering '{sub_question.text}'."
                )

        # Case 2: 0.50 <= Target < 0.65 (Weakly Covered on Target)
        elif weak_th <= t_score < partial_th:
            is_type_b = bool(ref_covs and best_ref_score >= strong_th)
            is_type_c = bool(t_mean_top3 >= unstructured_mean_top3_threshold)
            is_type_d = bool(
                ref_covs and (best_ref_score - t_score) >= competitive_delta_threshold
            )

            # Precedence rule (methodology.md §2.4): Type B takes strict precedence over Type C!
            if is_type_b:
                gap_type = GapType.TYPE_B
                priority = (
                    PriorityLevel.HIGH
                    if sub_question.importance_weight >= 0.85
                    else PriorityLevel.MEDIUM
                )
                action = (
                    f"Weak Coverage (Type B): Target scores {t_score:.2f} vs competitor {best_ref_score:.2f} ({best_ref_url}). "
                    f"Expand section depth with concrete statistics, definitions, and structured lists."
                )
            elif is_type_c:
                gap_type = GapType.TYPE_C
                priority = PriorityLevel.MEDIUM
                action = (
                    f"Unstructured Coverage (Type C): Max chunk similarity is {t_score:.2f} (< {partial_th:.2f}) "
                    f"despite strong mean Top-3 similarity ({t_mean_top3:.2f} >= {unstructured_mean_top3_threshold:.2f}). "
                    f"Consolidate scattered paragraphs under a single explicit H2 heading with a BLUF opening."
                )
            elif is_type_d:
                gap_type = GapType.TYPE_D
                priority = PriorityLevel.MEDIUM
                action = (
                    f"Competitive Gap (Type D): Target trails {best_ref_url} by {(best_ref_score - t_score):.2f} points "
                    f"({t_score:.2f} vs {best_ref_score:.2f}). Strengthen direct-answer formatting and empirical examples."
                )
            else:
                gap_type = GapType.TYPE_B
                priority = PriorityLevel.LOW
                action = (
                    f"Weak Coverage (Type B): Section only weakly answers '{sub_question.text}' ({t_score:.2f}). "
                    f"Sharpen the opening 2 sentences to raise coverage above {partial_th:.2f}."
                )

        # Case 3: Target >= 0.65 (Partially or Strongly Covered on Target)
        else:
            if ref_covs and (best_ref_score - t_score) >= competitive_delta_threshold:
                gap_type = GapType.TYPE_D
                priority = PriorityLevel.LOW if t_score >= strong_th else PriorityLevel.MEDIUM
                action = (
                    f"Competitive Gap (Type D): Target has partial coverage ({t_score:.2f}) but trails "
                    f"{best_ref_url} ({best_ref_score:.2f}) by {(best_ref_score - t_score):.2f} points. "
                    f"Add comparison tables or FAQ schema to match competitor depth."
                )

        if gap_type is None:
            return None

        return GapItem(
            sub_question_id=sub_question.sub_question_id,
            sub_question_text=sub_question.text,
            gap_type=gap_type,
            priority=priority,
            target_score=round(t_score, 4),
            best_competitor_score=round(best_ref_score, 4),
            best_competitor_url=best_ref_url,
            recommended_action=action,
            is_gold_opportunity=is_gold,
        )

    @staticmethod
    def sort_gaps(gaps: Sequence[GapItem]) -> List[GapItem]:
        """
        Sort detected gaps by Priority (HIGH -> MEDIUM -> LOW), then by largest competitor delta / lowest target score.
        """
        priority_rank = {
            PriorityLevel.HIGH: 0,
            PriorityLevel.MEDIUM: 1,
            PriorityLevel.LOW: 2,
        }
        return sorted(
            gaps,
            key=lambda g: (
                priority_rank.get(g.priority, 3),
                0 if g.is_gold_opportunity else 1,
                g.target_score - g.best_competitor_score,
                str(g.sub_question_id),
            ),
        )

