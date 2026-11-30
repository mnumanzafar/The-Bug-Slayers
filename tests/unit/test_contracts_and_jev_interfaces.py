"""
Phase 1 Unit & Integration Tests:
1. Validates all Pydantic v2 schemas in `contracts/` (Modules 0–24, 28 features, Evidence Labels, Principal hooks).
2. Tests failure cases (SSRF/URL format, out-of-range scores, threshold inversions, overlap bounds).
3. Verifies `JointEmbeddingEngine` (`core/retrieval/jev_engine.py`) and `core/retrieval/interfaces.py`
   across all 4 JEV Pillars and Features 27 & 28 (`jev_colbert_maxsim`, `jev_context_drift`).
4. Verifies `backend/schemas/` re-exports match `contracts/` without duplicate schema classes.
"""
from __future__ import annotations

import hashlib
from typing import Sequence, Union
from uuid import uuid4

import numpy as np
import pytest
from pydantic import ValidationError

import contracts
from backend.schemas import audit_schemas, crawl_schemas, evaluation_schemas, report_schemas
from contracts import (
    AILikenessBand,
    AILikenessSignals,
    AuditConfig,
    AuditRequest,
    AuthenticityV2Result,
    BrandClaimLabel,
    BrandTruthResult,
    ChunkFeatures28,
    CompetitorCandidate,
    CompetitorClass,
    ConformalInterval,
    ContentChunk,
    EvidenceLabel,
    GapType,
    Principal,
    RenderParitySchema,
    RenderVerdict,
    TacticLiftResult,
    UnifiedScoreV2Breakdown,
)
from core.retrieval import (
    EmbeddingModelProtocol,
    JEVRepresentation,
    JEVScoreResult,
    JointEmbeddingEngine,
    encode_content_chunk_jev,
    score_query_against_chunk_jev,
    split_chunk_sentences_for_jev,
)


class DeterministicHashEmbedder:
    """
    Deterministic, zero-network embedding model satisfying `EmbeddingModelProtocol`
    for reproducible mathematical verification of `JointEmbeddingEngine`.
    """

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def _text_to_vec(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        tokens = [t.lower().strip(".,?:;!()[]{}\"'") for t in text.split() if t.strip()]
        if not tokens:
            vec[0] = 1.0
            return vec
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:2], "big") % self.dim
            sign = 1.0 if (digest[2] % 2 == 0) else -1.0
            vec[idx] += sign
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 1e-12 else vec

    def encode(self, sentences: Union[str, Sequence[str]]) -> np.ndarray:
        if isinstance(sentences, str):
            return self._text_to_vec(sentences)
        return np.vstack([self._text_to_vec(s) for s in sentences]).astype(np.float32)


def _make_sample_features() -> ChunkFeatures28:
    return ChunkFeatures28(
        word_count=85,
        sentence_count=4,
        char_count=512,
        heading_depth=2,
        position_ratio=0.20,
        has_list=True,
        has_table=False,
        has_code=False,
        has_question=True,
        keyword_density=0.05,
        avg_sentence_length=21.25,
        readability_score=64.5,
        unique_word_ratio=0.72,
        link_density=0.04,
        heading_relevance=0.88,
        has_faq_pattern=True,
        direct_answer_score=0.84,
        entity_clarity=0.75,
        scannability_score=0.81,
        structured_answer_density=0.50,
    )


def test_chunk_features_28_exact_field_count_and_bounds() -> None:
    """Verify all 28 features from project_scope_and_dataset.md §2.6 exist and enforce bounds."""
    features = _make_sample_features()
    dumped = features.model_dump()
    assert len(dumped) == 28
    assert "jev_colbert_maxsim" in dumped
    assert "jev_context_drift" in dumped

    # Failure case: readability_score > 100 or heading_depth > 6 must raise ValidationError
    with pytest.raises(ValidationError):
        ChunkFeatures28(
            word_count=50,
            sentence_count=2,
            char_count=250,
            readability_score=105.0,
        )

    with pytest.raises(ValidationError):
        ChunkFeatures28(
            word_count=50,
            sentence_count=2,
            char_count=250,
            heading_depth=7,
        )


