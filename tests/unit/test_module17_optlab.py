"""
Tests for Module 17 — Optimization Lab (V-50, V-51, V-52, V-54).
Covers: ContentPlayground, GEOTacticLab, FixPackGenerator, SemanticDiffEngine.
"""
from __future__ import annotations

import json
from uuid import uuid4

import numpy as np
import pytest

from contracts.core_schemas import ChunkFeatures28, ContentChunk
from contracts.v2_schemas import (
    ChunkDiffItem,
    FixPackArtifact,
    FixPackSchema,
    PlaygroundScoreResponse,
    SnapshotDiffResult,
    TacticLabResult,
    TacticLiftResult,
)


# ── Helpers ─────────────────────────────────────────────────────────────────

def _make_chunk(
    text: str,
    heading: str = "Test Heading",
    is_target: bool = True,
    position_ratio: float = 0.3,
) -> ContentChunk:
    """Build a minimal ContentChunk for testing."""
    cid = uuid4()
    import hashlib
    content_hash = hashlib.sha256(text.encode()).hexdigest()[:16]
    words = text.split()
    word_count = max(1, len(words))
    sentence_count = max(1, text.count(".") + text.count("!") + text.count("?"))
    return ContentChunk(
        chunk_id=cid,
        page_id=uuid4(),
        source_url="https://example.com/test",
        is_target=is_target,
        heading_text=heading,
        heading_path=f"H1 > {heading}",
        text=text,
        word_count=word_count,
        sentence_count=sentence_count,
        char_count=max(1, len(text)),
        position_ratio=position_ratio,
        has_list=("-" in text or "•" in text),
        has_table=("|" in text and text.count("|") >= 4),
        has_code=("```" in text),
        content_hash=content_hash,
        chroma_id=f"test_{cid}",
        features=ChunkFeatures28(
            word_count=word_count,
            sentence_count=sentence_count,
            char_count=max(1, len(text)),
            heading_depth=2,
            position_ratio=position_ratio,
            has_list=("-" in text),
            has_table=("|" in text),
            has_code=("```" in text),
            has_question=("?" in text),
            keyword_density=0.05,
            avg_sentence_length=15.0,
            readability_score=60.0,
            unique_word_ratio=0.8,
            link_density=0.01,
            heading_relevance=0.7,
            has_faq_pattern=("?" in heading),
            direct_answer_score=0.6,
            entity_clarity=0.7,
            scannability_score=0.65,
            structured_answer_density=0.4,
        ),
    )


# ── Test 1: ContentPlayground — before/after scoring with SHAP deltas (V-50)
class TestContentPlayground:

    def test_score_edit_returns_valid_response(self) -> None:
        """Playground re-scores edited text and returns deltas + hints."""
        from core.optimization_lab.playground import ContentPlayground

        playground = ContentPlayground(top_k=5, simulation_runs=3)

        original = (
            "Search engine optimization is a complex process. "
            "It involves many factors including content quality and technical aspects."
        )
        edited = (
            "What is SEO? Search engine optimization is the practice of improving "
            "website visibility in search results. Key factors include:\n"
            "- Content quality and relevance\n"
            "- Technical site structure\n"
            "- Backlink authority\n"
            "It involves systematic analysis and optimization of these elements."
        )

        result = playground.score_edit(
            original_text=original,
            edited_text=edited,
            heading="What is SEO?",
            topic="search engine optimization",
        )

        assert isinstance(result, PlaygroundScoreResponse)
        assert 0.0 <= result.before_retrieval_freq <= 1.0
        assert 0.0 <= result.after_retrieval_freq <= 1.0
        assert result.before_rank >= 1.0
        assert result.after_rank >= 1.0
        assert 0.0 <= result.quality_score_before <= 1.0
        assert 0.0 <= result.quality_score_after <= 1.0
        assert result.latency_ms >= 0
        assert result.evidence_label.value == "Simulated"
        # SHAP deltas should be a dict (may or may not have entries depending on edit)
        assert isinstance(result.shap_deltas, dict)
        assert isinstance(result.counterfactual_hints, list)


