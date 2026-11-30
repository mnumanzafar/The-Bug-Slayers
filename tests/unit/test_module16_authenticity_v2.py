"""
Unit tests for Phase 18 — Module 16: Content Authenticity v2
(V-04 signals/band/calibration, V-05 Generic Content Score, V-06 site distribution,
V-53 expert questions, V-55 Information Gain, V-56 entity graph).
Labelled rows used for calibration below are synthetic test fixtures, not benchmark results.
"""
from __future__ import annotations

from typing import List
from uuid import uuid4

import numpy as np
import pytest

from contracts.common import AILikenessBand
from contracts.core_schemas import ChunkFeatures28, ContentChunk
from contracts.v2_schemas import AILikenessSignals
from core.authenticity_v2 import (
    AILikenessCalibrator,
    AuthenticityV2Auditor,
    build_entity_graph,
    classify_ai_likeness_band,
    compute_generic_content_score,
    compute_section_information_gains,
    evaluate_scores,
    generate_expert_interview_questions,
    select_preferred_model,
)
from core.authenticity_v2.signals_and_scoring import (
    band_from_probability,
    compute_s2_burstiness_low_variance,
    compute_s4_stock_phrase_density,
    compute_s5_template_skeleton_similarity,
    compute_s6_first_hand_evidence_absence,
)
from core.embedder import DeterministicSemanticEmbedder

SLOP_TEXT = (
    "In today's fast-paced digital landscape, businesses must delve into new strategies every day. "
    "This platform is a testament to innovation and a beacon of progress for every team. "
    "It helps teams unlock the full potential of their content across every channel. "
    "It is important to note that this tool will seamlessly integrate with existing workflows. "
    "This approach is a game-changer and a paradigm shift for modern marketing teams. "
    "Moreover, in the realm of search, it will revolutionize the way brands are found online."
)

HUMAN_TEXT = (
    "We tested hybrid retrieval on 412 pages in March 2024. "
    "Recall rose. "
    "Our team measured BM25 alone at 0.61 Recall@5, while RRF with k=60 reached 0.74 on the same queries, "
    "which surprised us because the dense model had been underperforming on Urdu pages for weeks. "
    "In our benchmark, latency stayed under 180 ms. "
    "One failure stood out: product pages with tables lost structure after boilerplate removal, "
    "so we rewrote the cleaner and re-ran the full crawl over a weekend."
)


def _make_chunk(text: str, url: str = "https://target.example.com/guide", idx: int = 0, heading: str = "") -> ContentChunk:
    wc = max(1, len(text.split()))
    sc = max(1, text.count("."))
    cc = max(1, len(text))
    return ContentChunk(
        page_id=uuid4(),
        text=text,
        heading_text=heading or f"Section {idx}",
        heading_depth=2,
        heading_path=f"Guide > {heading or f'Section {idx}'}",
        word_count=wc,
        sentence_count=sc,
        char_count=cc,
        position_ratio=0.2,
        content_hash=f"hash_{idx}_{wc}",
        chroma_id=f"chroma_{idx}",
        source_url=url,
        features=ChunkFeatures28(
            word_count=wc, sentence_count=sc, char_count=cc, heading_depth=2, position_ratio=0.2
        ),
    )


def _signals(values: List[float]) -> AILikenessSignals:
    return AILikenessSignals(
        s1_predictability_perplexity=values[0],
        s2_burstiness_low_variance=values[1],
        s3_low_lexical_diversity=values[2],
        s4_stock_phrase_density=values[3],
        s5_template_skeleton_similarity=values[4],
        s6_first_hand_evidence_absence=values[5],
        s7_low_information_gain=values[6],
    )


