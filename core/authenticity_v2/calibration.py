"""
Module 16 — AI-Likeness Calibration & Fairness Evaluation (V-04).
Per validation_and_evaluation_plan.md:
- Fit the signal-based logistic model (S1–S7) on a labelled human/LLM corpus,
  then isotonic-calibrate it on out-of-fold predictions.
- Report AUROC, ECE and the false-positive rate on HUMAN text per subgroup
  (e.g. native_en, non_native_en, urdu).
- Compare against any other scorer (e.g. a fine-tuned DistilBERT/MiniLM head) and select
  the model with the lower human FPR, breaking ties by better calibration (lower ECE).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

import numpy as np

from contracts.v2_schemas import AILikenessSignals
from core.authenticity_v2.signals_and_scoring import signals_to_vector
from core.ml_scorer.calibration_conformal import (
    IsotonicCalibrator,
    compute_expected_calibration_error,
)
from core.ml_scorer.model_benchmark import (
    HAS_SKLEARN,
    _NumpyLogisticRegression,
    _roc_auc_exact,
    _stratified_kfold_splits,
)

if HAS_SKLEARN:
    from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]

HIGH_BAND_THRESHOLD = 0.60


@dataclass
class AILikenessEvaluationReport:
    """Held-out evaluation of one AI-likeness scorer (validation_and_evaluation_plan.md)."""

    model_name: str
    n_samples: int
    auroc: float
    ece: float
    human_fpr_overall: float
    human_fpr_by_subgroup: Dict[str, float] = field(default_factory=dict)
    threshold: float = HIGH_BAND_THRESHOLD


def evaluate_scores(
    model_name: str,
    probabilities: Sequence[float],
    labels: Sequence[int],
    subgroups: Sequence[str],
    threshold: float = HIGH_BAND_THRESHOLD,
) -> AILikenessEvaluationReport:
    """
    Evaluate calibrated P(AI-like) scores against labels (1 = LLM text, 0 = human text).
    A false positive is human text scored in the High band (prob > threshold).
    """
    probs = np.clip(np.asarray(probabilities, dtype=np.float64).reshape(-1), 0.0, 1.0)
    y = np.asarray(labels, dtype=np.int64).reshape(-1)
    groups = list(subgroups)
    if len(probs) != len(y) or len(groups) != len(y):
        raise ValueError("probabilities, labels and subgroups must have equal length")
    if len(y) == 0:
        raise ValueError("cannot evaluate an empty labelled set")

    human_mask = y == 0
    flagged = probs > threshold
    human_total = int(np.sum(human_mask))
    fpr_overall = float(np.sum(flagged & human_mask)) / human_total if human_total else 0.0

    fpr_by_group: Dict[str, float] = {}
    for g in sorted(set(groups)):
        g_human = np.array([grp == g for grp in groups]) & human_mask
        g_total = int(np.sum(g_human))
        if g_total:
            fpr_by_group[g] = round(float(np.sum(flagged & g_human)) / g_total, 4)

    return AILikenessEvaluationReport(
        model_name=model_name,
        n_samples=int(len(y)),
        auroc=round(float(_roc_auc_exact(y, probs)), 4),
        ece=compute_expected_calibration_error(y, probs),
        human_fpr_overall=round(fpr_overall, 4),
        human_fpr_by_subgroup=fpr_by_group,
        threshold=threshold,
    )


def select_preferred_model(
    reports: Sequence[AILikenessEvaluationReport],
) -> AILikenessEvaluationReport:
    """Pick the model with the lower human FPR; ties broken by lower ECE, then higher AUROC."""
    if not reports:
        raise ValueError("at least one evaluation report is required")
    return sorted(reports, key=lambda r: (r.human_fpr_overall, r.ece, -r.auroc))[0]


class AILikenessCalibrator:
    """Signal-based logistic model (S1–S7) with out-of-fold isotonic calibration."""

    def __init__(self, n_calibration_folds: int = 3, random_state: int = 42) -> None:
        self.n_calibration_folds = max(2, n_calibration_folds)
        self.random_state = random_state
        self._model: Optional[object] = None
        self._isotonic = IsotonicCalibrator()
        self.report: Optional[AILikenessEvaluationReport] = None

    @property
    def is_fitted(self) -> bool:
        return self._model is not None

    def _new_logistic(self) -> object:
        if HAS_SKLEARN:
            return LogisticRegression(max_iter=500)
        return _NumpyLogisticRegression(c_reg=1.0, max_iter=400)

    def fit(
        self,
        signal_rows: Sequence[AILikenessSignals],
        labels: Sequence[int],
    ) -> "AILikenessCalibrator":
        """Fit logistic weights on all rows and isotonic calibration on out-of-fold predictions."""
        X = np.asarray([signals_to_vector(s) for s in signal_rows], dtype=np.float64)
        y = np.asarray(labels, dtype=np.int64)
        if len(X) != len(y):
            raise ValueError("signal_rows and labels must have equal length")
        if len(np.unique(y)) < 2:
            raise ValueError("labelled set must contain both human (0) and LLM (1) samples")
        minority = int(min(np.sum(y == 0), np.sum(y == 1)))
        folds = min(self.n_calibration_folds, minority)
        if folds < 2:
            raise ValueError("need at least 2 samples of each class for calibration")

        oof = np.zeros(len(y), dtype=np.float64)
        for train_idx, val_idx in _stratified_kfold_splits(y, folds, self.random_state):
            fold_model = self._new_logistic()
            fold_model.fit(X[train_idx], y[train_idx])
            oof[val_idx] = fold_model.predict_proba(X[val_idx])[:, 1]

        self._isotonic.fit(oof, y)
        self._model = self._new_logistic()
        self._model.fit(X, y)
        return self

    def predict_proba(self, signals: AILikenessSignals) -> float:
        """Return calibrated P(AI-like) for one signal vector."""
        if self._model is None:
            raise RuntimeError("AILikenessCalibrator.fit() must be called before predict_proba()")
        raw = self._model.predict_proba(np.asarray([signals_to_vector(signals)], dtype=np.float64))[:, 1]
        return float(self._isotonic.calibrate(raw)[0])

    def evaluate(
        self,
        signal_rows: Sequence[AILikenessSignals],
        labels: Sequence[int],
        subgroups: Sequence[str],
        model_name: str = "signal_logistic_isotonic",
    ) -> AILikenessEvaluationReport:
        """Evaluate on a held-out labelled set and store the report for publication on Page 16."""
        probs: List[float] = [self.predict_proba(s) for s in signal_rows]
        self.report = evaluate_scores(model_name, probs, labels, subgroups)
        return self.report

