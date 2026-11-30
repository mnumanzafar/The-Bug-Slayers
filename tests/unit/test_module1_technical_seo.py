"""
Unit tests for Phase 5 — Module 1 (B-01): Technical SEO, AEO & GEO Readiness Engine.
Covers:
  - SchemaOrgValidator property-level completeness (V-29) & @id entity graph
  - Cross-element consistency (Title <-> H1 <-> Meta <-> Schema)
  - Internal link anchor quality & E-E-A-T trust page detection
  - TechnicalSEOAuditor 20-point check suite on optimal vs defective pages
"""
from __future__ import annotations

from uuid import uuid4

from contracts.common import CheckStatus, EvidenceLabel
from contracts.core_schemas import (
    ImageInfo,
    InternalLinkItem,
    PageData,
)
from core.technical_seo import (
    SchemaOrgValidator,
    TechnicalSEOAuditor,
    evaluate_cross_page_consistency,
    evaluate_internal_link_quality,
)


def test_schema_org_validator_completeness_and_id_graph() -> None:
    validator = SchemaOrgValidator()

    blocks = [
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "Organization",
                    "@id": "https://acme.ai/#org",
                    "name": "Acme AI Security",
                    "url": "https://acme.ai",
                    "logo": "https://acme.ai/logo.png",
                    "sameAs": ["https://github.com/acme-ai"],
                    "contactPoint": {"@type": "ContactPoint", "email": "security@acme.ai"},
                    "description": "Enterprise AI Security Research",
                },
                {
                    "@type": "Article",
                    "@id": "https://acme.ai/guide#article",
                    "headline": "Zero Trust RAG Security Guide for Enterprise AI",
                    "author": {"@id": "https://acme.ai/#org"},
                    "datePublished": "2026-02-01",
                    "dateModified": "2026-02-15",
                    "description": "Comprehensive guide to Zero Trust RAG security.",
                    "image": "https://acme.ai/cover.png",
                    "publisher": {"@id": "https://acme.ai/#org"},
                    "mainEntityOfPage": "https://acme.ai/guide",
                },
                {
                    "@type": "FAQPage",
                    "name": "Zero Trust RAG FAQ",
                    "description": "Frequently asked questions on Zero Trust RAG.",
                    "mainEntity": [
                        {
                            "@type": "Question",
                            "name": "What is Zero Trust RAG?",
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": "Zero Trust RAG enforces cryptographic access controls on vector chunks.",
                            },
                        }
                    ],
                },
            ],
        }
    ]

    summary = validator.validate(blocks)
    assert "Organization" in summary.detected_types
    assert "Article" in summary.detected_types
    assert "FAQPage" in summary.detected_types
    assert summary.faq_schema_present is True
    assert summary.aeo_schema_valid is True
    assert summary.has_id_graph_linking is True
    assert summary.completeness_score >= 0.90
    assert summary.issues == []

    # Test incomplete Article schema missing required 'author'
    incomplete_summary = validator.validate(
        [{"@context": "https://schema.org", "@type": "Article", "headline": "Draft Post"}]
    )
    assert "Article" in incomplete_summary.detected_types
    assert incomplete_summary.completeness_score <= 0.60
    assert any("author" in issue for issue in incomplete_summary.issues)


def test_consistency_and_internal_link_auditors() -> None:
    consistency = evaluate_cross_page_consistency(
        title="Zero Trust RAG Security Architecture | Acme AI",
        h1_tags=["Zero Trust RAG Security Architecture"],
        meta_description="Learn how Zero Trust RAG Security Architecture protects enterprise vector databases and LLM pipelines at Acme AI.",
        schema_headlines=["Zero Trust RAG Security Architecture"],
    )
    assert consistency.consistency_score >= 0.60
    assert consistency.mismatches == []

    links = [
        InternalLinkItem(
            href="https://acme.ai/about",
            anchor_text="About Acme AI Security Research Team",
        ),
        InternalLinkItem(
            href="https://acme.ai/contact",
            anchor_text="Contact Enterprise Security Support",
        ),
        InternalLinkItem(
            href="https://acme.ai/privacy",
            anchor_text="Privacy Policy and Data Governance",
        ),
        InternalLinkItem(
            href="https://acme.ai/docs/jev",
            anchor_text="Joint Embedding Vector Engine Specification",
        ),
    ]
    link_report = evaluate_internal_link_quality(
        internal_link_items=links,
        internal_links=[item.href for item in links],
    )
    assert link_report.descriptive_anchors_count == 4
    assert link_report.generic_or_empty_anchors_count == 0
    assert len(link_report.trust_pages_detected) >= 3
    assert link_report.quality_score >= 0.85


