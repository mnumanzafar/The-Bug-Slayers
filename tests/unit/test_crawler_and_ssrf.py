"""
Phase 3 Unit Tests: Module 0 (Part A) — Ethical Crawler & SSRF Security (F-07, B-00).
Tests SSRFGuard (IPv4/IPv6 loopback, private, link-local, metadata, DNS rebinding, redirect hops),
RobotsTxtChecker (AI bots + /llms.txt grading), Canonical URL resolver, XML/Gzip SitemapParser,
HTMLCleaner (Trafilatura + BS4 + Schema.org), and PageFetcher (httpx + cache + SPA fallback).
"""
from __future__ import annotations

import asyncio
import gzip
from pathlib import Path
from typing import List

import httpx
import pytest

from core.crawler import (
    CrawlBlockedByRobotsError,
    HTMLCleaner,
    PageFetcher,
    ResponseTooLargeError,
    RobotsTxtChecker,
    SitemapParser,
    SSRFGuard,
    SSRFViolationError,
    detect_url_duplicate_issues,
    is_ip_address_blocked,
    normalize_url,
    resolve_canonical_url,
)
from core.persistence.cache import URLCrawlCache


def _mock_dns_resolver(hostname: str, _port: int) -> List[str]:
    mapping = {
        "example.com": ["93.184.216.34"],
        "www.example.com": ["93.184.216.34"],
        "cdn.example.com": ["93.184.216.35"],
        "evil-rebind.com": ["169.254.169.254"],
        "internal-alias.com": ["10.24.0.12"],
    }
    return mapping.get(hostname, ["93.184.216.34"])


def test_ssrf_guard_blocks_private_loopback_metadata_and_schemes() -> None:
    """Verify SSRFGuard blocks all internal IPs, metadata endpoints, invalid schemes, and DNS rebinding."""
    guard = SSRFGuard(enabled=True, max_redirects=5, dns_resolver=_mock_dns_resolver)

    # Valid public URL
    assert guard.validate_url("https://example.com/seo-guide") == "https://example.com/seo-guide"

    # Blocked literal IPv4 & IPv6 addresses and hostnames
    blocked_urls = [
        "http://localhost:8000/api",
        "http://127.0.0.1/admin",
        "http://127.0.1.1:8080/health",
        "http://[::1]/secret",
        "http://[::ffff:127.0.0.1]/secret",
        "http://10.0.0.1/internal",
        "http://172.16.5.4/config",
        "http://192.168.1.254/router",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::ffff:169.254.169.254]/latest/meta-data/",
        "http://100.64.0.10/cgnat",
        "http://0.0.0.0:8000/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://intranet.local/dashboard",
        "file:///etc/passwd",
        "ftp://example.com/pub",
        "javascript:alert(1)",
        "https://admin:secret@example.com/private",
        "https://evil-rebind.com/steal-aws-creds",
        "https://internal-alias.com/db",
    ]
    for bad_url in blocked_urls:
        with pytest.raises(SSRFViolationError):
            guard.validate_url(bad_url)

    # Oversized URL (> 2048 chars)
    long_url = "https://example.com/" + ("a" * 2050)
    with pytest.raises(SSRFViolationError):
        guard.validate_url(long_url)

    assert is_ip_address_blocked("93.184.216.34") is False
    assert is_ip_address_blocked("169.254.169.254") is True


def test_ssrf_guard_redirect_hop_revalidation_and_max_hops() -> None:
    """Verify every redirect hop is re-validated against SSRF rules and hop count limits."""
    guard = SSRFGuard(enabled=True, max_redirects=3, dns_resolver=_mock_dns_resolver)

    # Safe relative and absolute redirects
    hop1 = guard.validate_redirect_hop("https://example.com/old", "/new-path", hop_index=1)
    assert hop1 == "https://example.com/new-path"

    # Redirect to cloud metadata IP must be blocked
    with pytest.raises(SSRFViolationError):
        guard.validate_redirect_hop(
            "https://example.com/login",
            "http://169.254.169.254/latest/meta-data/",
            hop_index=1,
        )

    # Redirect to DNS-rebinding host must be blocked
    with pytest.raises(SSRFViolationError):
        guard.validate_redirect_hop(
            "https://example.com/step1",
            "https://evil-rebind.com/step2",
            hop_index=2,
        )

    # Exceeding max_redirects (3) must be blocked
    with pytest.raises(SSRFViolationError):
        guard.validate_redirect_hop(
            "https://example.com/step3",
            "https://example.com/step4",
            hop_index=4,
        )