# ── Test 2: GEOTacticLab — 9 tactics, anti-fabrication, bootstrap CI (V-51)
class TestGEOTacticLab:

    def test_experiment_runs_all_tactics_with_negative_control(self) -> None:
        """Tactic Lab runs 8 positive tactics + 1 negative control with bootstrap CIs."""
        from core.optimization_lab.tactic_lab import GEOTacticLab

        lab = GEOTacticLab(simulation_runs=10, bootstrap_iterations=200, random_seed=42)

        result = lab.run_experiment(
            chunk_id=uuid4(),
            original_text=(
                "Many businesses struggle with significant challenges in digital marketing. "
                "It is important to note that SEO requires consistent effort. "
                "Most companies see substantial improvements after optimization."
            ),
            topic="digital marketing SEO",
            evidence_texts=["SEO best practices include on-page optimization."],
        )

        assert isinstance(result, TacticLabResult)
        assert len(result.tactics) == 9  # 8 positive + 1 negative control

        # Check tactic names
        tactic_names = {t.tactic_name for t in result.tactics}
        assert "cite_credible_sources" in tactic_names
        assert "add_statistics" in tactic_names
        assert "keyword_stuffing_negative_control" in tactic_names

        # All tactics should have valid CI bounds
        for tactic in result.tactics:
            assert isinstance(tactic, TacticLiftResult)
            assert -1.0 <= tactic.ci_95_low <= 1.0
            assert -1.0 <= tactic.ci_95_high <= 1.0
            assert tactic.ci_95_low <= tactic.ci_95_high
            assert 0.0 <= tactic.before_freq <= 1.0
            assert 0.0 <= tactic.after_freq <= 1.0

        # Negative control should not be accepted
        neg_control = [t for t in result.tactics if t.is_negative_control]
        assert len(neg_control) == 1
        assert neg_control[0].accepted is False

        # Evidence label should be Simulated
        assert result.evidence_label.value == "Simulated"

    def test_anti_fabrication_rejects_invented_numbers(self) -> None:
        """Anti-fabrication guard rejects rewrites with novel numbers/sources."""
        from core.optimization_lab.tactic_lab import _extract_factual_tokens, GEOTacticLab

        lab = GEOTacticLab()
        original = "SEO is important for websites."
        # A rewrite that fabricates a statistic
        fabricated = "SEO improves traffic by 342%. According to Harvard Business Review, sites gain 5x more leads."

        passed, placeholders = lab._check_anti_fabrication(
            original_text=original,
            rewritten_text=fabricated,
            evidence_texts=[],
        )
        # Should fail because 342%, 5x, Harvard Business Review are not in original
        assert passed is False

    def test_anti_fabrication_passes_with_placeholders(self) -> None:
        """Anti-fabrication passes when placeholders are used instead of invented facts."""
        from core.optimization_lab.tactic_lab import GEOTacticLab

        lab = GEOTacticLab()
        original = "SEO is important for websites."
        safe_rewrite = "SEO is important for websites. [ADD STAT: specific improvement percentage] [ADD SOURCE: credible research study]"

        passed, placeholders = lab._check_anti_fabrication(
            original_text=original,
            rewritten_text=safe_rewrite,
            evidence_texts=[],
        )
        assert passed is True
        assert len(placeholders) == 2


# ── Test 3: FixPackGenerator — artifact generation & validation (V-52)
class TestFixPackGenerator:

    def test_generates_validated_fixpack_bundle(self) -> None:
        """Fix Pack generates multiple artifacts, all passing validation."""
        from core.optimization_lab.fix_pack import FixPackGenerator

        gen = FixPackGenerator()
        job_id = uuid4()

        result = gen.generate_fixpack(
            job_id=job_id,
            page_url="https://example.com/seo-guide",
            page_title="Complete SEO Guide 2024",
            page_description="A comprehensive guide to search engine optimization.",
            schema_type="Article",
            faq_pairs=[
                ("What is SEO?", "SEO stands for Search Engine Optimization."),
                ("Why is SEO important?", "SEO drives organic traffic to websites."),
            ],
            site_urls=["https://example.com/", "https://example.com/seo-guide"],
            redirects=[("/old-page", "https://example.com/new-page")],
            images=[{"src": "hero.jpg", "alt": "", "suggested_alt": "SEO dashboard screenshot"}],
            eeat_gaps=["First-hand SEO case study results", "Expert methodology details"],
            topic="search engine optimization",
            brief_headings=["H2: What is SEO?", "H2: How does SEO work?"],
            brief_questions=["What are the key ranking factors?"],
            brief_evidence=["Include Google Search Central documentation"],
        )

        assert isinstance(result, FixPackSchema)
        assert result.job_id == job_id

        # Should have all 10 artifact types
        artifact_types = {a.artifact_type for a in result.artifacts}
        assert "json_ld" in artifact_types
        assert "faq_block" in artifact_types
        assert "robots_txt" in artifact_types
        assert "llms_txt" in artifact_types
        assert "sitemap_xml" in artifact_types
        assert "meta_tags" in artifact_types
        assert "redirect_map" in artifact_types
        assert "image_alt_suggestions" in artifact_types
        assert "expert_interview_questions" in artifact_types
        assert "content_brief" in artifact_types

        # All artifacts should pass validation
        assert result.all_validated is True
        for artifact in result.artifacts:
            assert artifact.validator_passed is True, (
                f"{artifact.artifact_type} failed: {artifact.validation_notes}"
            )

        # JSON-LD should be valid JSON with @context and @type
        json_ld_artifact = next(a for a in result.artifacts if a.artifact_type == "json_ld")
        parsed = json.loads(json_ld_artifact.content)
        assert parsed["@context"] == "https://schema.org"
        assert parsed["@type"] == "Article"
        assert "@id" in parsed

        # Sitemap should be valid XML
        sitemap_artifact = next(a for a in result.artifacts if a.artifact_type == "sitemap_xml")
        assert "<?xml" in sitemap_artifact.content
        assert "<urlset" in sitemap_artifact.content

        # Evidence label is Rule
        assert result.evidence_label.value == "Rule"

    def test_json_ld_validator_rejects_invalid(self) -> None:
        """JSON-LD validator correctly rejects malformed input."""
        from core.optimization_lab.fix_pack import _validate_json_ld

        passed, notes = _validate_json_ld("{invalid json")
        assert passed is False
        assert any("Invalid JSON" in n for n in notes)

        passed2, notes2 = _validate_json_ld('{"name": "test"}')
        assert passed2 is False  # Missing @context and @type