def test_signals_band_routing_inconclusive_and_generic_score_formula() -> None:
    s4_slop, slop_sents = compute_s4_stock_phrase_density(SLOP_TEXT)
    s4_human, human_sents = compute_s4_stock_phrase_density(HUMAN_TEXT)
    assert s4_slop == 1.0 and len(slop_sents) >= 3
    assert s4_human == 0.0 and human_sents == []

    assert compute_s2_burstiness_low_variance(SLOP_TEXT)[0] > compute_s2_burstiness_low_variance(HUMAN_TEXT)[0]
    assert compute_s6_first_hand_evidence_absence(HUMAN_TEXT, has_named_author=True) < 0.35
    assert compute_s6_first_hand_evidence_absence(SLOP_TEXT) == 1.0

    skeleton = ["h1:Guide", "h2:What is it", "h2:Pricing", "h2:FAQ"]
    assert compute_s5_template_skeleton_similarity(skeleton, [skeleton, skeleton]) == 1.0
    assert compute_s5_template_skeleton_similarity(skeleton, None) == 0.0

    # Band thresholds: Low < 0.30 <= Medium <= 0.60 < High
    assert band_from_probability(0.29) == AILikenessBand.LOW
    assert band_from_probability(0.30) == AILikenessBand.MEDIUM
    assert band_from_probability(0.60) == AILikenessBand.MEDIUM
    assert band_from_probability(0.61) == AILikenessBand.HIGH

    sig = _signals([0.5] * 7)
    assert classify_ai_likeness_band(sig, word_count=59)[0] == AILikenessBand.INCONCLUSIVE
    assert classify_ai_likeness_band(sig, word_count=500, language_supported=False)[0] == AILikenessBand.INCONCLUSIVE
    band, prob = classify_ai_likeness_band(sig, word_count=500, probability_fn=lambda _s: 0.85)
    assert band == AILikenessBand.HIGH and prob == 0.85

    # Generic = 100 * [0.5*(1 - 0.4) + 0.3*0.5 + 0.2*1.0] = 65.0
    assert compute_generic_content_score(0.4, 0.5, 1.0) == 65.0
    assert compute_generic_content_score(1.0, 0.0, 0.0) == 0.0
    assert compute_generic_content_score(0.0, 1.0, 1.0) == 100.0


def test_information_gain_vs_reference_corpus_and_unique_facts() -> None:
    embedder = DeterministicSemanticEmbedder()
    shared = "Reciprocal Rank Fusion combines BM25 lexical scores with dense embedding scores for hybrid retrieval."
    novel = "We measured 412 pages in 2024 and saw Recall@5 climb to 74% after adding Urdu normalisation."
    target = [_make_chunk(shared, idx=0, heading="RRF Basics"), _make_chunk(novel, idx=1, heading="Our Benchmark")]
    competitors = [_make_chunk(shared, url="https://rival.example.com/rrf", idx=2)]

    gains, mean_ig, unique_total = compute_section_information_gains(target, competitors, embedder=embedder)
    by_heading = {g.heading: g for g in gains}
    # IG(c) = 1 - max cos: an identical chunk has (near) zero information gain
    assert by_heading["RRF Basics"].information_gain < 0.01
    assert by_heading["RRF Basics"].unique_facts_count == 0
    assert by_heading["Our Benchmark"].information_gain > 0.5
    assert by_heading["Our Benchmark"].unique_facts_count >= 2
    assert unique_total == by_heading["Our Benchmark"].unique_facts_count
    assert abs(mean_ig - (gains[0].information_gain + gains[1].information_gain) / 2) < 1e-3

    empty_gains, empty_mean, empty_unique = compute_section_information_gains([], competitors, embedder=embedder)
    assert empty_gains == [] and empty_mean == 0.5 and empty_unique == 0


def test_calibrator_auroc_subgroup_fpr_model_selection_and_failures() -> None:
    rng = np.random.default_rng(7)
    rows: List[AILikenessSignals] = []
    labels: List[int] = []
    groups: List[str] = []
    for i in range(90):
        is_llm = i % 2
        center = 0.75 if is_llm else 0.25
        rows.append(_signals(list(np.clip(rng.normal(center, 0.08, 7), 0.0, 1.0))))
        labels.append(is_llm)
        groups.append(["native_en", "non_native_en", "urdu"][i % 3])

    calibrator = AILikenessCalibrator().fit(rows[:60], labels[:60])
    report = calibrator.evaluate(rows[60:], labels[60:], groups[60:])
    assert report.auroc > 0.95
    assert 0.0 <= report.ece <= 1.0
    assert set(report.human_fpr_by_subgroup) == {"native_en", "non_native_en", "urdu"}
    assert 0.0 <= calibrator.predict_proba(rows[0]) <= 1.0

    # A biased external scorer that flags non-native English human text as AI
    biased = [
        0.9 if (lbl == 0 and grp == "non_native_en") else (0.9 if lbl == 1 else 0.1)
        for lbl, grp in zip(labels[60:], groups[60:])
    ]
    biased_report = evaluate_scores("distilbert_head", biased, labels[60:], groups[60:])
    assert biased_report.human_fpr_by_subgroup["non_native_en"] == 1.0
    assert select_preferred_model([biased_report, report]).model_name == "signal_logistic_isotonic"

    with pytest.raises(ValueError):
        AILikenessCalibrator().fit(rows[:10], [0] * 10)
    with pytest.raises(RuntimeError):
        AILikenessCalibrator().predict_proba(rows[0])
    with pytest.raises(ValueError):
        evaluate_scores("bad", [0.5], [0, 1], ["en", "en"])
    with pytest.raises(ValueError):
        select_preferred_model([])


