"""
Engine 5 (B-11, V-81, V-82): ML Chunk Scorer, NIAI Mod 4 5-Model Benchmark,
SHAP Feature Attributions, Isotonic Calibration, Split-Conformal Intervals & Fix Generator.
"""
from core.ml_scorer.auto_labeler import (
    CANONICAL_FEATURE_NAMES,
    LEAKAGE_FEATURE_INDICES,
    AutoLabelingPipeline,
    features_to_vector,
)
from core.ml_scorer.calibration_conformal import (
    IsotonicCalibrator,
    SplitConformalPredictor,
    compute_expected_calibration_error,
)
from core.ml_scorer.chunk_scorer import MLChunkScorer, MLScoringOutput
from core.ml_scorer.fix_generator import ChunkFixGenerator
from core.ml_scorer.model_benchmark import (
    BenchmarkRunOutput,
    NIAIModelBenchmarkRunner,
    compute_baseline_scores_from_matrix,
)
from core.ml_scorer.shap_explainer import SHAPChunkExplainer

__all__ = [
    "CANONICAL_FEATURE_NAMES",
    "LEAKAGE_FEATURE_INDICES",
    "AutoLabelingPipeline",
    "features_to_vector",
    "IsotonicCalibrator",
    "SplitConformalPredictor",
    "compute_expected_calibration_error",
    "MLChunkScorer",
    "MLScoringOutput",
    "ChunkFixGenerator",
    "BenchmarkRunOutput",
    "NIAIModelBenchmarkRunner",
    "compute_baseline_scores_from_matrix",
    "SHAPChunkExplainer",
]