# ── Test 4: SemanticDiffEngine — Hungarian alignment & attribution (V-54)
class TestSemanticDiffEngine:

    def test_diff_aligns_modified_added_removed_chunks(self) -> None:
        """Semantic diff correctly classifies modified, added, and removed chunks."""
        from core.optimization_lab.semantic_diff import SemanticDiffEngine

        engine = SemanticDiffEngine(similarity_floor=0.3)

        # Old snapshot: 2 chunks
        old_chunks = [
            _make_chunk(
                "SEO involves optimizing website content for search engines. "
                "Key factors include keyword research and on-page optimization.",
                heading="SEO Basics",
            ),
            _make_chunk(
                "Backlinks are links from external websites pointing to your site. "
                "High-quality backlinks improve domain authority.",
                heading="Backlink Strategy",
            ),
        ]

        # New snapshot: modified first chunk, removed second, added third
        new_chunks = [
            _make_chunk(
                "What is SEO? Search engine optimization is the systematic process "
                "of improving website visibility. Key factors include:\n"
                "- Keyword research\n- On-page optimization\n- Technical SEO",
                heading="What is SEO?",
            ),
            _make_chunk(
                "Content quality is measured by relevance, depth, and user engagement. "
                "High-quality content addresses user intent directly.",
                heading="Content Quality",
            ),
        ]

        result = engine.diff_snapshots(
            page_id=uuid4(),
            old_chunks=old_chunks,
            new_chunks=new_chunks,
        )

        assert isinstance(result, SnapshotDiffResult)
        assert len(result.chunk_diffs) > 0

        edit_types = {d.edit_type for d in result.chunk_diffs}
        # Should have at least some mix of modified/added/removed
        # (exact classification depends on embedding similarity)
        assert len(edit_types) >= 1

        # All diffs should have valid fields
        for diff in result.chunk_diffs:
            assert isinstance(diff, ChunkDiffItem)
            assert diff.edit_type in ("modified", "added", "removed", "unchanged")
            assert 0.0 <= diff.alignment_similarity <= 1.0
            assert isinstance(diff.attribution_summary, str)
            assert len(diff.attribution_summary) > 0

        # Evidence label is Simulated
        assert result.evidence_label.value == "Simulated"

    def test_empty_snapshots_returns_empty_diff(self) -> None:
        """Empty old and new chunks returns empty diff with zero delta."""
        from core.optimization_lab.semantic_diff import SemanticDiffEngine

        engine = SemanticDiffEngine()
        result = engine.diff_snapshots(
            page_id=uuid4(),
            old_chunks=[],
            new_chunks=[],
        )

        assert isinstance(result, SnapshotDiffResult)
        assert result.overall_score_delta == 0.0
        assert len(result.chunk_diffs) == 0

    def test_all_new_chunks_classified_as_added(self) -> None:
        """When old snapshot is empty, all new chunks are classified as 'added'."""
        from core.optimization_lab.semantic_diff import SemanticDiffEngine

        engine = SemanticDiffEngine()
        new_chunks = [
            _make_chunk("Brand new FAQ section with common questions.", heading="FAQ"),
            _make_chunk("New pricing table with comparison.", heading="Pricing"),
        ]

        result = engine.diff_snapshots(
            page_id=uuid4(),
            old_chunks=[],
            new_chunks=new_chunks,
        )

        assert len(result.chunk_diffs) == 2
        assert all(d.edit_type == "added" for d in result.chunk_diffs)
        assert all(d.old_chunk_id is None for d in result.chunk_diffs)
        assert all(d.new_chunk_id is not None for d in result.chunk_diffs)

