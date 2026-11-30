"""
Module 5 (B-05, V-57, V-58): Recommendation Priority Formula & 30-60-90 Bucket Classifier.
Implements the canonical v2.1 Priority Formula (methodology.md §4.1):
  Priority = S_gap * I_question * (0.5 + 0.5 * E_strength) / C_effort
"""
from __future__ import annotations

from typing import Literal, Optional

import numpy as np

from contracts.common import GapType, PriorityLevel

GAP_TYPE_DEFAULT_SEVERITY: dict[GapType, float] = {
    GapType.GOLD: 1.00,
    GapType.TYPE_A: 0.95,
    GapType.TYPE_B: 0.70,
    GapType.TYPE_C: 0.60,
    GapType.TYPE_D: 0.55,
}

GAP_TYPE_DEFAULT_EFFORT: dict[GapType, int] = {
    GapType.TYPE_C: 2,  # Structural formatting of existing text
    GapType.TYPE_B: 3,  # Expanding shallow section
    GapType.TYPE_D: 3,  # Updating stats/depth vs competitor
    GapType.TYPE_A: 4,  # Writing net-new comprehensive section
    GapType.GOLD: 4,    # First-mover authoritative research section
}


def compute_priority_score(
    gap_severity: float,
    question_relevance: float,
    evidence_strength: float,
    estimated_effort: int,
) -> float:
    """
    Canonical v2.1 Priority Score (methodology.md §4.1):
      Priority = S_gap * I_question * (0.5 + 0.5 * E_strength) * (1 / C_effort)
    Notice the (0.5 + 0.5 * E_strength) multiplier in [0.5, 1.0] ensures Gold Opportunities
    and technical fixes (where competitor evidence E_strength == 0) never collapse to 0.
    """
    s_gap = float(np.clip(gap_severity, 0.0, 1.0))
    i_q = float(np.clip(question_relevance, 0.0, 1.0))
    e_str = float(np.clip(evidence_strength, 0.0, 1.0))
    c_eff = float(max(1, min(5, int(estimated_effort))))

    evidence_multiplier = 0.5 + 0.5 * e_str
    priority = (s_gap * i_q * evidence_multiplier) / c_eff
    return round(float(max(0.0, priority)), 4)


def map_priority_score_to_level(priority_score: float) -> PriorityLevel:
    """
    Map continuous `priority_score` to `PriorityLevel` (`HIGH`, `MEDIUM`, `LOW`).
    """
    if priority_score >= 0.22:
        return PriorityLevel.HIGH
    if priority_score >= 0.11:
        return PriorityLevel.MEDIUM
    return PriorityLevel.LOW


def assign_roadmap_bucket(
    source_module: str,
    gap_type: Optional[GapType] = None,
    estimated_effort: int = 3,
) -> Literal["days_0_30", "days_30_60", "days_60_90"]:
    """
    Assign a recommendation to the 30-60-90 day implementation roadmap (`V-57`):
      - `days_0_30`: Technical SEO (`M1`, `M12`, `M13`), crawl/indexability/schema fixes,
        or low-effort (`effort <= 2`) critical blockers.
      - `days_30_60`: On-page quick wins (`M2` BLUF/chunk structure, `GapType.TYPE_C`
        unstructured reformatting, `GapType.TYPE_B` shallow expansion, `M10` E-E-A-T metadata).
      - `days_60_90`: Deep net-new content & authority building (`GapType.TYPE_A`,
        `GapType.GOLD`, `GapType.TYPE_D`, `M7`/`M8` backlinks & digital PR).
    """
    mod_upper = (source_module or "").upper()
    if any(tag in mod_upper for tag in ("M1", "M12", "M13", "TECH", "SITE")):
        return "days_0_30"

    if gap_type in {GapType.TYPE_C, GapType.TYPE_B}:
        return "days_30_60"

    if gap_type in {GapType.TYPE_A, GapType.GOLD, GapType.TYPE_D}:
        return "days_60_90"

    if any(tag in mod_upper for tag in ("M2", "M10", "RETRIEVAL", "AUTHENTICITY", "EEAT")):
        return "days_30_60" if estimated_effort >= 2 else "days_0_30"

    if any(tag in mod_upper for tag in ("M7", "M8", "M9", "BACKLINK", "LINK", "STRATEGY")):
        return "days_60_90"

    if estimated_effort <= 2:
        return "days_0_30"
    if estimated_effort == 3:
        return "days_30_60"
    return "days_60_90"

