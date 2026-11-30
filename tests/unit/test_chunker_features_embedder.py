"""
Phase 4 Unit Tests: Module 0 (Part B) — Heading-Aware Chunker, 28 Feature Extractor,
ChunkValidator, and BGEEmbedder (with Layer 2 SHA-256 Cache & JEV 4-Pillar Integration).
"""
from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import numpy as np
import pytest

from contracts.core_schemas import PageData
from core.chunker import (
    ChunkValidationError,
    ChunkValidator,
    HeadingAwareChunker,
    extract_chunk_features_1_to_20,
    populate_retrieval_and_jev_features,
)
from core.embedder import BGEEmbedder
from core.persistence.cache import EmbeddingContentCache
from core.retrieval.interfaces import EmbeddingModelProtocol, score_query_against_chunk_jev
from core.retrieval.jev_engine import JointEmbeddingEngine


def test_heading_aware_chunker_hierarchy_and_sliding_window() -> None:
    """Verify H1->H2->H3 breadcrumb paths, structural flags, and sliding-window word overlap."""
    with pytest.raises(ValueError):
        HeadingAwareChunker(chunk_size=10, chunk_overlap=5)
    with pytest.raises(ValueError):
        HeadingAwareChunker(chunk_size=100, chunk_overlap=100)

    long_paragraph_sentences = [
        f"Sentence number {i} explains how Generative Engine Optimization improves citation visibility in large language models and enterprise RAG systems."
        for i in range(1, 10)
    ]
    long_section_html = " ".join(long_paragraph_sentences)

    html = f"""<!DOCTYPE html>
    <html>
    <body>
      <main>
        <h1>Enterprise GEO &amp; AEO Playbook</h1>
        <p>Generative Engine Optimization (GEO) is defined as the practice of optimizing web content for AI answer engines, increasing citation share by 40% across RAG pipelines.</p>
        <h2>What is Answer Engine Optimization?</h2>
        <p>Answer Engine Optimization (AEO) refers to structuring direct answers in the first 50 words (BLUF) so AI assistants extract accurate definitions.</p>
        <ul>
          <li>Place a 40-word direct definition immediately under every question heading.</li>
          <li>Use FAQPage and HowTo JSON-LD structured data with @id identifiers.</li>
        </ul>
        <h3>Technical Comparison Table</h3>
        <table>
          <tr><th>Layer</th><th>Primary Goal</th></tr>
          <tr><td>SEO</td><td>SERP Rank</td></tr>
          <tr><td>GEO</td><td>LLM Citation Frequency</td></tr>
        </table>
        <h3>Implementation Code</h3>
        <pre><code>{{"@context": "https://schema.org", "@type": "FAQPage"}}</code></pre>
        <h2>Deep Dive Architecture</h2>
        <p>{long_section_html}</p>
      </main>
    </body>
    </html>
    """

    page = PageData(
        page_id=uuid4(),
        url="https://example.com/playbook",
        final_url="https://example.com/playbook",
        status_code=200,
        html_raw=html,
        title="Enterprise GEO & AEO Playbook",
        h1_tags=["Enterprise GEO & AEO Playbook"],
    )

    chunker = HeadingAwareChunker(chunk_size=75, chunk_overlap=20, min_words=5)
    chunks = chunker.chunk_page(page, topic="Generative Engine Optimization AEO")

    assert len(chunks) >= 5
    # Verify normalized position_ratio runs from 0.0 to 1.0
    assert chunks[0].position_ratio == pytest.approx(0.0)
    assert chunks[-1].position_ratio == pytest.approx(1.0)

    # Check H2 question section
    aeo_chunks = [c for c in chunks if "What is Answer Engine Optimization?" in c.heading_text]
    assert len(aeo_chunks) == 1
    aeo_chunk = aeo_chunks[0]
    assert aeo_chunk.heading_depth == 2
    assert aeo_chunk.heading_path == (
        "H1: Enterprise GEO & AEO Playbook > H2: What is Answer Engine Optimization?"
    )
    assert aeo_chunk.has_list is True
    assert aeo_chunk.has_question is True
    assert aeo_chunk.features.has_faq_pattern is True

    # Check H3 table section
    table_chunks = [c for c in chunks if "Technical Comparison Table" in c.heading_text]
    assert len(table_chunks) == 1
    assert table_chunks[0].has_table is True
    assert table_chunks[0].heading_depth == 3
    assert "H3: Technical Comparison Table" in table_chunks[0].heading_path

    # Check H3 code section
    code_chunks = [c for c in chunks if "Implementation Code" in c.heading_text]
    assert len(code_chunks) == 1
    assert code_chunks[0].has_code is True

    # Check long section was split into overlapping windows
    deep_dive_chunks = [c for c in chunks if c.heading_text == "Deep Dive Architecture"]
    assert len(deep_dive_chunks) >= 2
    first_words = set(deep_dive_chunks[0].text.split())
    second_words = set(deep_dive_chunks[1].text.split())
    assert len(first_words & second_words) >= 5


