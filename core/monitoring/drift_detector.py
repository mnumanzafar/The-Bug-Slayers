"""
M21.1 Drift / Change-Point Detector (V-64).

EWMA control chart (λ=0.3, L=3σ) + PELT change-point detection for metric
time-series. An alert fires only when a rule threshold AND either detector
agree, to limit false alarms. Each alert links to the snapshot diff (M17.4).

methodology.md §13: "EWMA control chart on each metric (λ = 0.3, L = 3σ)
plus PELT change-point detection; an alert requires agreement of the rule
threshold and either detector."
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Dict, List, Optional, Sequence, Tuple
from uuid import UUID, uuid4

import numpy as np

from contracts.v2_schemas import AlertEventSchema, MetricPointSchema

# ── PELT availability (ruptures library) ────────────────────────────────────
try:
    import ruptures  # type: ignore[import-untyped]

    HAS_RUPTURES = True
except ImportError:
    HAS_RUPTURES = False

# ── EWMA parameters (methodology.md §13) ───────────────────────────────────
EWMA_LAMBDA = 0.3
EWMA_L = 3.0  # Control limit factor (L * σ)


class EWMADetector:
    """
    Exponentially Weighted Moving Average (EWMA) control chart.

    Detects sustained shifts in a metric time-series.
    λ = 0.3 gives moderate sensitivity to recent changes.
    Alert when EWMA exceeds μ ± L·σ·√(λ/(2−λ)·[1−(1−λ)^(2i)]).
    """

    def __init__(
        self,
        lam: float = EWMA_LAMBDA,
        L: float = EWMA_L,
    ) -> None:
        self.lam = lam
        self.L = L

    def detect(
        self,
        values: Sequence[float],
    ) -> List[int]:
        """
        Return indices where the EWMA exceeds the control limits.

        Parameters
        ----------
        values : sequence of metric values (chronological order)

        Returns
        -------
        List of indices flagged as out-of-control.
        """
        if len(values) < 3:
            return []

        arr = np.asarray(values, dtype=np.float64)
        baseline_len = max(2, len(arr) // 2)
        baseline = arr[:baseline_len]
        mu = float(np.mean(baseline))
        sigma = float(np.std(baseline, ddof=1)) if len(baseline) > 1 else 0.0
        if sigma < 1e-6:
            # If the in-control baseline is constant, check if the full series varies
            if float(np.std(arr)) < 1e-9:
                return []
            sigma = 0.5

        ewma = mu
        flagged: List[int] = []

        for i, val in enumerate(arr):
            ewma = self.lam * val + (1.0 - self.lam) * ewma
            # Time-varying control limit
            factor = math.sqrt(
                (self.lam / (2.0 - self.lam))
                * (1.0 - (1.0 - self.lam) ** (2 * (i + 1)))
            )
            ucl = mu + self.L * sigma * factor
            lcl = mu - self.L * sigma * factor

            if ewma > ucl or ewma < lcl:
                flagged.append(i)

        return flagged


class PELTDetector:
    """
    PELT (Pruned Exact Linear Time) change-point detector.

    Uses `ruptures` library when available; falls back to a simple
    variance-ratio heuristic that detects a single most-likely change point.
    """

    def __init__(self, min_segment_length: int = 3) -> None:
        self.min_seg = min_segment_length

    def detect(
        self,
        values: Sequence[float],
        n_bkps: int = 1,
    ) -> List[int]:
        """
        Return change-point indices (exclusive, like ruptures convention).

        Parameters
        ----------
        values : sequence of metric values
        n_bkps : max number of breakpoints to detect

        Returns
        -------
        List of breakpoint indices.
        """
        if len(values) < 2 * self.min_seg:
            return []

        arr = np.asarray(values, dtype=np.float64)

        if HAS_RUPTURES:
            algo = ruptures.Pelt(model="rbf", min_size=self.min_seg)
            result = algo.fit_predict(arr.reshape(-1, 1), pen=1.0)
            # ruptures returns breakpoints + final index; drop the last
            return [bp for bp in result if bp < len(arr)]

        # ── Fallback: single-pass variance-ratio scan ───────────────────
        return self._variance_ratio_scan(arr, n_bkps)

    def _variance_ratio_scan(
        self,
        arr: np.ndarray,
        n_bkps: int,
    ) -> List[int]:
        """
        Simple fallback: scan for a single split that minimizes total
        within-segment variance relative to whole-series variance.
        """
        n = len(arr)
        total_var = float(np.var(arr))
        if total_var < 1e-12:
            return []

        best_idx = -1
        best_cost = float("inf")

        for k in range(self.min_seg, n - self.min_seg + 1):
            left_var = float(np.var(arr[:k]))
            right_var = float(np.var(arr[k:]))
            cost = k * left_var + (n - k) * right_var
            if cost < best_cost:
                best_cost = cost
                best_idx = k

        # Only flag if the split reduces variance meaningfully (>20%)
        total_cost = n * total_var
        if best_idx > 0 and best_cost < total_cost * 0.80:
            return [best_idx]
        return []


class DriftDetector:
    """
    Combined drift / change-point detector.

    Fires an alert only when:
    1. A rule threshold is breached (e.g., metric dropped > threshold points), AND
    2. Either EWMA or PELT (or both) also flag the same region.
    """

    def __init__(
        self,
        ewma_lambda: float = EWMA_LAMBDA,
        ewma_L: float = EWMA_L,
        rule_threshold: float = 10.0,
    ) -> None:
        self.ewma = EWMADetector(lam=ewma_lambda, L=ewma_L)
        self.pelt = PELTDetector()
        self.rule_threshold = rule_threshold

    def analyze(
        self,
        monitor_id: UUID,
        metric_name: str,
        series: Sequence[MetricPointSchema],
        snapshot_diff_page_id: Optional[UUID] = None,
    ) -> List[AlertEventSchema]:
        """
        Analyze a metric time-series for drift and generate alerts.

        Returns alert events where rule + detector agreement holds.
        """
        if len(series) < 3:
            return []

        values = [p.value for p in series]
        alerts: List[AlertEventSchema] = []

        # Step 1: Rule check — compare last value to baseline (mean of first half)
        n = len(values)
        baseline_mean = float(np.mean(values[: max(1, n // 2)]))
        latest = values[-1]
        delta = latest - baseline_mean

        if abs(delta) < self.rule_threshold:
            return []  # Rule not triggered

        # Step 2: EWMA detection on the series
        ewma_flags = self.ewma.detect(values)
        ewma_triggered = len(ewma_flags) > 0 and ewma_flags[-1] >= n - 2

        # Step 3: PELT change-point detection
        pelt_bkps = self.pelt.detect(values)
        pelt_triggered = len(pelt_bkps) > 0

        # Step 4: Agreement gate
        if not ewma_triggered and not pelt_triggered:
            return []  # Neither detector agrees

        detector: str
        if ewma_triggered and pelt_triggered:
            detector = "both"
        elif ewma_triggered:
            detector = "ewma"
        else:
            detector = "pelt"

        direction = "dropped" if delta < 0 else "increased"
        cause_summary = (
            f"{metric_name} {direction} by {abs(delta):.1f} points "
            f"(baseline {baseline_mean:.1f} → current {latest:.1f}). "
            f"Detector: {detector}."
        )

        alert = AlertEventSchema(
            monitor_id=monitor_id,
            metric_name=metric_name,
            delta_points=round(delta, 2),
            detector_agreed=detector,  # type: ignore[arg-type]
            likely_cause_summary=cause_summary,
            snapshot_diff_page_id=snapshot_diff_page_id,
        )
        alerts.append(alert)
        return alerts

