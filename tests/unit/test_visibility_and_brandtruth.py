"""
Unit tests for Phase 17:
- Module 14: AI Visibility Tracker (Prompt Universe M14.1, Multi-LLM Observed Tracker M14.2,
  SoM / CS / PWV / Wilson CIs / Split-Half Reliability / Citation Gaps, Mini-Answer Synthesizer M14.3)
- Module 15: Brand Truth (Atomic Claim Extraction, NLI Verifier, HallucinationRate & BrandTruthScore)
"""
from __future__ import annotations

from uuid import uuid4

from contracts.common import (
    BrandClaimLabel,
    EvidenceLabel,
    FunnelStage,
    QueryIntent,
    QueryPersona,
)
from contracts.core_schemas import ChunkFeatures28, ContentChunk
from contracts.v2_schemas import PromptItem
from core.brand_truth import BrandTruthVerifier
from core.visibility_tracker import (
    MiniAnswerSynthesizer,
    MultiLLMVisibilityTracker,
    PromptUniverseBuilder,
    wilson_confidence_interval,
)


def _make_chunk(url: str, text: str, idx: int = 0) -> ContentChunk:
    words = text.split()
    wc = max(1, len(words))
    sc = max(1, text.count("."))
    cc = max(1, len(text))
    return ContentChunk(
        chunk_id=uuid4(),
        page_id=uuid4(),
        source_url=url,
        text=text,
        heading_text=f"Section {idx}",
        heading_depth=2,
        heading_path=f"Documentation > Section {idx}",
        word_count=wc,
        sentence_count=sc,
        char_count=cc,
        position_ratio=0.2,
        content_hash=f"hash_{idx}_{wc}",
        chroma_id=f"chroma_{idx}",
        features=ChunkFeatures28(
            word_count=wc,
            sentence_count=sc,
            char_count=cc,
            heading_depth=2,
            position_ratio=0.2,
        ),
    )


def test_module14_prompt_universe_builder_tagging_deduplication_and_versioning() -> None:
    builder = PromptUniverseBuilder(min_prompts=55, max_prompts=120)
    universe = builder.build_universe(
        topic="Generative Engine Optimization",
        entities=["Hybrid RRF", "Schema.org JSON-LD", "BGE Embeddings", "ColBERT Reranker"],
        sub_questions=[
            "How does Reciprocal Rank Fusion combine BM25 and dense vectors?",
            "What is the best pricing plan for enterprise GEO auditing?",
        ],
        discovery_queries=["best Generative Engine Optimization platforms vs competitors"],
        include_multilingual=True,
        version=1,
    )

    assert universe.version == 1
    assert 55 <= len(universe.prompts) <= 120

    intents_present = {p.intent for p in universe.prompts}
    personas_present = {p.persona for p in universe.prompts}
    funnels_present = {p.funnel_stage for p in universe.prompts}
    langs_present = {p.language for p in universe.prompts}

    assert QueryIntent.INFORMATIONAL in intents_present
    assert QueryIntent.COMPARISON in intents_present
    assert QueryIntent.TRANSACTIONAL in intents_present
    assert QueryPersona.BEGINNER in personas_present
    assert QueryPersona.BUYER in personas_present
    assert QueryPersona.EXPERT in personas_present
    assert FunnelStage.AWARENESS in funnels_present
    assert FunnelStage.CONSIDERATION in funnels_present
    assert FunnelStage.DECISION in funnels_present
    assert "en" in langs_present
    assert "ur" in langs_present
    assert "roman_ur" in langs_present

    # Test versioning update
    remove_id = universe.prompts[0].prompt_id
    added_prompt = PromptItem(
        text="Custom user-added prompt for GEO citation benchmark?",
        intent=QueryIntent.INFORMATIONAL,
        persona=QueryPersona.EXPERT,
        funnel_stage=FunnelStage.CONSIDERATION,
        importance_score=0.99,
    )
    updated = PromptUniverseBuilder.update_prompt_set(
        existing=universe,
        add_prompts=[added_prompt],
        remove_prompt_ids={remove_id},
    )
    assert updated.version == 2
    assert all(p.prompt_id != remove_id for p in updated.prompts)
    assert any(p.text == added_prompt.text for p in updated.prompts)