def test_robots_txt_ai_bots_and_llms_txt_grading() -> None:
    """Verify AI bot access parsing in robots.txt and structural grading of /llms.txt."""
    checker = RobotsTxtChecker()
    sample_robots = """
User-agent: *
Allow: /
Crawl-delay: 2

User-agent: GPTBot
Disallow: /

User-agent: PerplexityBot
Allow: /

User-agent: ClaudeBot
Disallow: /private/

User-agent: Bytespider
Disallow: /

Sitemap: https://example.com/sitemap.xml
"""
    policy = checker.parse_robots_txt(
        target_url="https://example.com/guide",
        raw_robots_txt=sample_robots,
        status_code=200,
    )
    assert policy.exists is True
    assert policy.target_allowed is True
    assert policy.crawl_delay_sec == 2.0
    assert policy.sitemap_urls == ["https://example.com/sitemap.xml"]

    rules_by_bot = {r.bot_name: r for r in policy.ai_bot_rules}
    assert rules_by_bot["GPTBot"].allowed is False
    assert rules_by_bot["Bytespider"].allowed is False
    assert rules_by_bot["PerplexityBot"].allowed is True
    assert rules_by_bot["ClaudeBot"].allowed is True  # /guide is allowed; only /private/ is disallowed

    # Grade well-structured /llms.txt
    good_llms_txt = """# Example Enterprise Cloud
> Official documentation and architecture guides for Example Enterprise Cloud platform.

## Core Guides
- [Getting Started Guide](https://example.com/docs/getting-started)
- [Security & Compliance](https://example.com/docs/security)
- [API Reference](https://example.com/docs/api)
"""
    grade = checker.grade_llms_txt("https://example.com/guide", good_llms_txt, status_code=200)
    assert grade.exists is True
    assert grade.has_title is True
    assert grade.has_summary is True
    assert grade.has_page_links is True
    assert grade.quality_score >= 90.0
    assert grade.issues == []

    # Grade missing /llms.txt
    missing_grade = checker.grade_llms_txt("https://example.com/guide", None, status_code=404)
    assert missing_grade.exists is False
    assert missing_grade.quality_score == 0.0


def test_canonical_url_resolution_and_duplicate_detection() -> None:
    """Verify URL normalization, tracking param stripping, canonical extraction, and duplicate flags."""
    raw = "HTTPS://Example.COM:443/Guides//SEO-Basics/?utm_source=newsletter&b=2&a=1&gclid=xyz#section-2"
    norm = normalize_url(raw)
    assert norm == "https://example.com/Guides/SEO-Basics?a=1&b=2"

    html = '<html><head><link rel="canonical" href="/guides/seo-basics" /></head><body>Hi</body></html>'
    res = resolve_canonical_url(
        original_url="https://example.com/guides/seo-basics/?utm_medium=social",
        final_url="https://example.com/guides/seo-basics/",
        html=html,
    )
    assert res.source == "html_link"
    assert res.resolved_canonical == "https://example.com/guides/seo-basics"
    assert res.is_self_referencing is True
    assert res.is_cross_domain is False

    dups = detect_url_duplicate_issues(
        "https://example.com/guides/seo/",
        "https://example.com/guides/seo",
    )
    assert dups["trailing_slash_duplicate"] is True