def test_technical_seo_auditor_20_checks_optimal_page() -> None:
    job_id = uuid4()
    page_id = uuid4()
    url = "https://acme.ai/zero-trust-rag-guide"

    clean_text = (
        "Zero Trust RAG Security Architecture Guide is defined as a deterministic framework that enforces "
        "strict identity-aware access control across vector embeddings, hybrid retrieval indices, and LLM synthesis.\n\n"
        "- Enforces 99.8% chunk-level ACL filtering before dense cosine retrieval\n"
        "- Eliminates SSRF and prompt injection vectors across 15 enterprise connectors\n"
        "- Reduces unauthorized citation leakage by 94% in benchmark evaluations\n\n"
        "According to the 2026 NIST GenAI Security Benchmark (https://nist.gov/genai), organizations "
        "deploying cryptographic vector provenance achieve 3.4x higher audit compliance across regulated "
        "financial and healthcare workloads while maintaining sub-50ms retrieval latency.\n\n"
        "Implementation requires three core layers: first, canonical document normalization with SHA-256 "
        "content hashing; second, principal-scoped SQLite WAL and ChromaDB metadata filters; and third, "
        "automated RAGAS faithfulness verification on every synthesized citation span. "
        "Enterprise teams at Acme AI validate each deployment using 300+ adversarial test fixtures, "
        "conformal prediction intervals, and continuous EWMA drift monitoring across production endpoints."
    )
    extra_paragraph = (
        "\n\nFurthermore, production deployments integrate Schema.org JSON-LD entity graphs with @id "
        "cross-references so answer engines such as PerplexityBot, GPTBot, ClaudeBot, and Google-Extended "
        "accurately resolve brand authority, authorship credentials, and primary empirical citations without "
        "hallucinating unsupported claims across multi-hop reasoning chains in enterprise search."
    ) * 5
    full_text = clean_text + extra_paragraph
    words = full_text.split()
    assert len(words) >= 300

    raw_html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <meta name="robots" content="index, follow">
        <title>Zero Trust RAG Security Architecture Guide | Acme AI</title>
        <meta name="description" content="Explore the Zero Trust RAG Security Architecture guide by Acme AI covering vector ACL filtering, SSRF prevention, and cryptographic provenance.">
        <link rel="canonical" href="{url}">
    </head>
    <body>
        <h1>Zero Trust RAG Security Architecture Guide</h1>
        <h2>Vector Database ACL Filtering</h2>
        <h3>Cryptographic Provenance Benchmarks</h3>
        <p>{full_text}</p>
        <ul>
            <li>ACL filtering</li>
            <li>SSRF protection</li>
        </ul>
    </body>
    </html>
    """

    page = PageData(
        page_id=page_id,
        job_id=job_id,
        url=url,
        final_url=url,
        status_code=200,
        content_type="text/html; charset=utf-8",
        html_raw=raw_html,
        title="Zero Trust RAG Security Architecture Guide | Acme AI",
        meta_description=(
            "Explore the Zero Trust RAG Security Architecture guide by Acme AI covering vector ACL "
            "filtering, SSRF prevention, and cryptographic provenance."
        ),
        meta_robots="index, follow",
        canonical_url=url,
        h1_tags=["Zero Trust RAG Security Architecture Guide"],
        h2_tags=["Vector Database ACL Filtering"],
        h3_tags=["Cryptographic Provenance Benchmarks"],
        clean_text=full_text,
        word_count=len(words),
        images=[
            ImageInfo(
                src="https://acme.ai/hero-architecture.png",
                alt="Zero Trust RAG Security Architecture Diagram",
                loading="eager",
                is_hero=True,
            ),
            ImageInfo(
                src="https://acme.ai/benchmark-chart.png",
                alt="Latency vs Recall Benchmark Chart",
                loading="lazy",
                is_hero=False,
            ),
        ],
        internal_links=[
            "https://acme.ai/about",
            "https://acme.ai/contact",
            "https://acme.ai/privacy",
        ],
        internal_link_items=[
            InternalLinkItem(
                href="https://acme.ai/about",
                anchor_text="About Acme AI Security Research",
            ),
            InternalLinkItem(
                href="https://acme.ai/contact",
                anchor_text="Contact Acme AI Security Engineers",
            ),
            InternalLinkItem(
                href="https://acme.ai/privacy",
                anchor_text="Acme AI Privacy and Security Policy",
            ),
        ],
        external_links=["https://nist.gov/genai"],
        schema_org=[
            {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "Organization",
                        "@id": "https://acme.ai/#org",
                        "name": "Acme AI",
                        "url": "https://acme.ai",
                        "logo": "https://acme.ai/logo.png",
                        "sameAs": ["https://github.com/acme-ai"],
                    },
                    {
                        "@type": "Article",
                        "@id": f"{url}#article",
                        "headline": "Zero Trust RAG Security Architecture Guide",
                        "author": {"@id": "https://acme.ai/#org"},
                        "datePublished": "2026-01-15",
                        "dateModified": "2026-02-20",
                        "description": "Zero Trust RAG Security Architecture guide covering vector ACL filtering and provenance.",
                        "image": "https://acme.ai/hero-architecture.png",
                        "publisher": {"@id": "https://acme.ai/#org"},
                        "mainEntityOfPage": url,
                    },
                    {
                        "@type": "FAQPage",
                        "name": "Zero Trust RAG Security FAQ",
                        "description": "Answers on Zero Trust RAG Security Architecture.",
                        "mainEntity": [
                            {
                                "@type": "Question",
                                "name": "What is Zero Trust RAG Security Architecture?",
                                "acceptedAnswer": {
                                    "@type": "Answer",
                                    "text": "It is a deterministic security framework for enterprise RAG pipelines.",
                                },
                            }
                        ],
                    },
                ],
            }
        ],
        has_https=True,
        response_time_ms=240,
        content_hash="a" * 64,
    )

    robots_txt = "User-agent: *\nAllow: /\n"
    llms_txt = (
        "# Acme AI Security\n"
        "> Enterprise Zero Trust RAG and Vector Provenance Documentation.\n\n"
        "- [Zero Trust RAG Guide](https://acme.ai/zero-trust-rag-guide): Core architecture specification\n"
        "- [API Reference](https://acme.ai/docs/api): REST and MCP endpoints\n"
    )

    auditor = TechnicalSEOAuditor()
    result = auditor.audit_page(
        page=page,
        robots_txt_content=robots_txt,
        llms_txt_content=llms_txt,
    )

    assert result.total_checks == 20
    assert len(result.checks) == 20
    assert result.passed_checks >= 18
    assert result.technical_seo_score >= 90.0
    assert result.faq_schema_present is True
    assert result.evidence_label == EvidenceLabel.RULE
    assert "Article" in result.schema_types_detected
    assert "FAQPage" in result.schema_types_detected
    assert all(rule.allowed for rule in result.ai_bot_rules)
    assert result.llms_txt.exists is True
    assert result.llms_txt.quality_score >= 90.0


def test_technical_seo_auditor_defective_page_flags_failures() -> None:
    job_id = uuid4()
    page_id = uuid4()
    url = "http://broken.example.com/page"

    raw_html = """
    <html>
    <head>
        <meta name="robots" content="noindex, nofollow">
    </head>
    <body>
        <h2>Skipped H1 directly to H2</h2>
        <h4>Skipped H3 directly to H4</h4>
        <p>Short text without definitions.</p>
    </body>
    </html>
    """

    page = PageData(
        page_id=page_id,
        job_id=job_id,
        url=url,
        final_url=url,
        status_code=200,
        content_type="text/html",
        html_raw=raw_html,
        title="",
        meta_description="",
        meta_robots="noindex, nofollow",
        canonical_url=None,
        h1_tags=[],
        h2_tags=["Skipped H1 directly to H2"],
        h3_tags=[],
        clean_text="Short text without definitions.",
        word_count=5,
        images=[
            ImageInfo(src="http://broken.example.com/a.jpg", alt="", loading="lazy", is_hero=True),
        ],
        internal_links=["http://broken.example.com/x"],
        internal_link_items=[
            InternalLinkItem(href="http://broken.example.com/x", anchor_text="click here"),
        ],
        schema_org=[],
        has_https=False,
        response_time_ms=3200,
        content_hash="b" * 64,
    )

    robots_txt = "User-agent: GPTBot\nDisallow: /\nUser-agent: PerplexityBot\nDisallow: /\n"

    auditor = TechnicalSEOAuditor()
    result = auditor.audit_page(page=page, robots_txt_content=robots_txt, llms_txt_content="")

    assert result.total_checks == 20
    assert result.technical_seo_score < 35.0
    assert result.faq_schema_present is False

    check_map = {c.check_id: c for c in result.checks}
    assert check_map["SEO-01"].status == CheckStatus.FAIL  # Missing title
    assert check_map["SEO-02"].status == CheckStatus.FAIL  # Missing meta description
    assert check_map["SEO-03"].status == CheckStatus.FAIL  # Missing H1
    assert check_map["SEO-04"].status == CheckStatus.WARN  # Skipped heading hierarchy
    assert check_map["SEO-05"].status == CheckStatus.FAIL  # Missing canonical
    assert check_map["SEO-06"].status == CheckStatus.FAIL  # noindex
    assert check_map["SEO-07"].status == CheckStatus.FAIL  # HTTP insecure
    assert check_map["SEO-08"].status == CheckStatus.FAIL  # 3200ms > 2500ms
    assert check_map["SEO-09"].status == CheckStatus.FAIL  # 5 words < 150
    assert check_map["SEO-10"].status == CheckStatus.FAIL  # Missing alt
    assert check_map["SXO-11"].status == CheckStatus.WARN  # Hero image lazy loaded
    assert check_map["SXO-12"].status == CheckStatus.FAIL  # Missing viewport
    assert check_map["AEO-14"].status == CheckStatus.FAIL  # No schema
    assert check_map["GEO-17"].status == CheckStatus.WARN  # GPTBot & PerplexityBot blocked

    # Every non-PASS check must provide an actionable fix_recommendation
    for check in result.checks:
        if check.status != CheckStatus.PASS:
            assert check.fix_recommendation is not None and len(check.fix_recommendation) > 10