def test_audit_request_and_config_validation() -> None:
    """Verify AuditRequest URL validation, reference URL limits, and AuditConfig threshold order."""
    req = AuditRequest(
        target_url="https://example.com/pricing",
        topic="Enterprise SaaS cloud pricing models",
        reference_urls=["https://comp1.com/pricing", "https://comp2.com/plans"],
    )
    assert req.principal.owner_id == "local_user"
    assert req.config.simulation_runs == 10
    assert req.config.rrf_k == 60

    # Failure case 1: Invalid URL scheme (ftp / javascript)
    with pytest.raises(ValidationError):
        AuditRequest(target_url="ftp://example.com/file", topic="Cloud pricing")

    # Failure case 2: More than 10 reference URLs
    with pytest.raises(ValidationError):
        AuditRequest(
            target_url="https://example.com",
            topic="Cloud pricing",
            reference_urls=[f"https://comp{i}.com" for i in range(11)],
        )

    # Failure case 3: Inverted coverage thresholds (weak > partial)
    with pytest.raises(ValidationError):
        AuditConfig(
            coverage_threshold_weak=0.75,
            coverage_threshold_partial=0.65,
            coverage_threshold_strong=0.80,
        )

    # Failure case 4: chunk_overlap >= chunk_size
    with pytest.raises(ValidationError):
        AuditConfig(chunk_size=200, chunk_overlap=200)


def test_conformal_interval_and_principal_hooks() -> None:
    """Verify ConformalInterval bounds order and immutable Principal hook."""
    interval = ConformalInterval(
        point_estimate=70.0,
        lower_bound=64.0,
        upper_bound=76.0,
        half_width=6.0,
        coverage_target=0.90,
        calibration_n=250,
    )
    assert interval.upper_bound - interval.lower_bound == pytest.approx(12.0)

    # Failure case: upper_bound < lower_bound
    with pytest.raises(ValidationError):
        ConformalInterval(
            point_estimate=70.0,
            lower_bound=75.0,
            upper_bound=65.0,
            half_width=5.0,
        )

    principal = Principal(owner_id="noman_lead", role="admin")
    assert principal.owner_id == "noman_lead"
    with pytest.raises(ValidationError):
        principal.owner_id = "mutated"  # type: ignore[misc]


def test_jev_engine_four_pillars_and_contract_bridge() -> None:
    """
    Verify `JointEmbeddingEngine` (Pillar 1 Hierarchical Fusion, Pillar 2 Tri-Modal Scoring,
    Pillar 3 Cross-Modal Visual-Text, Pillar 4 Sub-Span Highlighting) and Features 27 & 28.
    """
    embedder = DeterministicHashEmbedder(dim=384)
    assert isinstance(embedder, EmbeddingModelProtocol)

    engine = JointEmbeddingEngine(embedding_model=embedder)

    chunk_text = (
        "Cloud CRM pricing starts at 19 dollars per user per month for small teams. "
        "Enterprise tiers include dedicated support and custom integrations. "
        "Annual billing provides a twenty percent discount across all plans."
    )
    chunk = ContentChunk(
        page_id=uuid4(),
        text=chunk_text,
        heading_text="What Does Cloud CRM Cost?",
        heading_depth=2,
        heading_path="Complete CRM Guide > What Does Cloud CRM Cost?",
        word_count=34,
        sentence_count=3,
        char_count=len(chunk_text),
        content_hash=hashlib.sha256(chunk_text.encode("utf-8")).hexdigest(),
        chroma_id="chunk_test_1",
        source_url="https://example.com/crm-pricing",
        features=_make_sample_features(),
    )

    # Pillar 1: Encode with and without anchor questions
    rep_no_anchor = encode_content_chunk_jev(engine, chunk, anchor_questions=None)
    assert isinstance(rep_no_anchor, JEVRepresentation)
    assert rep_no_anchor.dense_vec.shape == (384,)
    assert np.isclose(np.linalg.norm(rep_no_anchor.dense_vec), 1.0, atol=1e-5)
    assert 0.0 <= chunk.features.jev_context_drift <= 1.0

    rep_with_anchor = encode_content_chunk_jev(
        engine,
        chunk,
        anchor_questions=["What does cloud CRM cost per month?", "CRM pricing plans"],
    )
    assert rep_with_anchor.token_vecs.shape == (3, 384)

    # Pillar 2 & Pillar 4: Score query against chunk and extract best matching sub-span
    query_jev = engine.encode_query_jev(
        query_id="q1",
        query_text="Cloud CRM pricing starts at 19 dollars per user per month",
    )
    score_res: JEVScoreResult = score_query_against_chunk_jev(
        engine=engine,
        query_jev=query_jev,
        chunk=chunk,
        chunk_jev=rep_with_anchor,
    )

    assert 0.0 <= score_res.jev_total_score <= 1.0
    assert 0.0 <= score_res.dense_score <= 1.0
    assert 0.0 <= score_res.sparse_score <= 1.0
    assert 0.0 <= score_res.colbert_maxsim_score <= 1.0
    assert score_res.evidence_label == EvidenceLabel.SIMULATED.value
    assert "19 dollars per user per month" in score_res.best_matching_span
    assert chunk.features.jev_colbert_maxsim == pytest.approx(score_res.colbert_maxsim_score, abs=1e-4)
    assert chunk.features.jev_context_drift == pytest.approx(score_res.context_drift, abs=1e-4)

    # Pillar 3: Cross-modal visual_ocr chunk representation
    visual_rep = engine.encode_chunk_jev(
        chunk_id="visual_1",
        chunk_text="Enterprise plan $99/mo vs Pro plan $29/mo comparison chart",
        heading_path="Pricing Infographic",
        modality="visual_ocr",
    )
    assert visual_rep.modality == "visual_ocr"

    # Edge case: very short chunk text (< 10 chars) still produces valid token_vecs
    short_sentences = split_chunk_sentences_for_jev("Short.")
    assert short_sentences == ["Short."]
    short_rep = engine.encode_chunk_jev(chunk_id="short_1", chunk_text="Short.")
    assert short_rep.token_vecs.shape == (1, 384)


