"""
Unit tests for Phase 12 — Engine 5 (B-11, V-81, V-82):
ML Chunk Scorer, NIAI Module 4 5-Model Benchmark, SHAP Attributions,
Isotonic Calibration, Split-Conformal Intervals & Grounded Fix Generator.
"""
from __future__ import annotations

import hashlib
import json
from uuid import uuid4

import numpy as np

from contracts.core_schemas import ChunkFeatures28, ContentChunk
from core.ml_scorer import (
    CANONICAL_FEATURE_NAMES,
    AutoLabelingPipeline,
    IsotonicCalibrator,
    MLChunkScorer,
    NIAIModelBenchmarkRunner,
    SplitConformalPredictor,
    compute_expected_calibration_error,
    features_to_vector,
)


def _build_synthetic_chunk(
    is_strong: bool,
    idx: int,
    is_target: bool = True,
) -> ContentChunk:
    """
    Create a synthetic ContentChunk where strong chunks have high direct_answer_score,
    entity_clarity, bm25_score, and jev_colbert_maxsim, while weak chunks have low values.
    """
    if is_strong:
        text = (
            f"Section {idx}: Reciprocal Rank Fusion (RRF) is defined as a rank aggregation "
            "formula 1 / (60 + rank) that combines lexical BM25 and dense BGE vectors."
        )
        freq = 0.80 + (idx % 3) * 0.10
        features = ChunkFeatures28(
            word_count=26,
            sentence_count=2,
            char_count=len(text),
            heading_depth=2,
            position_ratio=0.10 + (idx % 4) * 0.05,
            has_list=True,
            has_table=idx % 2 == 0,
            has_code=False,
            has_question=True,
            keyword_density=0.12,
            avg_sentence_length=13.0,
            readability_score=68.0,
            unique_word_ratio=0.78,
            link_density=0.02,
            heading_relevance=0.85,
            has_faq_pattern=True,
            direct_answer_score=0.88,
            entity_clarity=0.84,
            scannability_score=0.82,
            structured_answer_density=0.75,
            bm25_score=9.5 + (idx % 3),
            dense_similarity=0.82,
            hybrid_rrf_score=0.86,
            retrieval_frequency=min(1.0, freq),
            avg_rank=1.5,
            rank_consistency=0.4,
            jev_colbert_maxsim=0.89,
            jev_context_drift=0.08,
        )
    else:
        text = f"Paragraph {idx}: It has some general background notes without clear structure or definitions."
        features = ChunkFeatures28(
            word_count=14,
            sentence_count=1,
            char_count=len(text),
            heading_depth=3,
            position_ratio=0.75 + (idx % 3) * 0.08,
            has_list=False,
            has_table=False,
            has_code=False,
            has_question=False,
            keyword_density=0.01,
            avg_sentence_length=14.0,
            readability_score=45.0,
            unique_word_ratio=0.50,
            link_density=0.10,
            heading_relevance=0.20,
            has_faq_pattern=False,
            direct_answer_score=0.15,
            entity_clarity=0.22,
            scannability_score=0.30,
            structured_answer_density=0.10,
            bm25_score=1.1,
            dense_similarity=0.25,
            hybrid_rrf_score=0.18,
            retrieval_frequency=0.0,
            avg_rank=6.0,
            rank_consistency=0.0,
            jev_colbert_maxsim=0.20,
            jev_context_drift=0.65,
        )

    cid = uuid4()
    return ContentChunk(
        chunk_id=cid,
        page_id=uuid4(),
        text=text,
        heading_text=f"Heading {idx}",
        heading_depth=features.heading_depth,
        heading_path=f"H1 > Heading {idx}",
        word_count=features.word_count,
        sentence_count=features.sentence_count,
        char_count=features.char_count,
        position_ratio=features.position_ratio,
        has_list=features.has_list,
        has_table=features.has_table,
        has_code=features.has_code,
        has_question=features.has_question,
        keyword_density=features.keyword_density,
        avg_sentence_length=features.avg_sentence_length,
        readability_score=features.readability_score,
        unique_word_ratio=features.unique_word_ratio,
        link_density=features.link_density,
        content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        chroma_id=str(cid),
        source_url="https://target.example.com/guide" if is_target else "https://comp.example.com/guide",
        is_target=is_target,
        features=features,
    )


def test_auto_labeler_weak_and_real_ground_truth_overrides() -> None:
    """
    Verify AutoLabelingPipeline assigns simulator_weak labels (>=0.70 -> 1, 0.0 -> 0),
    honors ground_truth_real overrides, and masks label-leakage indices in X.
    """
    audit_id = uuid4()
    c_pos = _build_synthetic_chunk(is_strong=True, idx=1)
    c_neg = _build_synthetic_chunk(is_strong=False, idx=2)
    c_override = _build_synthetic_chunk(is_strong=False, idx=3)

    pipeline = AutoLabelingPipeline()
    samples = pipeline.label_chunks(
        audit_id=audit_id,
        query="Reciprocal Rank Fusion",
        chunks=[c_pos, c_neg, c_override],
        ground_truth_overrides={c_override.chunk_id: 1},
    )

    assert len(samples) == 3
    by_id = {s.chunk_id: s for s in samples}
    assert by_id[c_pos.chunk_id].label == 1
    assert by_id[c_pos.chunk_id].label_source == "simulator_weak"
    assert by_id[c_neg.chunk_id].label == 0
    assert by_id[c_override.chunk_id].label == 1
    assert by_id[c_override.chunk_id].label_source == "ground_truth_real"
    assert by_id[c_override.chunk_id].confidence == 1.0

    X_masked, y, weights = AutoLabelingPipeline.samples_to_matrices(
        samples, mask_label_leakage=True
    )
    assert X_masked.shape == (3, 28)
    assert len(CANONICAL_FEATURE_NAMES) == 28
    # Leakage indices (23=retrieval_frequency, 24=avg_rank, 25=rank_consistency) must be zeroed
    assert np.all(X_masked[:, 23] == 0.0)
    assert np.all(X_masked[:, 24] == 0.0)
    assert weights[2] == 1.5  # ground_truth_real receives 1.5x weight