def test_entity_graph_gaps_schema_links_and_expert_questions() -> None:
    target_text = (
        "BugSlayers is an open audit platform for generative search. "
        "BugSlayers uses ColBERT scoring alongside Reciprocal Rank Fusion."
    )
    competitor_text = (
        "ColBERT is a late-interaction retrieval model. "
        "HyDE refers to hypothetical document embeddings generated before retrieval."
    )
    jsonld = [
        {"@type": "Organization", "@id": "https://bugslayers.io/#org", "name": "BugSlayers"},
        {
            "@type": "Article",
            "@id": "https://bugslayers.io/guide#article",
            "headline": "Hybrid Retrieval Guide",
            "publisher": {"@id": "https://bugslayers.io/#org"},
        },
    ]
    nodes, edges, gaps = build_entity_graph(target_text, [competitor_text], target_jsonld=jsonld)
    by_id = {n.entity_id: n for n in nodes}

    assert by_id["bugslayers"].defined_on_target is True
    assert by_id["bugslayers"].schema_id_linked is True
    assert by_id["colbert"].defined_on_target is False
    assert by_id["colbert"].defined_by_competitors is True
    assert gaps == ["ColBERT", "HyDE"]
    assert any(
        e.source_entity_id == "hybrid-retrieval-guide" and e.target_entity_id == "bugslayers" and e.relation == "schema:publisher"
        for e in edges
    )
    assert any(e.relation == "co_occurs_in_sentence" for e in edges)

    questions = generate_expert_interview_questions(
        topic="hybrid retrieval",
        s6_first_hand_absence=0.8,
        mean_information_gain=0.2,
        section_gains=[],
        entity_gaps=gaps,
    )
    assert any("real project" in q for q in questions)
    assert any("'ColBERT'" in q for q in questions)
    assert len(questions) <= 10

    assert generate_expert_interview_questions("hybrid retrieval", 0.1, 0.8, [], []) == []


def test_auditor_end_to_end_with_calibrator_and_site_distribution() -> None:
    rng = np.random.default_rng(11)
    rows = [_signals(list(np.clip(rng.normal(0.75 if i % 2 else 0.25, 0.08, 7), 0.0, 1.0))) for i in range(40)]
    labels = [i % 2 for i in range(40)]
    groups = ["native_en", "urdu"] * 20
    calibrator = AILikenessCalibrator().fit(rows[:30], labels[:30])
    report = calibrator.evaluate(rows[30:], labels[30:], groups[30:])

    auditor = AuthenticityV2Auditor(embedder=DeterministicSemanticEmbedder(), calibrator=calibrator)
    skeleton = ["h1:Guide", "h2:Overview", "h2:Benefits", "h2:FAQ"]
    competitors = [_make_chunk("Rival platform overview of hybrid retrieval tools.", url="https://rival.example.com", idx=9)]

    slop = auditor.audit_page(
        job_id=uuid4(),
        page_id=uuid4(),
        topic="AI SEO",
        target_chunks=[_make_chunk(SLOP_TEXT, idx=0)],
        competitor_chunks=competitors,
        target_skeleton=skeleton,
        other_site_skeletons=[skeleton],
    )
    human = auditor.audit_page(
        job_id=uuid4(),
        page_id=uuid4(),
        topic="AI SEO",
        target_chunks=[_make_chunk(HUMAN_TEXT, idx=1)],
        competitor_chunks=competitors,
        has_named_author=True,
        has_original_media=True,
    )
    short = auditor.audit_page(
        job_id=uuid4(),
        page_id=uuid4(),
        topic="AI SEO",
        target_chunks=[_make_chunk("Too short to judge.", idx=2)],
        competitor_chunks=competitors,
    )

    assert short.ai_likeness_band == AILikenessBand.INCONCLUSIVE
    assert slop.ai_likeness_band != AILikenessBand.INCONCLUSIVE
    assert slop.calibrated_confidence >= human.calibrated_confidence
    assert slop.published_human_fpr_overall == report.human_fpr_overall
    assert slop.published_human_fpr_subgroups == report.human_fpr_by_subgroup
    assert slop.evidence_sentences and len(slop.evidence_sentences) <= 5
    assert slop.generic_content_score > human.generic_content_score
    expected = compute_generic_content_score(
        slop.information_gain_mean, slop.signals.s4_stock_phrase_density, slop.signals.s6_first_hand_evidence_absence
    )
    assert slop.generic_content_score == expected
    assert slop.expert_interview_questions

    dist = AuthenticityV2Auditor.site_distribution([slop, human, short])
    assert dist.pages_total == 3
    assert sum(dist.band_counts.values()) == 3
    assert dist.band_counts[AILikenessBand.INCONCLUSIVE.value] == 1
    assert dist.template_similar_page_ids == [slop.page_id]
    assert abs(dist.template_similar_share - 1 / 3) < 1e-3

    empty = AuthenticityV2Auditor.site_distribution([])
    assert empty.pages_total == 0 and empty.template_similar_share == 0.0