def test_all_28_features_extraction_and_aeo_aio_sxo_formulas() -> None:
    """Verify all 28 features and confirm strong BLUF/structured chunks outscore vague walls of text."""
    strong_text = (
        "Generative Engine Optimization (GEO) is defined as an AI visibility methodology that "
        "increases brand citation share by 38% across ChatGPT and Perplexity.\n"
        "- Place direct answers in the first 50 words.\n"
        "- Include verifiable statistics and peer-reviewed citations."
    )
    weak_text = (
        "It is something that many people talk about today when they look at websites and things "
        "online because they want to see how it works in practice when they do stuff with pages "
        "and other general items that might be useful later on if they decide to try it out."
    )

    strong_feat = extract_chunk_features_1_to_20(
        chunk_text=strong_text,
        heading_text="What is Generative Engine Optimization?",
        heading_depth=2,
        heading_path="H1: Guide > H2: What is Generative Engine Optimization?",
        position_ratio=0.1,
        has_list=True,
        has_table=False,
        has_code=False,
        link_count=1,
        topic="Generative Engine Optimization",
    )
    weak_feat = extract_chunk_features_1_to_20(
        chunk_text=weak_text,
        heading_text="Notes",
        heading_depth=0,
        heading_path="",
        position_ratio=0.8,
        has_list=False,
        has_table=False,
        has_code=False,
        link_count=0,
        topic="Generative Engine Optimization",
    )

    assert strong_feat.has_faq_pattern is True
    assert strong_feat.direct_answer_score > weak_feat.direct_answer_score
    assert strong_feat.entity_clarity > weak_feat.entity_clarity
    assert strong_feat.scannability_score > weak_feat.scannability_score
    assert strong_feat.structured_answer_density > weak_feat.structured_answer_density
    assert strong_feat.heading_relevance > weak_feat.heading_relevance

    # Populate Features 21–28
    updated = populate_retrieval_and_jev_features(
        strong_feat,
        bm25_score=4.25,
        dense_similarity=0.86,
        hybrid_rrf_score=0.79,
        retrieval_frequency=0.90,
        avg_rank=1.4,
        rank_consistency=0.49,
        jev_colbert_maxsim=0.88,
        jev_context_drift=0.11,
    )
    dumped = updated.model_dump()
    assert len(dumped) == 28
    assert updated.retrieval_frequency == pytest.approx(0.90)
    assert updated.jev_colbert_maxsim == pytest.approx(0.88)
    assert updated.jev_context_drift == pytest.approx(0.11)


def test_chunk_validator_deduplication_and_bounds() -> None:
    """Verify ChunkValidator deduplicates identical content_hash chunks and filters tiny fragments."""
    page = PageData(
        page_id=uuid4(),
        url="https://example.com/dup",
        final_url="https://example.com/dup",
        status_code=200,
        clean_text=(
            "# Overview\n"
            "Generative Engine Optimization improves citation accuracy in RAG retrieval pipelines.\n"
            "# Overview\n"
            "Generative Engine Optimization improves citation accuracy in RAG retrieval pipelines.\n"
            "# Tiny\n"
            "Hi."
        ),
    )
    chunker = HeadingAwareChunker(min_words=5)
    chunks = chunker.chunk_page(page, topic="GEO")
    # Duplicate section and 1-word "Hi." section should be filtered out, leaving 1 clean chunk
    assert len(chunks) == 1
    assert chunks[0].word_count >= 8

    validator = ChunkValidator(min_words=5)
    bad_chunk = chunks[0].model_copy(update={"text": ""})
    with pytest.raises(ChunkValidationError):
        validator.validate_chunk(bad_chunk)


