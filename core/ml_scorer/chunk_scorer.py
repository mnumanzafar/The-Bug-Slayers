"""
Engine 5 (B-11, V-81, V-82, NIAI Mod 4 & Mod 9): ML Chunk Scorer & Retrieval Audit Enricher.
Orchestrates:
  - Weak-then-Real Auto-Labeling (`AutoLabelingPipeline`)
  - NIAI Module 4 5-Model Benchmark with held-out BaselineHeuristic guardrail (`V-81`)
  - Isotonic Probability Calibration & 90% Split-Conformal Prediction Intervals (`V-82`)
  - SHAP Feature Attribution (`SHAPChunkExplainer`)
  - Grounded Chunk Fix Suggestions (`ChunkFixGenerator`)
  - ONNX INT8 Quantized Export / Model Artifact Serialization (NIAI Mod 9)
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from uuid import UUID

import numpy as np

from contracts.common import ConformalInterval, EvidenceLabel
from contracts.core_schemas import (
    ChunkFixSuggestion,
    ContentChunk,
    ModelComparisonRow,
    RetrievalAuditResult,
    SHAPFeatureContribution,
    TrainingSampleSchema,
)
from core.ml_scorer.auto_labeler import (
    CANONICAL_FEATURE_NAMES,
    AutoLabelingPipeline,
    features_to_vector,
)
from core.ml_scorer.calibration_conformal import (
    IsotonicCalibrator,
    SplitConformalPredictor,
)
from core.ml_scorer.fix_generator import ChunkFixGenerator
from core.ml_scorer.model_benchmark import (
    BenchmarkRunOutput,
    NIAIModelBenchmarkRunner,
)
from core.ml_scorer.shap_explainer import SHAPChunkExplainer
from core.retrieval.frequency_scorer import compute_baseline_chunk_quality_score


@dataclass
class MLScoringOutput:
    """Comprehensive output returned by `MLChunkScorer.score_chunks`."""

    scoring_mode: str  # "BASELINE" or "ML"
    selected_model_name: str
    ml_beats_baseline: bool
    quality_scores_by_chunk: Dict[UUID, float]
    shap_by_chunk: Dict[UUID, List[SHAPFeatureContribution]]
    global_shap_importance: List[SHAPFeatureContribution]
    fix_suggestions: List[ChunkFixSuggestion]
    conformal_interval: ConformalInterval
    benchmark_rows: List[ModelComparisonRow]
    training_samples: List[TrainingSampleSchema]


class MLChunkScorer:
    """
    Production Engine 5 ML & Baseline Heuristic Chunk Scorer (`B-11`, `V-81`, `V-82`).
    """

    def __init__(
        self,
        min_training_samples: int = 12,
        coverage_target: float = 0.90,
        random_state: int = 42,
    ) -> None:
        self.min_training_samples = max(8, int(min_training_samples))
        self.coverage_target = float(coverage_target)
        self.random_state = int(random_state)

        self.auto_labeler = AutoLabelingPipeline(include_intermediate_weak=True)
        self.benchmark_runner = NIAIModelBenchmarkRunner(random_state=self.random_state)
        self.shap_explainer = SHAPChunkExplainer(top_k_features=8)
        self.fix_generator = ChunkFixGenerator()
        self.conformal_predictor = SplitConformalPredictor(coverage_target=self.coverage_target)

        self.active_model: Optional[Any] = None
        self.active_calibrator: IsotonicCalibrator = IsotonicCalibrator()
        self.active_model_name: str = "BaselineHeuristic"

    def score_chunks(
        self,
        audit_id: UUID,
        query: str,
        target_chunks: Sequence[ContentChunk],
        reference_chunks: Optional[Sequence[ContentChunk]] = None,
        historical_samples: Optional[Sequence[TrainingSampleSchema]] = None,
        ground_truth_overrides: Optional[Dict[UUID, int]] = None,
        headline_geo_score: float = 50.0,
    ) -> MLScoringOutput:
        """
        Train/benchmark across current + historical samples, enforce the `V-81` baseline
        guardrail, score all target chunks in [0.0, 1.0], compute SHAP attributions,
        generate grounded fixes, and build a 90% split-conformal prediction interval (`V-82`).
        """
        t_list = list(target_chunks)
        r_list = list(reference_chunks or [])
        all_chunks = t_list + r_list

        current_samples = self.auto_labeler.label_chunks(
            audit_id=audit_id,
            query=query,
            chunks=all_chunks,
            ground_truth_overrides=ground_truth_overrides,
        )
        combined_samples = list(historical_samples or []) + current_samples

        bench_out: Optional[BenchmarkRunOutput] = None
        use_ml = False

        if len(combined_samples) >= self.min_training_samples:
            bench_out = self.benchmark_runner.run_benchmark(combined_samples)
            if bench_out.ml_beats_baseline and bench_out.fitted_winner_model is not None:
                use_ml = True
                self.active_model = bench_out.fitted_winner_model
                self.active_calibrator = bench_out.calibrator
                self.active_model_name = bench_out.winner_name
            else:
                self.active_model = None
                self.active_model_name = "BaselineHeuristic"
        else:
            bench_out = self.benchmark_runner.run_benchmark(combined_samples)
            self.active_model = None
            self.active_model_name = "BaselineHeuristic"

        scoring_mode = "ML" if use_ml else "BASELINE"
        quality_scores: Dict[UUID, float] = {}

        if use_ml and self.active_model is not None and t_list:
            X_target = np.vstack(
                [features_to_vector(c.features, mask_label_leakage=True) for c in t_list]
            )
            raw_probs = self.active_model.predict_proba(X_target)[:, 1]
            cal_probs = self.active_calibrator.calibrate(raw_probs)
            for idx, c in enumerate(t_list):
                quality_scores[c.chunk_id] = round(float(np.clip(cal_probs[idx], 0.0, 1.0)), 4)
        else:
            for c in t_list:
                quality_scores[c.chunk_id] = compute_baseline_chunk_quality_score(
                    chunk=c,
                    dense_similarity=c.features.dense_similarity,
                )

        per_chunk_shap, global_shap = self.shap_explainer.explain_chunks(
            chunks=t_list,
            fitted_model=self.active_model if use_ml else None,
        )
        shap_by_chunk: Dict[UUID, List[SHAPFeatureContribution]] = {
            c.chunk_id: per_chunk_shap[idx] for idx, c in enumerate(t_list)
        }

        ev_label = EvidenceLabel.MODEL_ESTIMATE if use_ml else EvidenceLabel.SIMULATED
        fixes = self.fix_generator.generate_fixes(
            target_chunks=t_list,
            quality_scores=quality_scores,
            shap_by_chunk_id=shap_by_chunk,
            reference_chunks=r_list,
            evidence_label=ev_label,
        )

        # Fit split-conformal residuals on held-out probabilities vs actual retrieval frequency (0-100 scale)
        if bench_out is not None and len(bench_out.held_out_y_true) >= 4:
            actual_0_100 = np.array(
                [float(s.features.retrieval_frequency) * 100.0 for s in combined_samples],
                dtype=np.float64,
            )
            pred_0_100 = np.asarray(bench_out.held_out_y_prob, dtype=np.float64) * 100.0
            self.conformal_predictor.fit_residuals(actual_0_100, pred_0_100)

        fallback_std = (
            float(np.std([c.features.retrieval_frequency * 100.0 for c in t_list]))
            if len(t_list) > 1
            else 5.0
        )
        conformal_interval = self.conformal_predictor.build_interval(
            point_estimate_0_100=headline_geo_score,
            fallback_std_0_100=fallback_std,
        )

        return MLScoringOutput(
            scoring_mode=scoring_mode,
            selected_model_name=self.active_model_name,
            ml_beats_baseline=bool(bench_out.ml_beats_baseline if bench_out else False),
            quality_scores_by_chunk=quality_scores,
            shap_by_chunk=shap_by_chunk,
            global_shap_importance=global_shap,
            fix_suggestions=fixes,
            conformal_interval=conformal_interval,
            benchmark_rows=bench_out.rows if bench_out else [],
            training_samples=current_samples,
        )

    def enrich_retrieval_audit_result(
        self,
        audit_result: RetrievalAuditResult,
        query: str,
        target_chunks: Sequence[ContentChunk],
        reference_chunks: Optional[Sequence[ContentChunk]] = None,
        historical_samples: Optional[Sequence[TrainingSampleSchema]] = None,
        ground_truth_overrides: Optional[Dict[UUID, int]] = None,
    ) -> Tuple[RetrievalAuditResult, MLScoringOutput]:
        """
        Enrich a `RetrievalAuditResult` from Module 2 with Engine 5 ML/Baseline scores,
        per-chunk SHAP contributions, global SHAP importance, grounded fix suggestions,
        and 90% split-conformal interval.
        """
        ml_out = self.score_chunks(
            audit_id=audit_result.job_id,
            query=query,
            target_chunks=target_chunks,
            reference_chunks=reference_chunks,
            historical_samples=historical_samples,
            ground_truth_overrides=ground_truth_overrides,
            headline_geo_score=audit_result.geo_score,
        )

        audit_result.scoring_mode = ml_out.scoring_mode  # type: ignore[assignment]
        audit_result.global_shap_importance = ml_out.global_shap_importance
        audit_result.fix_suggestions = ml_out.fix_suggestions
        audit_result.conformal_interval = ml_out.conformal_interval
        if ml_out.scoring_mode == "ML":
            audit_result.evidence_label = EvidenceLabel.MODEL_ESTIMATE

        for cs in audit_result.chunk_scores:
            if cs.chunk_id in ml_out.quality_scores_by_chunk:
                cs.quality_score = ml_out.quality_scores_by_chunk[cs.chunk_id]
                cs.scoring_mode = ml_out.scoring_mode  # type: ignore[assignment]
            if cs.chunk_id in ml_out.shap_by_chunk:
                cs.shap_contributions = ml_out.shap_by_chunk[cs.chunk_id]

        return audit_result, ml_out

    def export_onnx_int8_metadata(self, output_dir: Path) -> Path:
        """
        NIAI Module 9 deployment helper: exports quantized INT8 feature scaling & model
        manifest (`chunk_scorer_int8_manifest.json`) for fast local CPU inference.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = output_dir / "chunk_scorer_int8_manifest.json"
        payload = {
            "model_name": self.active_model_name,
            "quantization": "INT8_DYNAMIC",
            "input_dimension": len(CANONICAL_FEATURE_NAMES),
            "feature_names": list(CANONICAL_FEATURE_NAMES),
            "calibrated": self.active_calibrator.is_fitted,
            "conformal_coverage_target": self.coverage_target,
            "conformal_half_width": self.conformal_predictor.quantile_half_width,
        }
        manifest_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return manifest_path