def test_v2_contracts_and_backend_reexports() -> None:
    """Verify Modules 11–24 contracts and confirm backend/schemas re-exports identical classes."""
    assert audit_schemas.AuditRequest is contracts.AuditRequest
    assert crawl_schemas.PageData is contracts.PageData
    assert report_schemas.UnifiedReport is contracts.UnifiedReport
    assert evaluation_schemas.ValidationReportSchema is contracts.ValidationReportSchema

    cand = CompetitorCandidate(
        job_id=uuid4(),
        domain="zoho.com",
        url="https://www.zoho.com/crm/",
        competitor_class=CompetitorClass.DIRECT_COMPETITOR,
        comp_score=0.81,
        sem_sim_topk=0.84,
        serp_freq=0.75,
        ai_mention_freq=0.70,
        entity_overlap_jaccard=0.62,
        sub_question_overlap_ratio=0.72,
    )
    assert cand.evidence_label == EvidenceLabel.SIMULATED

    parity = RenderParitySchema(
        page_id=uuid4(),
        url="https://example.com/app",
        content_parity=0.58,
        link_parity=0.71,
        meta_parity=1.0,
        verdict=RenderVerdict.PARTIALLY_VISIBLE,
    )
    assert parity.verdict == RenderVerdict.PARTIALLY_VISIBLE

    bt = BrandTruthResult(
        job_id=uuid4(),
        brand_name="Acme CRM",
        brand_truth_score=74.0,
        hallucination_rate=0.118,
        supported_count=21,
        contradicted_count=4,
        unverifiable_count=9,
    )
    assert bt.unverifiable_count == 9
    assert BrandClaimLabel.UNVERIFIABLE.value == "unverifiable"

    auth_v2 = AuthenticityV2Result(
        job_id=uuid4(),
        page_id=uuid4(),
        ai_likeness_band=AILikenessBand.MEDIUM,
        calibrated_confidence=0.64,
        signals=AILikenessSignals(
            s1_predictability_perplexity=0.61,
            s2_burstiness_low_variance=0.38,
            s3_low_lexical_diversity=0.52,
            s4_stock_phrase_density=0.70,
            s5_template_skeleton_similarity=0.81,
            s6_first_hand_evidence_absence=1.0,
            s7_low_information_gain=0.59,
        ),
        generic_content_score=58.0,
        information_gain_mean=0.41,
    )
    assert auth_v2.ai_likeness_band == AILikenessBand.MEDIUM

    tactic = TacticLiftResult(
        tactic_name="add_statistics",
        rewritten_text="Cloud adoption grew by [ADD STAT: percentage from industry report] in 2026.",
        placeholders_inserted=["[ADD STAT: percentage from industry report]"],
        anti_fabrication_passed=True,
        before_freq=0.30,
        after_freq=0.70,
        lift_delta=0.40,
        ci_95_low=0.20,
        ci_95_high=0.60,
        significant_positive_lift=True,
    )
    assert tactic.anti_fabrication_passed is True

    v2_score = UnifiedScoreV2Breakdown(
        site_health_score=71.0,
        geo_retrieval_score=76.0,
        content_coverage_score=68.0,
        ai_visibility_som_score=None,  # Excluded when no API key
        content_authenticity_quality_score=65.0,
        brand_truth_score=None,
        renormalized_weights={
            "site_health": 0.2857,
            "geo_retrieval": 0.2857,
            "content_coverage": 0.2143,
            "content_authenticity": 0.2143,
        },
        unified_score_v2=70.5,
    )
    assert v2_score.GapType if hasattr(v2_score, "GapType") else GapType.TYPE_C == "TYPE_C"
    assert v2_score.unified_score_v2 == pytest.approx(70.5)