def test_module14_multi_llm_tracker_som_cs_pwv_wilson_ci_citation_gaps_and_mini_answer() -> None:
    # Verify exact Wilson 95% CI properties
    ci_low, ci_high = wilson_confidence_interval(successes=6, total=10)
    assert 0.30 <= ci_low < 0.60 < ci_high <= 0.85

    builder = PromptUniverseBuilder(min_prompts=4, max_prompts=4)
    prompt_set = builder.build_universe(topic="AI SEO Audit", entities=["BGE", "RRF"])
    p1, p2, p3, p4 = prompt_set.prompts[:4]

    tracker = MultiLLMVisibilityTracker()
    run_id = uuid4()
    job_id = uuid4()
    target = "bugslayers.io"
    comp_a = "rival-seo.com"
    comp_b = "auditpro.ai"
    brands = [target, comp_a, comp_b]

    answers = [
        # Prompt 1 (2 runs): Target mentioned 1st in both, cited in both
        tracker.build_answer_record(
            run_id=run_id,
            prompt=p1,
            provider="openai",
            model_name="gpt-4o-mini",
            model_version="2024-07",
            run_idx=1,
            answer_text="BugSlayers (https://bugslayers.io/docs) is the best and most accurate AI SEO platform compared to rival-seo.com.",
            tracked_brands=brands,
            target_brand=target,
        ),
        tracker.build_answer_record(
            run_id=run_id,
            prompt=p1,
            provider="gemini",
            model_name="gemini-1.5-flash",
            model_version="001",
            run_idx=2,
            answer_text="For reliable hybrid retrieval auditing, https://bugslayers.io/guide leads ahead of auditpro.ai.",
            tracked_brands=brands,
            target_brand=target,
        ),
        # Prompt 2 (2 runs): Competitor A cited in 100% of runs, Target cited in 0% -> Citation Gap!
        tracker.build_answer_record(
            run_id=run_id,
            prompt=p2,
            provider="openai",
            model_name="gpt-4o-mini",
            model_version="2024-07",
            run_idx=1,
            answer_text="According to https://rival-seo.com/pricing, enterprise plans include automated site crawls.",
            tracked_brands=brands,
            target_brand=target,
        ),
        tracker.build_answer_record(
            run_id=run_id,
            prompt=p2,
            provider="gemini",
            model_name="gemini-1.5-flash",
            model_version="001",
            run_idx=2,
            answer_text="See https://rival-seo.com/enterprise for complete comparison tables and auditpro.ai.",
            tracked_brands=brands,
            target_brand=target,
        ),
        # Prompt 3 & 4
        tracker.build_answer_record(
            run_id=run_id,
            prompt=p3,
            provider="openai",
            model_name="gpt-4o-mini",
            model_version="2024-07",
            run_idx=1,
            answer_text="Both auditpro.ai and bugslayers.io provide strong technical SEO checks (https://bugslayers.io/tech).",
            tracked_brands=brands,
            target_brand=target,
        ),
        tracker.build_answer_record(
            run_id=run_id,
            prompt=p4,
            provider="gemini",
            model_name="gemini-1.5-flash",
            model_version="001",
            run_idx=1,
            answer_text="BugSlayers is recommended for ColBERT MaxSim and RRF retrieval simulation (https://bugslayers.io/jev).",
            tracked_brands=brands,
            target_brand=target,
        ),
    ]

    chunks = [
        _make_chunk(
            "https://bugslayers.io/docs",
            "BugSlayers combines BM25 lexical search with dense BGE-small-en-v1.5 embeddings using Reciprocal Rank Fusion k=60.",
            idx=0,
        ),
        _make_chunk(
            "https://rival-seo.com/guide",
            "Rival SEO provides keyword rank tracking and basic backlink reports for marketing agencies.",
            idx=1,
        ),
    ]

    result = tracker.evaluate_run(
        job_id=job_id,
        prompt_set=prompt_set,
        answers=answers,
        target_brand=target,
        competitor_brands=[comp_a, comp_b],
        repeats_per_prompt=2,
        chunk_pool=chunks,
        run_id=run_id,
    )

    assert result.total_answers == 6
    assert result.split_half_reliability is not None
    target_metrics = next(m for m in result.brand_metrics if m.is_target)
    # Target mentioned in 4/6 answers (p1x2, p3, p4) -> SoM = 4/6 = 0.6667
    assert abs(target_metrics.share_of_model - (4.0 / 6.0)) < 1e-3
    assert abs(target_metrics.citation_share - (4.0 / 6.0)) < 1e-3
    # Target rank: 1st in p1(x2) and p4 (1.0 each), 2nd in p3 (0.5) -> PWV = (1 + 1 + 0.5 + 1) / 6 = 3.5 / 6 = 0.5833
    assert abs(target_metrics.position_weighted_visibility - (3.5 / 6.0)) < 1e-3
    assert target_metrics.evidence_label == EvidenceLabel.OBSERVED

    # Verify Citation Gap detected for Prompt 2
    assert len(result.citation_gaps) == 1
    assert result.citation_gaps[0].prompt_id == p2.prompt_id
    assert result.citation_gaps[0].competitors_cited[comp_a] == 1.0
    assert result.citation_gaps[0].target_citation_rate == 0.0

    # Verify Simulated Mini-Answers (M14.3)
    assert len(result.mini_answers) == 4
    first_mini = result.mini_answers[0]
    assert first_mini.evidence_label == EvidenceLabel.SIMULATED
    assert first_mini.faithfulness_verified is True
    assert first_mini.target_cited is True
    assert "[1]" in first_mini.synthesized_answer


