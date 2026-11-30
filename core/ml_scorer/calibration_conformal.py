"""
Engine 5 & Module 23 (V-82): Isotonic Probability Calibration & Split-Conformal Prediction Intervals.
Implements:
  - Expected Calibration Error (ECE) over M equal-width probability bins
  - IsotonicCalibrator (uses sklearn.isotonic.IsotonicRegression when installed, or exact
    Pool-Adjacent-Violators Algorithm (PAVA) in NumPy)
  - SplitConformalPredictor (90% finite-sample conformal interval on [0, 100] headline scores)
"""
from __future__ import annotations

import math
from typing import Any, Optional, Sequence

import numpy as np

from contracts.common import ConformalInterval

try:
    from sklearn.isotonic import IsotonicRegression  # type: ignore[import-untyped]

    HAS_SKLEARN_ISO = True
except Exception:
    HAS_SKLEARN_ISO = False


def _pava_isotonic_fit(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Exact Pool-Adjacent-Violators Algorithm (PAVA) for non-decreasing isotonic regression.
    Returns `(unique_x, fitted_y)` for monotonic interpolation.
    """
    order = np.argsort(x, kind="mergesort")
    xs = x[order].astype(np.float64)
    ys = y[order].astype(np.float64)

    # Merge ties in x first
    ux, inv, counts = np.unique(xs, return_inverse=True, return_counts=True)
    uy = np.zeros_like(ux, dtype=np.float64)
    np.add.at(uy, inv, ys)
    uy = uy / counts

    # Pool-Adjacent-Violators stack: each block is [sum_wy, sum_w, start_idx, end_idx]
    blocks: list[list[float]] = []
    for i in range(len(ux)):
        w = float(counts[i])
        blocks.append([uy[i] * w, w, float(i), float(i)])
        while len(blocks) >= 2 and (blocks[-2][0] / blocks[-2][1]) > (blocks[-1][0] / blocks[-1][1]):
            b2 = blocks.pop()
            b1 = blocks.pop()
            blocks.append([b1[0] + b2[0], b1[1] + b2[1], b1[2], b2[3]])

    fitted = np.zeros_like(ux, dtype=np.float64)
    for b_sum, b_w, s_idx, e_idx in blocks:
        val = np.clip(b_sum / b_w, 0.0, 1.0)
        fitted[int(s_idx) : int(e_idx) + 1] = val

    return ux, fitted


def compute_expected_calibration_error(
    y_true: Sequence[int] | np.ndarray,
    y_prob: Sequence[float] | np.ndarray,
    n_bins: int = 10,
) -> float:
    """
    Compute Expected Calibration Error (ECE) in [0.0, 1.0] across `n_bins` equal-width
    intervals in [0.0, 1.0]:
      ECE = sum_{b=1}^{B} (|I_b| / N) * |acc(I_b) - conf(I_b)|
    """
    yt = np.asarray(y_true, dtype=np.float64).reshape(-1)
    yp = np.clip(np.asarray(y_prob, dtype=np.float64).reshape(-1), 0.0, 1.0)
    n = len(yt)
    if n == 0 or len(yp) != n:
        return 0.0

    bins = np.linspace(0.0, 1.0, max(2, int(n_bins)) + 1)
    ece = 0.0

    for i in range(len(bins) - 1):
        low, high = bins[i], bins[i + 1]
        if i == len(bins) - 2:
            mask = (yp >= low) & (yp <= high)
        else:
            mask = (yp >= low) & (yp < high)
        count = int(np.sum(mask))
        if count > 0:
            acc = float(np.mean(yt[mask]))
            conf = float(np.mean(yp[mask]))
            ece += (count / float(n)) * abs(acc - conf)

    return round(float(np.clip(ece, 0.0, 1.0)), 4)


class IsotonicCalibrator:
    """
    Post-hoc monotonic probability calibrator using Isotonic Regression (`V-82`).
    """

    def __init__(self) -> None:
        self._iso: Optional[Any] = None
        self._pava_x: Optional[np.ndarray] = None
        self._pava_y: Optional[np.ndarray] = None
        self.is_fitted: bool = False

    def fit(
        self,
        raw_probs: Sequence[float] | np.ndarray,
        y_true: Sequence[int] | np.ndarray,
    ) -> "IsotonicCalibrator":
        probs = np.clip(np.asarray(raw_probs, dtype=np.float64).reshape(-1), 0.0, 1.0)
        labels = np.asarray(y_true, dtype=np.float64).reshape(-1)
        if len(probs) >= 4 and len(np.unique(labels)) >= 2:
            if HAS_SKLEARN_ISO:
                iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
                iso.fit(probs, labels)
                self._iso = iso
            else:
                ux, uy = _pava_isotonic_fit(probs, labels)
                self._pava_x = ux
                self._pava_y = uy
            self.is_fitted = True
        return self

    def calibrate(self, raw_probs: Sequence[float] | np.ndarray) -> np.ndarray:
        probs = np.clip(np.asarray(raw_probs, dtype=np.float64).reshape(-1), 0.0, 1.0)
        if not self.is_fitted:
            return probs.astype(np.float32)
        if self._iso is not None:
            calibrated = self._iso.predict(probs)
            return np.clip(calibrated, 0.0, 1.0).astype(np.float32)
        if self._pava_x is not None and self._pava_y is not None:
            calibrated = np.interp(probs, self._pava_x, self._pava_y)
            return np.clip(calibrated, 0.0, 1.0).astype(np.float32)
        return probs.astype(np.float32)


class SplitConformalPredictor:
    """
    Split-conformal prediction interval estimator (`V-82`, validation_and_evaluation_plan.md §7).
    Given calibration residuals R_i = |Y_i - Y_hat_i| on [0, 100] scale and coverage target 1 - alpha:
      q_{1-alpha} = quantile(R_1 ... R_n, ceil((n + 1) * (1 - alpha)) / n)
    Produces a validated `ConformalInterval` with `low_confidence=True` when half_width > 12.0 or n < 15.
    """

    def __init__(self, coverage_target: float = 0.90) -> None:
        self.coverage_target = float(np.clip(coverage_target, 0.50, 0.99))
        self.residuals_0_100: np.ndarray = np.array([], dtype=np.float64)
        self.quantile_half_width: float = 6.5

    def fit_residuals(
        self,
        y_true_0_100: Sequence[float] | np.ndarray,
        y_pred_0_100: Sequence[float] | np.ndarray,
    ) -> "SplitConformalPredictor":
        yt = np.asarray(y_true_0_100, dtype=np.float64).reshape(-1)
        yp = np.asarray(y_pred_0_100, dtype=np.float64).reshape(-1)
        n = min(len(yt), len(yp))
        if n == 0:
            return self

        residuals = np.abs(yt[:n] - yp[:n])
        self.residuals_0_100 = np.sort(residuals)

        level = math.ceil((n + 1) * self.coverage_target) / float(n)
        level_clamped = min(1.0, max(0.0, level))
        q_val = float(np.quantile(self.residuals_0_100, level_clamped, method="higher"))
        self.quantile_half_width = round(float(np.clip(q_val, 0.5, 50.0)), 2)
        return self

    def build_interval(
        self,
        point_estimate_0_100: float,
        fallback_std_0_100: Optional[float] = None,
    ) -> ConformalInterval:
        """
        Construct a `ConformalInterval` around `point_estimate_0_100` in [0.0, 100.0].
        """
        pe = round(float(np.clip(point_estimate_0_100, 0.0, 100.0)), 2)
        cal_n = len(self.residuals_0_100)

        if cal_n > 0:
            hw = self.quantile_half_width
        elif fallback_std_0_100 is not None and fallback_std_0_100 > 0:
            hw = round(float(np.clip(1.645 * fallback_std_0_100, 1.0, 35.0)), 2)
        else:
            hw = 6.5

        lower = round(float(np.clip(pe - hw, 0.0, 1.0 * 100.0)), 2)
        upper = round(float(np.clip(pe + hw, lower, 100.0)), 2)
        low_conf = bool(cal_n < 15 or hw > 12.0)

        return ConformalInterval(
            point_estimate=pe,
            lower_bound=lower,
            upper_bound=upper,
            half_width=hw,
            coverage_target=self.coverage_target,
            low_confidence=low_conf,
            calibration_n=cal_n,
        )
