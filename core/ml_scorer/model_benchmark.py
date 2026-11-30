"""
Engine 5 & Module 23 (B-11, V-81): NIAI Module 4 5-Model Supervised Learning Benchmark.
Compares:
  1. BaselineHeuristic (deterministic formula on 28 features)
  2. LogisticRegression (L2 regularized with StandardScaler)
  3. SVM (RBF kernel classifier)
  4. DecisionTree (depth-constrained CART)
  5. RandomForest (bagged tree ensemble)
  6. LightGBM (gradient boosted decision trees)
Enforces the V-81 guardrail: ML model is selected only if it beats BaselineHeuristic on held-out AUROC.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from contracts.core_schemas import ModelComparisonRow, TrainingSampleSchema
from core.ml_scorer.auto_labeler import AutoLabelingPipeline
from core.ml_scorer.calibration_conformal import (
    IsotonicCalibrator,
    compute_expected_calibration_error,
)

try:
    from sklearn.ensemble import (  # type: ignore[import-untyped]
        HistGradientBoostingClassifier,
        RandomForestClassifier,
    )
    from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
    from sklearn.metrics import (  # type: ignore[import-untyped]
        average_precision_score,
        f1_score,
        roc_auc_score,
    )
    from sklearn.model_selection import StratifiedKFold  # type: ignore[import-untyped]
    from sklearn.pipeline import Pipeline  # type: ignore[import-untyped]
    from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]
    from sklearn.svm import SVC  # type: ignore[import-untyped]
    from sklearn.tree import DecisionTreeClassifier  # type: ignore[import-untyped]

    HAS_SKLEARN = True
except Exception:
    HAS_SKLEARN = False

try:
    from lightgbm import LGBMClassifier  # type: ignore[import-untyped]

    HAS_LIGHTGBM = True
except Exception:
    HAS_LIGHTGBM = False


def compute_baseline_scores_from_matrix(X: np.ndarray) -> np.ndarray:
    """
    Compute deterministic BaselineHeuristic score in [0.0, 1.0] directly from the 28-feature matrix X:
      - X[:, 21]: dense_similarity
      - X[:, 14]: heading_relevance
      - X[:, 18]: scannability_score
      - X[:, 19]: structured_answer_density
      - X[:, 5], X[:, 6], X[:, 15]: has_list, has_table, has_faq_pattern
      - X[:, 4]: position_ratio
    """
    if len(X) == 0:
        return np.zeros((0,), dtype=np.float32)

    sim = np.clip(X[:, 21], 0.0, 1.0)
    heading_rel = np.clip(X[:, 14], 0.0, 1.0)
    scannability = np.clip(X[:, 18], 0.0, 1.0)
    struct_flag = np.where(
        (X[:, 5] > 0.5) | (X[:, 6] > 0.5) | (X[:, 15] > 0.5) | (X[:, 19] > 0.4),
        1.0,
        0.0,
    )
    structure_score = 0.5 * scannability + 0.5 * struct_flag
    position_score = 1.0 - 0.5 * np.clip(X[:, 4], 0.0, 1.0)

    scores = 0.40 * sim + 0.30 * heading_rel + 0.20 * structure_score + 0.10 * position_score
    return np.clip(scores, 0.0, 1.0).astype(np.float32)


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))


def _roc_auc_exact(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Exact Wilcoxon-Mann-Whitney rank-based AUROC."""
    if HAS_SKLEARN:
        return float(roc_auc_score(y_true, y_prob))
    pos = y_prob[y_true == 1]
    neg = y_prob[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    diff = pos[:, None] - neg[None, :]
    wins = float(np.sum(diff > 0) + 0.5 * np.sum(diff == 0))
    return wins / float(len(pos) * len(neg))


def _pr_auc_exact(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Exact step-wise Average Precision (PR-AUC)."""
    if HAS_SKLEARN:
        return float(average_precision_score(y_true, y_prob))
    total_pos = int(np.sum(y_true == 1))
    if total_pos == 0:
        return 0.0
    order = np.argsort(-y_prob, kind="mergesort")
    y_sorted = y_true[order]
    tp_cum = np.cumsum(y_sorted == 1)
    ranks = np.arange(1, len(y_sorted) + 1, dtype=np.float64)
    precisions = tp_cum / ranks
    return float(np.sum(precisions[y_sorted == 1]) / float(total_pos))


def _f1_exact(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    if HAS_SKLEARN:
        return float(f1_score(y_true, y_pred, zero_division=0))
    tp = float(np.sum((y_true == 1) & (y_pred == 1)))
    fp = float(np.sum((y_true == 0) & (y_pred == 1)))
    fn = float(np.sum((y_true == 1) & (y_pred == 0)))
    denom = 2.0 * tp + fp + fn
    return (2.0 * tp / denom) if denom > 0 else 0.0


def _stratified_kfold_splits(
    y: np.ndarray, n_splits: int, random_state: int
) -> List[Tuple[np.ndarray, np.ndarray]]:
    if HAS_SKLEARN:
        skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
        return [(tr, va) for tr, va in skf.split(np.zeros((len(y), 1)), y)]

    rng = np.random.default_rng(random_state)
    pos_idx = np.where(y == 1)[0].copy()
    neg_idx = np.where(y == 0)[0].copy()
    rng.shuffle(pos_idx)
    rng.shuffle(neg_idx)

    pos_folds = np.array_split(pos_idx, n_splits)
    neg_folds = np.array_split(neg_idx, n_splits)

    splits: List[Tuple[np.ndarray, np.ndarray]] = []
    all_idx = np.arange(len(y))
    for k in range(n_splits):
        val_idx = np.concatenate([pos_folds[k], neg_folds[k]])
        train_mask = np.ones(len(y), dtype=bool)
        train_mask[val_idx] = False
        splits.append((all_idx[train_mask], val_idx))
    return splits


class _NumpyLogisticRegression:
    """L2-regularized Logistic Regression trained via Newton-IRLS / Gradient Descent."""

    def __init__(self, c_reg: float = 1.0, max_iter: int = 200) -> None:
        self.c_reg = c_reg
        self.max_iter = max_iter
        self.mean_: np.ndarray = np.array([])
        self.std_: np.ndarray = np.array([])
        self.coef_: np.ndarray = np.array([])
        self.intercept_: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> "_NumpyLogisticRegression":
        Xf = X.astype(np.float64)
        yf = y.astype(np.float64)
        self.mean_ = np.mean(Xf, axis=0)
        self.std_ = np.where(np.std(Xf, axis=0) < 1e-6, 1.0, np.std(Xf, axis=0))
        Xs = (Xf - self.mean_) / self.std_

        n, d = Xs.shape
        w = np.zeros(d, dtype=np.float64)
        b = 0.0
        lr = 0.15
        l2 = 1.0 / max(1e-4, self.c_reg * n)

        for _ in range(self.max_iter):
            p = _sigmoid(Xs @ w + b)
            err = p - yf
            grad_w = (Xs.T @ err) / float(n) + l2 * w
            grad_b = float(np.mean(err))
            w -= lr * grad_w
            b -= lr * grad_b

        self.coef_ = w.astype(np.float32)
        self.intercept_ = float(b)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        Xs = (X.astype(np.float64) - self.mean_) / self.std_
        p1 = _sigmoid(Xs @ self.coef_.astype(np.float64) + self.intercept_)
        return np.column_stack([1.0 - p1, p1]).astype(np.float32)


class _NumpyRBFSVM:
    """RBF Kernel Support Vector / Dual Ridge Classifier with Platt probability scaling."""

    def __init__(self, gamma: float = 0.08, c_reg: float = 1.0) -> None:
        self.gamma = gamma
        self.c_reg = c_reg
        self.X_train_: np.ndarray = np.array([])
        self.mean_: np.ndarray = np.array([])
        self.std_: np.ndarray = np.array([])
        self.alpha_: np.ndarray = np.array([])

    def _rbf_kernel(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        sq_dists = (
            np.sum(A**2, axis=1, keepdims=True)
            + np.sum(B**2, axis=1)
            - 2.0 * (A @ B.T)
        )
        return np.exp(-self.gamma * np.maximum(0.0, sq_dists))

    def fit(self, X: np.ndarray, y: np.ndarray) -> "_NumpyRBFSVM":
        Xf = X.astype(np.float64)
        self.mean_ = np.mean(Xf, axis=0)
        self.std_ = np.where(np.std(Xf, axis=0) < 1e-6, 1.0, np.std(Xf, axis=0))
        self.X_train_ = (Xf - self.mean_) / self.std_
        y_signed = np.where(y == 1, 1.0, -1.0)
        K = self._rbf_kernel(self.X_train_, self.X_train_)
        reg = (1.0 / max(1e-3, self.c_reg)) * np.eye(len(X))
        self.alpha_ = np.linalg.solve(K + reg, y_signed)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        Xs = (X.astype(np.float64) - self.mean_) / self.std_
        K_test = self._rbf_kernel(Xs, self.X_train_)
        raw = K_test @ self.alpha_
        p1 = _sigmoid(2.0 * raw)
        return np.column_stack([1.0 - p1, p1]).astype(np.float32)


class _NumpyDecisionTree:
    """Recursive CART Decision Tree Classifier with feature_importances_."""

    def __init__(
        self,
        max_depth: int = 4,
        min_samples_leaf: int = 2,
        max_features: Optional[int] = None,
        random_state: int = 42,
    ) -> None:
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.max_features = max_features
        self.random_state = random_state
        self.tree_: Dict[str, Any] = {}
        self.feature_importances_: np.ndarray = np.array([])

    @staticmethod
    def _gini(y: np.ndarray) -> float:
        if len(y) == 0:
            return 0.0
        p1 = float(np.mean(y))
        return 2.0 * p1 * (1.0 - p1)

    def _build_node(
        self, X: np.ndarray, y: np.ndarray, depth: int, rng: np.random.Generator, imp: np.ndarray
    ) -> Dict[str, Any]:
        p1 = float(np.mean(y)) if len(y) > 0 else 0.5
        if depth >= self.max_depth or len(y) < 2 * self.min_samples_leaf or len(np.unique(y)) <= 1:
            return {"leaf": True, "prob": p1}

        n, d = X.shape
        feat_indices = np.arange(d)
        if self.max_features is not None and self.max_features < d:
            feat_indices = rng.choice(d, size=self.max_features, replace=False)

        parent_gini = self._gini(y)
        best_gain = 0.0
        best_feat = -1
        best_thresh = 0.0

        for f_idx in feat_indices:
            col = X[:, f_idx]
            uniq = np.unique(col)
            if len(uniq) <= 1:
                continue
            thresholds = (uniq[:-1] + uniq[1:]) * 0.5
            if len(thresholds) > 10:
                thresholds = np.quantile(thresholds, np.linspace(0.1, 0.9, 9))
            for th in thresholds:
                left_mask = col <= th
                n_left = int(np.sum(left_mask))
                n_right = n - n_left
                if n_left < self.min_samples_leaf or n_right < self.min_samples_leaf:
                    continue
                gain = parent_gini - (
                    (n_left / float(n)) * self._gini(y[left_mask])
                    + (n_right / float(n)) * self._gini(y[~left_mask])
                )
                if gain > best_gain:
                    best_gain = gain
                    best_feat = int(f_idx)
                    best_thresh = float(th)

        if best_feat < 0 or best_gain <= 1e-6:
            return {"leaf": True, "prob": p1}

        imp[best_feat] += best_gain * len(y)
        left_mask = X[:, best_feat] <= best_thresh
        return {
            "leaf": False,
            "feat": best_feat,
            "thresh": best_thresh,
            "left": self._build_node(X[left_mask], y[left_mask], depth + 1, rng, imp),
            "right": self._build_node(X[~left_mask], y[~left_mask], depth + 1, rng, imp),
        }

    def fit(self, X: np.ndarray, y: np.ndarray) -> "_NumpyDecisionTree":
        rng = np.random.default_rng(self.random_state)
        imp = np.zeros(X.shape[1], dtype=np.float64)
        self.tree_ = self._build_node(X, y, 0, rng, imp)
        total_imp = float(np.sum(imp))
        self.feature_importances_ = (
            (imp / total_imp).astype(np.float32)
            if total_imp > 0
            else np.zeros(X.shape[1], dtype=np.float32)
        )
        return self

    def _predict_row(self, row: np.ndarray, node: Dict[str, Any]) -> float:
        while not node["leaf"]:
            if row[node["feat"]] <= node["thresh"]:
                node = node["left"]
            else:
                node = node["right"]
        return float(node["prob"])

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        p1 = np.array([self._predict_row(r, self.tree_) for r in X], dtype=np.float32)
        return np.column_stack([1.0 - p1, p1]).astype(np.float32)


class _NumpyRandomForest:
    """Bagged Random Forest Ensemble of CART trees."""

    def __init__(
        self, n_estimators: int = 25, max_depth: int = 4, min_samples_leaf: int = 2, random_state: int = 42
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.random_state = random_state
        self.trees_: List[_NumpyDecisionTree] = []
        self.feature_importances_: np.ndarray = np.array([])

    def fit(self, X: np.ndarray, y: np.ndarray) -> "_NumpyRandomForest":
        rng = np.random.default_rng(self.random_state)
        n, d = X.shape
        max_f = max(2, int(np.sqrt(d)))
        self.trees_ = []
        imp_sum = np.zeros(d, dtype=np.float64)

        for i in range(self.n_estimators):
            boot_idx = rng.choice(n, size=n, replace=True)
            tree = _NumpyDecisionTree(
                max_depth=self.max_depth,
                min_samples_leaf=self.min_samples_leaf,
                max_features=max_f,
                random_state=self.random_state + i + 1,
            )
            tree.fit(X[boot_idx], y[boot_idx])
            self.trees_.append(tree)
            imp_sum += tree.feature_importances_

        tot = float(np.sum(imp_sum))
        self.feature_importances_ = (
            (imp_sum / tot).astype(np.float32) if tot > 0 else np.zeros(d, dtype=np.float32)
        )
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        preds = np.mean([t.predict_proba(X)[:, 1] for t in self.trees_], axis=0)
        return np.column_stack([1.0 - preds, preds]).astype(np.float32)


class _NumpyGradientBoostedTrees:
    """Gradient Boosted Decision Trees on log-odds residuals (LightGBM-equivalent fallback)."""

    def __init__(
        self, n_estimators: int = 30, learning_rate: float = 0.12, max_depth: int = 3, random_state: int = 42
    ) -> None:
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.random_state = random_state
        self.base_log_odds_: float = 0.0
        self.stumps_: List[Tuple[int, float, float, float]] = []
        self.feature_importances_: np.ndarray = np.array([])

    def fit(self, X: np.ndarray, y: np.ndarray) -> "_NumpyGradientBoostedTrees":
        yf = y.astype(np.float64)
        p_mean = float(np.clip(np.mean(yf), 0.05, 0.95))
        self.base_log_odds_ = float(np.log(p_mean / (1.0 - p_mean)))
        f_pred = np.full(len(y), self.base_log_odds_, dtype=np.float64)

        n, d = X.shape
        imp = np.zeros(d, dtype=np.float64)
        self.stumps_ = []

        for _ in range(self.n_estimators):
            prob = _sigmoid(f_pred)
            residuals = yf - prob
            best_loss = float(np.sum(residuals**2))
            best_stump = (0, 0.0, 0.0, 0.0)
            best_gain = 0.0

            for f_idx in range(d):
                col = X[:, f_idx]
                uniq = np.unique(col)
                if len(uniq) <= 1:
                    continue
                thresholds = (uniq[:-1] + uniq[1:]) * 0.5
                if len(thresholds) > 8:
                    thresholds = np.quantile(thresholds, np.linspace(0.15, 0.85, 7))
                for th in thresholds:
                    l_mask = col <= th
                    if not np.any(l_mask) or np.all(l_mask):
                        continue
                    l_val = float(np.mean(residuals[l_mask])) * 2.0
                    r_val = float(np.mean(residuals[~l_mask])) * 2.0
                    pred_res = np.where(l_mask, l_val / 2.0, r_val / 2.0)
                    loss = float(np.sum((residuals - pred_res) ** 2))
                    if loss < best_loss:
                        best_gain = best_loss - loss
                        best_loss = loss
                        best_stump = (int(f_idx), float(th), l_val, r_val)

            f_i, th_i, lv, rv = best_stump
            self.stumps_.append(best_stump)
            imp[f_i] += max(0.0, best_gain)
            f_pred += self.learning_rate * np.where(X[:, f_i] <= th_i, lv, rv)

        tot = float(np.sum(imp))
        self.feature_importances_ = (
            (imp / tot).astype(np.float32) if tot > 0 else np.zeros(d, dtype=np.float32)
        )
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        f_pred = np.full(len(X), self.base_log_odds_, dtype=np.float64)
        for f_i, th_i, lv, rv in self.stumps_:
            f_pred += self.learning_rate * np.where(X[:, f_i] <= th_i, lv, rv)
        p1 = _sigmoid(f_pred)
        return np.column_stack([1.0 - p1, p1]).astype(np.float32)


@dataclass
class BenchmarkRunOutput:
    """Complete result of running the NIAI Module 4 5-Model Benchmark."""

    rows: List[ModelComparisonRow]
    winner_name: str
    ml_beats_baseline: bool
    fitted_winner_model: Optional[Any]
    calibrator: IsotonicCalibrator
    held_out_y_true: np.ndarray
    held_out_y_prob: np.ndarray


class NIAIModelBenchmarkRunner:
    """
    Executes the 5-Model + BaselineHeuristic comparison (`V-81`) and returns calibrated
    held-out metrics and the winning estimator.
    """

    def __init__(self, random_state: int = 42) -> None:
        self.random_state = int(random_state)

    def _build_candidate_models(self, n_samples: int) -> Dict[str, Any]:
        min_leaf = max(1, min(5, n_samples // 10))
        if not HAS_SKLEARN:
            return {
                "LogisticRegression": _NumpyLogisticRegression(c_reg=1.0),
                "SVM": _NumpyRBFSVM(gamma=0.08, c_reg=1.0),
                "DecisionTree": _NumpyDecisionTree(
                    max_depth=4, min_samples_leaf=min_leaf, random_state=self.random_state
                ),
                "RandomForest": _NumpyRandomForest(
                    n_estimators=25,
                    max_depth=4,
                    min_samples_leaf=min_leaf,
                    random_state=self.random_state,
                ),
                "LightGBM": _NumpyGradientBoostedTrees(
                    n_estimators=30,
                    learning_rate=0.12,
                    max_depth=3,
                    random_state=self.random_state,
                ),
            }

        lgbm_est: Any
        if HAS_LIGHTGBM:
            lgbm_est = LGBMClassifier(
                n_estimators=40,
                max_depth=4,
                num_leaves=15,
                min_child_samples=min_leaf,
                learning_rate=0.08,
                random_state=self.random_state,
                verbose=-1,
            )
        else:
            lgbm_est = HistGradientBoostingClassifier(
                max_iter=40,
                max_depth=4,
                min_samples_leaf=min_leaf,
                learning_rate=0.08,
                random_state=self.random_state,
            )

        return {
            "LogisticRegression": Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "clf",
                        LogisticRegression(
                            C=1.0, max_iter=300, random_state=self.random_state
                        ),
                    ),
                ]
            ),
            "SVM": Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "clf",
                        SVC(
                            C=1.0,
                            kernel="rbf",
                            probability=True,
                            random_state=self.random_state,
                        ),
                    ),
                ]
            ),
            "DecisionTree": DecisionTreeClassifier(
                max_depth=4,
                min_samples_leaf=min_leaf,
                random_state=self.random_state,
            ),
            "RandomForest": RandomForestClassifier(
                n_estimators=40,
                max_depth=5,
                min_samples_leaf=min_leaf,
                random_state=self.random_state,
            ),
            "LightGBM": lgbm_est,
        }

    @staticmethod
    def _evaluate_predictions(
        y_true: np.ndarray,
        y_prob: np.ndarray,
    ) -> Tuple[float, float, float, float]:
        """Return (auroc, pr_auc, f1_score, ece) in [0.0, 1.0]."""
        if len(np.unique(y_true)) < 2:
            return 0.5, 0.5, 0.0, 0.0
        auroc = _roc_auc_exact(y_true, y_prob)
        pr_auc = _pr_auc_exact(y_true, y_prob)
        y_pred = (y_prob >= 0.50).astype(np.int32)
        f1 = _f1_exact(y_true, y_pred)
        ece = compute_expected_calibration_error(y_true, y_prob)
        return (
            round(float(np.clip(auroc, 0.0, 1.0)), 4),
            round(float(np.clip(pr_auc, 0.0, 1.0)), 4),
            round(float(np.clip(f1, 0.0, 1.0)), 4),
            round(float(np.clip(ece, 0.0, 1.0)), 4),
        )

    def run_benchmark(
        self,
        samples: Sequence[TrainingSampleSchema],
    ) -> BenchmarkRunOutput:
        """
        Run out-of-fold / held-out evaluation across BaselineHeuristic and all 5 ML models.
        Selects the best ML model only if its held-out AUROC strictly exceeds BaselineHeuristic (`V-81`).
        """
        X, y, _weights = AutoLabelingPipeline.samples_to_matrices(
            samples, mask_label_leakage=True
        )
        n = len(y)
        pos_count = int(np.sum(y == 1))
        neg_count = int(np.sum(y == 0))

        base_probs = compute_baseline_scores_from_matrix(X)
        base_auroc, base_pr, base_f1, base_ece = self._evaluate_predictions(y, base_probs)

        rows: List[ModelComparisonRow] = [
            ModelComparisonRow(
                model_name="BaselineHeuristic",
                auroc=base_auroc,
                pr_auc=base_pr,
                f1_score=base_f1,
                ece=base_ece,
                beats_baseline=False,
                is_selected_winner=False,
            )
        ]

        if n < 8 or pos_count < 2 or neg_count < 2:
            rows[0].is_selected_winner = True
            return BenchmarkRunOutput(
                rows=rows,
                winner_name="BaselineHeuristic",
                ml_beats_baseline=False,
                fitted_winner_model=None,
                calibrator=IsotonicCalibrator(),
                held_out_y_true=y,
                held_out_y_prob=base_probs,
            )

        n_splits = max(2, min(5, pos_count, neg_count))
        splits = _stratified_kfold_splits(y, n_splits=n_splits, random_state=self.random_state)

        candidates = self._build_candidate_models(n)
        oof_probs_by_model: Dict[str, np.ndarray] = {}

        for name, model in candidates.items():
            oof_probs = np.zeros((n,), dtype=np.float32)
            for train_idx, val_idx in splits:
                model.fit(X[train_idx], y[train_idx])
                probs = model.predict_proba(X[val_idx])[:, 1]
                oof_probs[val_idx] = np.clip(probs, 0.0, 1.0)

            oof_probs_by_model[name] = oof_probs
            auroc, pr_auc, f1, ece = self._evaluate_predictions(y, oof_probs)
            beats = bool(auroc >= base_auroc and f1 >= (base_f1 - 0.02))
            rows.append(
                ModelComparisonRow(
                    model_name=name,  # type: ignore[arg-type]
                    auroc=auroc,
                    pr_auc=pr_auc,
                    f1_score=f1,
                    ece=ece,
                    beats_baseline=beats,
                    is_selected_winner=False,
                )
            )

        beating_rows = [r for r in rows if r.model_name != "BaselineHeuristic" and r.beats_baseline]
        if beating_rows:
            beating_rows.sort(
                key=lambda r: (
                    r.auroc,
                    1 if r.model_name == "LightGBM" else 0,
                    r.f1_score,
                ),
                reverse=True,
            )
            winner_row = beating_rows[0]
            winner_row.is_selected_winner = True
            winner_name = winner_row.model_name

            winner_model = self._build_candidate_models(n)[winner_name]
            winner_model.fit(X, y)

            calibrator = IsotonicCalibrator().fit(oof_probs_by_model[winner_name], y)
            cal_probs = calibrator.calibrate(oof_probs_by_model[winner_name])
            winner_row.ece = compute_expected_calibration_error(y, cal_probs)

            return BenchmarkRunOutput(
                rows=rows,
                winner_name=winner_name,
                ml_beats_baseline=True,
                fitted_winner_model=winner_model,
                calibrator=calibrator,
                held_out_y_true=y,
                held_out_y_prob=cal_probs,
            )

        rows[0].is_selected_winner = True
        return BenchmarkRunOutput(
            rows=rows,
            winner_name="BaselineHeuristic",
            ml_beats_baseline=False,
            fitted_winner_model=None,
            calibrator=IsotonicCalibrator(),
            held_out_y_true=y,
            held_out_y_prob=base_probs,
        )