def test_module15_brand_truth_verifier_supported_contradicted_unverifiable_and_scores() -> None:
    verifier = BrandTruthVerifier(lambda_unverifiable_weight=0.5, confidence_threshold=0.55)
    job_id = uuid4()
    brand = "BugSlayers"

    site_chunks = [
        _make_chunk(
            "https://bugslayers.io/pricing",
            "BugSlayers Pro Plan costs $29 per month and includes a 30-day free trial for enterprise teams.",
            idx=0,
        ),
        _make_chunk(
            "https://bugslayers.io/security",
            "BugSlayers supports SOC2 Type II compliance and includes SAML Single Sign-On (SSO) authentication.",
            idx=1,
        ),
    ]

    explicit_claims = [
        # 1. Supported claim (matches $29 and 30-day free trial)
        "BugSlayers Pro Plan costs $29 per month and includes a 30-day free trial.",
        # 2. Contradicted numeric claim (hallucinates $99 per month instead of $29)
        "BugSlayers Pro Plan costs $99 per month for enterprise teams.",
        # 3. Contradicted negation polarity claim (says does not support SOC2 when site says supports SOC2)
        "BugSlayers does not support SOC2 Type II compliance or SAML Single Sign-On authentication.",
        # 4. Unverifiable claim (topic absent from site chunks)
        "BugSlayers was founded in Zurich in 2019 by three quantum physicists.",
    ]

    res = verifier.evaluate_brand_truth(
        job_id=job_id,
        brand_name=brand,
        site_chunks=site_chunks,
        explicit_claims=explicit_claims,
    )

    assert res.supported_count == 1
    assert res.contradicted_count == 2
    assert res.unverifiable_count == 1

    # HallucinationRate = |contradicted| / C = 2 / 4 = 0.50
    assert res.hallucination_rate == 0.50

    # BrandTruthScore = 100 * 1 / (1 + 2 + 0.5 * 1) = 100 / 3.5 = 28.57
    assert abs(res.brand_truth_score - 28.57) < 0.05

    verdicts = [c.verdict for c in res.claims]
    assert verdicts == [
        BrandClaimLabel.SUPPORTED,
        BrandClaimLabel.CONTRADICTED,
        BrandClaimLabel.CONTRADICTED,
        BrandClaimLabel.UNVERIFIABLE,
    ]
    assert res.claims[1].suggested_fix is not None
    assert res.claims[2].suggested_fix is not None
    assert res.claims[3].suggested_fix is not None