def test_bge_embedder_layer2_cache_90_percent_reuse_and_jev_integration(
    tmp_path: Path,
) -> None:
    """
    Verify BGEEmbedder:
      1. Satisfies EmbeddingModelProtocol and produces 384-d L2-normalized vectors
      2. Re-auditing 10 chunks where 9 are unchanged hits Layer 2 cache 9 times and computes only 1
      3. Integrates with JointEmbeddingEngine (4 Pillars + visual_ocr chunk + Features 27 & 28)
      4. Switches cleanly to multilingual model for Urdu ('ur')
    """
    emb_cache = EmbeddingContentCache(cache_dir=str(tmp_path / "cache"))
    embedder = BGEEmbedder(embedding_cache=emb_cache, dimension=384)
    assert isinstance(embedder, EmbeddingModelProtocol)

    # Semantic/lexical similarity sanity check
    v_seo_1 = embedder.encode("Technical SEO robots.txt and XML sitemap optimization")
    v_seo_2 = embedder.encode("Optimizing XML sitemap and robots.txt for technical SEO")
    v_unrelated = embedder.encode("Baking chocolate sourdough bread in a Dutch oven")
    assert v_seo_1.shape == (384,)
    assert float(np.linalg.norm(v_seo_1)) == pytest.approx(1.0, abs=1e-5)
    assert float(np.dot(v_seo_1, v_seo_2)) > float(np.dot(v_seo_1, v_unrelated))

    # Test 90% unchanged chunk cache reuse (architecture.md §9.1)
    page_id = uuid4()
    initial_texts = [
        f"Chunk {i} describes enterprise RAG citation scoring and semantic chunking best practices."
        for i in range(10)
    ]
    embedder_run1 = BGEEmbedder(embedding_cache=emb_cache, dimension=384)
    mat1 = embedder_run1.encode(initial_texts)
    assert mat1.shape == (10, 384)
    assert embedder_run1.cached_hits == 0
    assert embedder_run1.computed_misses == 10

    # Modify only 1 out of 10 chunks (90% unchanged)
    modified_texts = list(initial_texts)
    modified_texts[9] = "Updated chunk 9 with new FAQPage JSON-LD schema examples and benchmarks."
    embedder_run2 = BGEEmbedder(embedding_cache=emb_cache, dimension=384)
    mat2 = embedder_run2.encode(modified_texts)
    assert mat2.shape == (10, 384)
    assert embedder_run2.cached_hits == 9
    assert embedder_run2.computed_misses == 1
    assert np.allclose(mat1[:9], mat2[:9], atol=1e-6)

    # Test JEV 4-Pillar + visual_ocr chunk embedding
    visual_chunk = HeadingAwareChunker.create_visual_ocr_chunk(
        page_id=page_id,
        source_url="https://example.com/guide",
        image_src="https://example.com/assets/jev-architecture.webp",
        alt_text="JEV 4-Pillar Architecture Diagram",
        ocr_text="Pillar 1 Contextual Fusion. Pillar 2 Tri-Modal ColBERT MaxSim. Pillar 3 Cross-Modal OCR.",
        heading_path="H1: Guide > H2: Architecture",
        topic="JEV RAG Architecture",
    )
    assert visual_chunk.modality == "visual_ocr"

    dense_mat, jev_map = embedder_run2.embed_chunks(
        [visual_chunk],
        enable_jev=True,
        anchor_questions_by_chunk={
            str(visual_chunk.chunk_id): ["How does JEV Tri-Modal ColBERT MaxSim work?"]
        },
    )
    assert dense_mat.shape == (1, 384)
    cid = str(visual_chunk.chunk_id)
    assert cid in jev_map
    assert 0.0 <= visual_chunk.features.jev_context_drift <= 1.0

    # Score query against visual_chunk via JEV engine
    jev_engine = JointEmbeddingEngine(embedding_model=embedder_run2)
    q_jev = jev_engine.encode_query_jev(
        query_id="q1",
        query_text="How does JEV Tri-Modal ColBERT MaxSim work?",
    )
    score_res = score_query_against_chunk_jev(
        engine=jev_engine,
        query_jev=q_jev,
        chunk=visual_chunk,
        chunk_jev=jev_map[cid],
    )
    assert 0.0 <= score_res.jev_total_score <= 1.0
    assert visual_chunk.features.jev_colbert_maxsim > 0.0
    assert "MaxSim" in score_res.best_matching_span or "Pillar" in score_res.best_matching_span

    # Test multilingual model switch for Urdu (Module 20 V-45)
    switched = embedder_run2.switch_language_model("ur")
    assert "multilingual" in switched.lower()