def test_niai_mod4_5model_benchmark_and_calibration_conformal() -> None:
    """
    Verify NIAIModelBenchmarkRunner compares BaselineHeuristic + 5 ML models (LogisticRegression,
    SVM, DecisionTree, RandomForest, LightGBM), and IsotonicCalibrator + SplitConformalPredictor
    produce calibrated probabilities and valid 90% prediction intervals.
    """
    audit_id = uuid4()
    chunks = [
        _build_synthetic_chunk(is_strong=(i % 2 == 0), idx=i)
        for i in range(20)
    ]
    pipeline = AutoLabelingPipeline()
    samples = pipeline.label_chunks(audit_id=audit_id, query="RRF benchmark", chunks=chunks)

    runner = NIAIModelBenchmarkRunner(random_state=42)
    bench = runner.run_benchmark(samples)

    model_names = [r.model_name for r in bench.rows]
    assert model_names == [
        "BaselineHeuristic",
        "LogisticRegression",
        "SVM",
        "DecisionTree",
        "RandomForest",
        "LightGBM",
    ]
    selected = [r for r in bench.rows if r.is_selected_winner]
    assert len(selected) == 1

    # Verify IsotonicCalibrator & ECE
    y_true = np.array([0, 0, 0, 0, 0, 1, 1, 1, 1, 1], dtype=np.int32)
    raw_probs = np.array([0.25, 0.30, 0.20, 0.35, 0.28, 0.72, 0.80, 0.75, 0.85, 0.90])
    calibrator = IsotonicCalibrator().fit(raw_probs, y_true)
    cal_probs = calibrator.calibrate(raw_probs)
    ece_after = compute_expected_calibration_error(y_true, cal_probs)
    assert 0.0 <= ece_after <= 0.15

    # Verify SplitConformalPredictor 90% interval
    rng = np.random.default_rng(42)
    y_cal_true = np.linspace(30.0, 85.0, 30)
    y_cal_pred = y_cal_true + rng.normal(0.0, 3.5, size=30)
    conformal = SplitConformalPredictor(coverage_target=0.90).fit_residuals(
        y_cal_true, y_cal_pred
    )
    interval = conformal.build_interval(point_estimate_0_100=72.4)
    assert interval.lower_bound < interval.point_estimate < interval.upper_bound
    assert interval.calibration_n == 30
    assert interval.coverage_target == 0.90
    assert interval.low_confidence is False


def test_ml_chunk_scorer_shap_fixes_and_onnx_int8_manifest(tmp_path) -> None:
    """
    Verify MLChunkScorer scores chunks, computes per-chunk and global SHAP attributions,
    generates grounded ChunkFixSuggestion items for weak target chunks, and exports INT8 metadata.
    """
    audit_id = uuid4()
    target_chunks = [
        _build_synthetic_chunk(is_strong=True, idx=0, is_target=True),
        _build_synthetic_chunk(is_strong=False, idx=1, is_target=True),
        _build_synthetic_chunk(is_strong=True, idx=2, is_target=True),
        _build_synthetic_chunk(is_strong=False, idx=3, is_target=True),
    ]
    ref_chunks = [
        _build_synthetic_chunk(is_strong=(i % 2 == 0), idx=i + 10, is_target=False)
        for i in range(12)
    ]

    scorer = MLChunkScorer(min_training_samples=10, random_state=42)
    out = scorer.score_chunks(
        audit_id=audit_id,
        query="How does Reciprocal Rank Fusion work?",
        target_chunks=target_chunks,
        reference_chunks=ref_chunks,
        headline_geo_score=64.5,
    )

    assert len(out.quality_scores_by_chunk) == 4
    # Strong chunks must score strictly higher than weak chunks
    assert (
        out.quality_scores_by_chunk[target_chunks[0].chunk_id]
        > out.quality_scores_by_chunk[target_chunks[1].chunk_id]
    )

    # SHAP contributions populated for every target chunk + global importance
    assert len(out.shap_by_chunk[target_chunks[0].chunk_id]) == 8
    assert len(out.global_shap_importance) == 8
    assert out.global_shap_importance[0].shap_value >= out.global_shap_importance[-1].shap_value

    # Weak target chunks (indices 1 and 3) receive grounded ChunkFixSuggestion items
    assert len(out.fix_suggestions) == 2
    fix_0 = out.fix_suggestions[0]
    assert fix_0.chunk_id in {target_chunks[1].chunk_id, target_chunks[3].chunk_id}
    assert len(fix_0.recommendation) > 20
    assert fix_0.competitor_evidence is not None

    # ONNX INT8 manifest export
    manifest_file = scorer.export_onnx_int8_metadata(tmp_path / "models")
    assert manifest_file.exists()
    manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
    assert manifest_data["quantization"] == "INT8_DYNAMIC"
    assert manifest_data["input_dimension"] == 28

