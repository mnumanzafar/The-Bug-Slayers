"""
Engine 5 (B-11): SHAP Feature Attribution Explainer for Chunk Scoring.
Uses `shap.TreeExplainer` for tree ensembles (`LightGBM`, `RandomForest`, `DecisionTree`)
with centered marginal contribution fallback when operating in BaselineHeuristic or Linear mode.
"""
from __future__ import annotations

from typing import Any, List, Optional, Sequence, Tuple

import numpy as np

from contracts.core_schemas import ContentChunk, SHAPFeatureContribution
from core.ml_scorer.auto_labeler import (
    CANONICAL_FEATURE_NAMES,
    LEAKAGE_FEATURE_INDICES,
    features_to_vector,
)

try:
    import shap  # type: ignore[import-untyped]

    HAS_SHAP = True
except Exception:
    HAS_SHAP = False

# Canonical heuristic weights for centered marginal attribution when ML is in BASELINE mode
BASELINE_FEATURE_WEIGHTS: dict[str, float] = {
    "dense_similarity": 0.32,
    "heading_relevance": 0.22,
    "direct_answer_score": 0.14,
    "structured_answer_density": 0.12,
    "scannability_score": 0.10,
    "entity_clarity": 0.08,
    "has_faq_pattern": 0.07,
    "has_list": 0.06,
    "has_table": 0.06,
    "jev_colbert_maxsim": 0.10,
    "hybrid_rrf_score": 0.10,
    "bm25_score": 0.05,
    "position_ratio": -0.08,
    "jev_context_drift": -0.07,
}


class SHAPChunkExplainer:
    """
    Computes local per-chunk SHAP attributions and global mean |SHAP| feature importance.
    """

    def __init__(self, top_k_features: int = 8) -> None:
        self.top_k_features = max(1, int(top_k_features))

    def _compute_shap_matrix(
        self,
        X: np.ndarray,
        fitted_model: Optional[Any] = None,
    ) -> np.ndarray:
        """
        Return a matrix of shape `(N, 28)` containing signed SHAP contributions for each feature.
        """
        n, d = X.shape
        if n == 0:
            return np.zeros((0, d), dtype=np.float32)

        if HAS_SHAP and fitted_model is not None and not hasattr(fitted_model, "named_steps"):
            try:
                explainer = shap.TreeExplainer(fitted_model)
                raw_shap = explainer.shap_values(X)
                if isinstance(raw_shap, list) and len(raw_shap) >= 2:
                    shap_mat = np.asarray(raw_shap[1], dtype=np.float32)
                else:
                    shap_mat = np.asarray(raw_shap, dtype=np.float32)
                if shap_mat.ndim == 3:
                    shap_mat = shap_mat[:, :, -1]
                if shap_mat.shape == (n, d):
                    for idx in LEAKAGE_FEATURE_INDICES:
                        shap_mat[:, idx] = 0.0
                    return shap_mat
            except Exception:
                pass

        # Standardized marginal contribution around corpus mean (or reference benchmark targets)
        means = np.mean(X, axis=0) if n > 1 else np.full((d,), 0.45, dtype=np.float32)
        stds = np.std(X, axis=0)
        stds = np.where(stds < 1e-5, 1.0, stds)

        weights = np.zeros((d,), dtype=np.float32)
        if fitted_model is not None and hasattr(fitted_model, "feature_importances_"):
            fi = np.asarray(fitted_model.feature_importances_, dtype=np.float32)
            if len(fi) == d:
                signs = np.ones((d,), dtype=np.float32)
                signs[4] = -1.0   # position_ratio (later position reduces score)
                signs[27] = -1.0  # jev_context_drift
                weights = fi * signs
        elif (
            fitted_model is not None
            and hasattr(fitted_model, "named_steps")
            and "clf" in fitted_model.named_steps
            and hasattr(fitted_model.named_steps["clf"], "coef_")
        ):
            coef = np.asarray(fitted_model.named_steps["clf"].coef_, dtype=np.float32).reshape(-1)
            if len(coef) == d:
                weights = coef * 0.15

        if float(np.sum(np.abs(weights))) < 1e-6:
            for idx, fname in enumerate(CANONICAL_FEATURE_NAMES):
                weights[idx] = BASELINE_FEATURE_WEIGHTS.get(fname, 0.01)

        for idx in LEAKAGE_FEATURE_INDICES:
            weights[idx] = 0.0

        z_centered = (X - means) / stds
        z_centered = np.clip(z_centered, -2.5, 2.5)
        shap_mat = (z_centered * weights).astype(np.float32)
        return shap_mat

    def explain_chunks(
        self,
        chunks: Sequence[ContentChunk],
        fitted_model: Optional[Any] = None,
    ) -> Tuple[List[List[SHAPFeatureContribution]], List[SHAPFeatureContribution]]:
        """
        Compute:
          1. `per_chunk_shap`: list of top-K `SHAPFeatureContribution` items for each chunk
          2. `global_shap`: top-K global `SHAPFeatureContribution` items ranked by mean |SHAP|
        """
        if not chunks:
            return [], []

        X_masked = np.vstack(
            [features_to_vector(c.features, mask_label_leakage=True) for c in chunks]
        )
        X_raw = np.vstack(
            [features_to_vector(c.features, mask_label_leakage=False) for c in chunks]
        )

        shap_mat = self._compute_shap_matrix(X_masked, fitted_model=fitted_model)
        per_chunk_list: List[List[SHAPFeatureContribution]] = []

        for row_idx in range(len(chunks)):
            row_shap = shap_mat[row_idx]
            row_vals = X_raw[row_idx]
            items: List[SHAPFeatureContribution] = []
            for f_idx, fname in enumerate(CANONICAL_FEATURE_NAMES):
                if f_idx in LEAKAGE_FEATURE_INDICES:
                    continue
                items.append(
                    SHAPFeatureContribution(
                        feature_name=fname,
                        shap_value=round(float(row_shap[f_idx]), 4),
                        feature_value=round(float(row_vals[f_idx]), 4),
                    )
                )
            items.sort(key=lambda item: abs(item.shap_value), reverse=True)
            per_chunk_list.append(items[: self.top_k_features])

        mean_abs_shap = np.mean(np.abs(shap_mat), axis=0)
        mean_feat_val = np.mean(X_raw, axis=0)
        global_items: List[SHAPFeatureContribution] = []
        for f_idx, fname in enumerate(CANONICAL_FEATURE_NAMES):
            if f_idx in LEAKAGE_FEATURE_INDICES:
                continue
            global_items.append(
                SHAPFeatureContribution(
                    feature_name=fname,
                    shap_value=round(float(mean_abs_shap[f_idx]), 4),
                    feature_value=round(float(mean_feat_val[f_idx]), 4),
                )
            )
        global_items.sort(key=lambda item: abs(item.shap_value), reverse=True)

        return per_chunk_list, global_items[: self.top_k_features]