def test_sitemap_parser_urlset_sitemapindex_and_gzip() -> None:
    """Verify XML <urlset>, <sitemapindex>, gzipped sitemaps, and SSRF filtering."""
    guard = SSRFGuard(enabled=True, dns_resolver=_mock_dns_resolver)
    parser = SitemapParser(ssrf_guard=guard)

    xml_urlset = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url>
        <loc>https://example.com/page-1</loc>
        <lastmod>2026-10-01</lastmod>
        <changefreq>weekly</changefreq>
        <priority>0.8</priority>
      </url>
      <url>
        <loc>https://example.com/page-1?utm_source=dup</loc>
        <priority>0.5</priority>
      </url>
      <url>
        <loc>http://127.0.0.1/internal-secret</loc>
      </url>
      <url>
        <loc>https://otherdomain.org/external-page</loc>
      </url>
    </urlset>
    """
    compressed = gzip.compress(xml_urlset.encode("utf-8"))
    parsed = parser.parse("https://example.com/sitemap.xml.gz", compressed, resolve_dns=False)

    assert parsed.is_sitemap_index is False
    assert len(parsed.entries) == 2
    assert parsed.entries[0].loc == "https://example.com/page-1"
    assert parsed.entries[0].priority == pytest.approx(0.8)
    assert len(parsed.duplicate_urls) == 1
    assert "http://127.0.0.1/internal-secret" in parsed.blocked_or_invalid_urls
    assert "https://otherdomain.org/external-page" in parsed.cross_domain_urls

    xml_index = """<?xml version="1.0" encoding="UTF-8"?>
    <sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <sitemap><loc>https://example.com/sitemap-posts.xml</loc></sitemap>
      <sitemap><loc>https://example.com/sitemap-pages.xml</loc></sitemap>
    </sitemapindex>
    """
    idx_res = parser.parse("https://example.com/sitemap_index.xml", xml_index, resolve_dns=False)
    assert idx_res.is_sitemap_index is True
    assert len(idx_res.child_sitemaps) == 2


def test_html_cleaner_and_page_fetcher_end_to_end_with_cache_and_spa_fallback(
    tmp_path: Path,
) -> None:
    """Verify PageFetcher with httpx.MockTransport, redirect SSRF checks, cache hit, and SPA fallback."""
    guard = SSRFGuard(enabled=True, max_redirects=5, dns_resolver=_mock_dns_resolver)
    url_cache = URLCrawlCache(cache_dir=str(tmp_path / "cache"))

    rich_html = """<!DOCTYPE html>
    <html lang="en">
    <head>
      <title>Complete GEO &amp; AEO Guide 2026</title>
      <meta name="description" content="Learn how Generative Engine Optimization boosts AI citations." />
      <link rel="canonical" href="https://example.com/geo-guide" />
      <script type="application/ld+json">
      {
        "@context": "https://schema.org",
        "@type": "Article",
        "@id": "https://example.com/geo-guide#article",
        "headline": "Complete GEO & AEO Guide 2026"
      }
      </script>
    </head>
    <body>
      <main>
        <h1>Complete GEO &amp; AEO Guide 2026</h1>
        <p>Generative Engine Optimization (GEO) is the methodology of structuring web content so large language models and RAG engines retrieve and cite your brand accurately. Answer Engine Optimization (AEO) focuses on direct answers in the first 50 words (BLUF) and FAQPage structured data.</p>
        <h2>Core Ranking Signals for AI Search</h2>
        <p>Empirical studies show that authoritative citations, quantitative statistics, and entity clarity increase Share of Model across ChatGPT, Perplexity, and Google AI Overviews by over 35 percent when combined with clean semantic chunking.</p>
        <h3>Technical Implementation Checklist</h3>
        <img src="/assets/hero-diagram.webp" alt="GEO Architecture Diagram" width="1200" height="630" />
        <img src="/assets/chart.png" alt="Citation Lift Chart" loading="lazy" width="800" height="400" />
        <a href="/docs/schema-guide">Schema Implementation Guide</a>
        <a href="https://www.w3.org/TR/json-ld11/" rel="noopener">W3C JSON-LD Spec</a>
      </main>
    </body>
    </html>
    """

    thin_spa_html = "<html><head><title>SPA App</title></head><body><div id='root'>Loading...</div></body></html>"

    def _mock_handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/robots.txt":
            return httpx.Response(
                200,
                text="User-agent: *\nAllow: /\nDisallow: /blocked-path\n",
                headers={"content-type": "text/plain"},
            )
        if path == "/old-guide":
            return httpx.Response(301, headers={"location": "https://example.com/geo-guide"})
        if path == "/ssrf-redirect":
            return httpx.Response(
                302, headers={"location": "http://169.254.169.254/latest/meta-data/"}
            )
        if path == "/geo-guide":
            return httpx.Response(
                200,
                text=rich_html,
                headers={"content-type": "text/html; charset=utf-8"},
            )
        if path == "/spa-page":
            return httpx.Response(
                200,
                text=thin_spa_html,
                headers={"content-type": "text/html; charset=utf-8"},
            )
        if path == "/oversized":
            return httpx.Response(
                200,
                content=b"x" * 2048,
                headers={"content-type": "text/html", "content-length": "2048"},
            )
        return httpx.Response(404, text="Not Found")

    def _fake_js_renderer(url: str) -> str:
        assert url == "https://example.com/spa-page"
        return rich_html

    fetcher = PageFetcher(
        ssrf_guard=guard,
        html_cleaner=HTMLCleaner(),
        url_cache=url_cache,
        transport=httpx.MockTransport(_mock_handler),
        js_renderer=_fake_js_renderer,
        rate_limit_rps=500.0,
        max_response_bytes=100_000,
    )

    # 1. Fetch via 301 redirect -> 200 OK
    art1 = fetcher.fetch_page_sync("https://example.com/old-guide")
    assert art1.page_data.status_code == 200
    assert art1.page_data.final_url == "https://example.com/geo-guide"
    assert art1.redirect_chain == [("https://example.com/old-guide", 301)]
    assert art1.page_data.title == "Complete GEO & AEO Guide 2026"
    assert art1.page_data.canonical_url == "https://example.com/geo-guide"
    assert art1.page_data.h1_tags == ["Complete GEO & AEO Guide 2026"]
    assert len(art1.page_data.images) == 2
    assert art1.page_data.images[0].is_hero is True
    assert art1.page_data.images[1].loading == "lazy"
    assert len(art1.page_data.internal_link_items) == 1
    assert art1.page_data.internal_link_items[0].anchor_text == "Schema Implementation Guide"
    assert len(art1.page_data.external_links) == 1
    assert len(art1.page_data.schema_org) == 1
    assert art1.page_data.schema_org[0]["@type"] == "Article"
    assert art1.page_data.word_count >= 50
    assert art1.page_data.cached is False

    # 2. Fetch canonical URL directly -> cache hit after caching /geo-guide
    fetcher.fetch_page_sync("https://example.com/geo-guide")
    cached_art = fetcher.fetch_page_sync("https://example.com/geo-guide")
    assert cached_art.page_data.cached is True

    # 3. Redirect to internal IP must raise SSRFViolationError
    with pytest.raises(SSRFViolationError):
        fetcher.fetch_page_sync("https://example.com/ssrf-redirect")

    # 4. Disallowed by robots.txt must raise CrawlBlockedByRobotsError
    with pytest.raises(CrawlBlockedByRobotsError):
        fetcher.fetch_page_sync("https://example.com/blocked-path")

    # 5. Thin SPA page (< 50 words) triggers Playwright/JS renderer fallback
    spa_art = fetcher.fetch_page_sync("https://example.com/spa-page")
    assert spa_art.used_playwright_fallback is True
    assert spa_art.page_data.word_count >= 50

    # 6. Oversized response (> max_response_bytes) raises ResponseTooLargeError
    small_fetcher = PageFetcher(
        ssrf_guard=guard,
        transport=httpx.MockTransport(_mock_handler),
        rate_limit_rps=500.0,
        max_response_bytes=1024,
    )
    with pytest.raises(ResponseTooLargeError):
        small_fetcher.fetch_page_sync("https://example.com/oversized")

