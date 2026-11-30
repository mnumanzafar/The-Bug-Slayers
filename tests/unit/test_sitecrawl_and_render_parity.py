"""
Unit tests for Phase 16:
- Module 12: Site Crawl & 20-Point Site-Level Health Engine (V-20 to V-30, V-32)
- Module 13: AI Crawler View — Raw vs Rendered HTML Multiset Parity (V-31)
"""
from __future__ import annotations

from contracts.common import CheckStatus, RenderVerdict
from core.ai_crawler_view import AICrawlerParityAnalyzer
from core.site_crawler import CrawledPageInput, SiteCrawlAuditor, SiteEnvironmentInput


def _make_clean_html(
    url: str,
    title: str,
    meta_desc: str,
    h1: str,
    links: list[tuple[str, str]],
    is_home: bool = False,
    hreflang_alt: tuple[str, str] | None = None,
) -> str:
    """Build an optimal HTML fixture with 220+ words, clean headings, WebP images, breadcrumbs, and JSON-LD @id."""
    filler_words = " ".join(
        [
            f"Generative engine optimization and technical site architecture paragraph {i} "
            f"provides comprehensive factual documentation for enterprise engineering teams."
            for i in range(1, 18)
        ]
    )
    links_html = "\n".join(
        [f'<a href="{href}">{anchor}</a>' for href, anchor in links]
    )
    schema_type = "Organization" if is_home else "Article"
    schema_id = "https://example.com/#org" if is_home else f"{url}#article"
    publisher_ref = (
        ""
        if is_home
        else ', "publisher": {"@id": "https://example.com/#org"}'
    )
    hreflang_html = ""
    if hreflang_alt:
        hl_code, hl_url = hreflang_alt
        hreflang_html = (
            f'<link rel="alternate" hreflang="en" href="{url}" />\n'
            f'<link rel="alternate" hreflang="{hl_code}" href="{hl_url}" />'
        )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <title>{title}</title>
  <meta name="description" content="{meta_desc}" />
  <link rel="canonical" href="{url}" />
  {hreflang_html}
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "{schema_type}",
    "@id": "{schema_id}",
    "name": "{title}",
    "headline": "{title}"{publisher_ref}
  }}
  </script>
</head>
<body>
  <nav aria-label="breadcrumb"><a href="https://example.com/">Home</a></nav>
  <h1>{h1}</h1>
  <p>{filler_words}</p>
  <h2>Core Architecture Principles</h2>
  <img src="https://example.com/assets/architecture-diagram.webp" width="800" height="450" alt="Enterprise architecture diagram" />
  <img src="https://example.com/assets/retrieval-chart.avif" width="600" height="400" loading="lazy" alt="Retrieval benchmark chart" />
  <div>{links_html}</div>
</body>
</html>"""


def test_module12_site_crawl_optimal_site_passes_all_20_checks() -> None:
    auditor = SiteCrawlAuditor(max_pages=100)
    home_url = "https://example.com/"
    guide_url = "https://example.com/geo-retrieval-guide"
    ur_url = "https://example.com/ur/geo-retrieval-guide"

    env = SiteEnvironmentInput(
        root_url=home_url,
        robots_txt_status=200,
        robots_txt_content="User-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml\n",
        sitemap_urls=[home_url, guide_url, ur_url],
        four_version_redirects={
            "http://example.com/": (1, home_url),
            "http://www.example.com/": (1, home_url),
            "https://www.example.com/": (1, home_url),
            "https://example.com/": (0, home_url),
        },
        ssl_valid=True,
        ssl_days_remaining=120,
        custom_404_status=404,
        custom_404_has_helpful_links=True,
    )

    pages = [
        CrawledPageInput(
            url=home_url,
            status_code=200,
            in_sitemap=True,
            html=_make_clean_html(
                url=home_url,
                title="Enterprise AI SEO & GEO Readiness Platform Guide Overview",
                meta_desc=(
                    "Comprehensive technical SEO, AEO, and Generative Engine Optimization "
                    "platform documentation with deterministic site health checks and benchmarks."
                ),
                h1="Enterprise AI SEO & GEO Platform",
                links=[
                    (guide_url, "Complete GEO Retrieval Engineering Guide"),
                    (ur_url, "Urdu GEO Retrieval Architecture Documentation"),
                ],
                is_home=True,
            ),
        ),
        CrawledPageInput(
            url=guide_url,
            status_code=200,
            in_sitemap=True,
            is_money_page=True,
            html=_make_clean_html(
                url=guide_url,
                title="Complete GEO Retrieval Engineering & Hybrid RRF Guide",
                meta_desc=(
                    "Deep dive into BM25, dense BGE embeddings, Reciprocal Rank Fusion, "
                    "and ColBERT late interaction scoring for modern answer engine visibility."
                ),
                h1="Complete GEO Retrieval Engineering Guide",
                links=[
                    (home_url, "Return to Enterprise Platform Overview"),
                    (ur_url, "Read Urdu GEO Retrieval Architecture Guide"),
                ],
                hreflang_alt=("ur", ur_url),
            ),
        ),
        CrawledPageInput(
            url=ur_url,
            status_code=200,
            in_sitemap=True,
            html=_make_clean_html(
                url=ur_url,
                title="Urdu GEO Retrieval Architecture & Hybrid Search Documentation",
                meta_desc=(
                    "Detailed multilingual retrieval guide covering Arabic-script Urdu "
                    "Unicode normalization, stopword filtering, and cross-lingual dense vectors."
                ),
                h1="Urdu GEO Retrieval Architecture Guide",
                links=[
                    (home_url, "Enterprise Platform Home Overview"),
                    (guide_url, "English GEO Retrieval Engineering Guide"),
                ],
                hreflang_alt=("en", guide_url),
            ),
        ),
    ]

    result = auditor.audit_site(env=env, pages=pages)
    assert len(result.checks) == 20
    for chk in result.checks:
        assert chk.status == CheckStatus.PASS, f"Check {chk.check_id} ({chk.title}) did not pass: {chk.summary}"
    assert result.site_health_score == 100.0
    assert result.issues_count == 0
    assert result.orphans_count == 0
    assert result.graph.click_depth_histogram[0] == 1
    assert result.graph.click_depth_histogram[1] == 2


def test_module12_site_crawl_defective_site_flags_orphans_chains_soft404_and_feeds_m5() -> None:
    auditor = SiteCrawlAuditor(max_pages=100)
    home_url = "https://defective.example.com/"
    soft404_url = "https://defective.example.com/missing-item"
    orphan_url = "https://defective.example.com/Unclean_Orphan_Page_With_Underscores"
    err_url = "https://defective.example.com/broken-404"

    env = SiteEnvironmentInput(
        root_url=home_url,
        robots_txt_status=200,
        robots_txt_content="User-agent: *\nDisallow: /\nDisallow: /static/*.js\n",
        sitemap_urls=[home_url, orphan_url, err_url],
        four_version_redirects={
            "http://defective.example.com/": (3, "http://defective.example.com/home"),
        },
        ssl_valid=False,
        ssl_days_remaining=0,
        custom_404_status=200,
        custom_404_has_helpful_links=False,
        external_link_statuses={"https://external-broken.org/dead": 500},
    )

    pages = [
        CrawledPageInput(
            url=home_url,
            status_code=200,
            in_sitemap=True,
            html=f"""<!DOCTYPE html>
<html>
<head>
  <title>Duplicate Short Title</title>
  <meta name="description" content="Duplicate short meta" />
  <link rel="canonical" href="{err_url}" />
  <link rel="alternate" hreflang="invalid_code_12345" href="{soft404_url}" />
  <script type="application/ld+json">
  {{"@context": "https://schema.org", "@type": "Article", "headline": "Completely Unrelated Headline XYZ", "publisher": {{"@id": "#dangling-id"}}}}
  </script>
</head>
<body>
  <h1>Heading 1</h1>
  <h1>Second H1 Tag</h1>
  <h3>Skipped H2 Level</h3>
  <p>{"Word " * 250}</p>
  <script src="http://insecure.example.com/app.js"></script>
  <img src="https://defective.example.com/IMG_0001.png" loading="lazy" />
  <a href="{soft404_url}">click here</a>
  <a href="{err_url}">read more</a>
  <a href="https://external-broken.org/dead">learn more</a>
</body>
</html>""",
        ),
        CrawledPageInput(
            url=soft404_url,
            status_code=200,
            redirect_hops=["https://defective.example.com/old-1", "https://defective.example.com/old-2"],
            redirect_status_codes=[302, 301],
            html="""<!DOCTYPE html>
<html>
<head><title>Duplicate Short Title</title><meta name="description" content="Duplicate short meta" /></head>
<body><h1>404 Not Found</h1><p>Sorry, the page you requested could not be found.</p></body>
</html>""",
        ),
        CrawledPageInput(
            url=orphan_url,
            status_code=200,
            in_sitemap=True,
            is_money_page=True,
            html=f"""<!DOCTYPE html>
<html>
<head><title>Orphan Page</title><meta name="robots" content="noindex" /></head>
<body><h1>Orphan</h1><p>{"Content word " * 220}</p></body>
</html>""",
        ),
        CrawledPageInput(
            url=err_url,
            status_code=404,
            in_sitemap=True,
            html="<html><body>Not found</body></html>",
        ),
    ]

    result = auditor.audit_site(env=env, pages=pages)
    assert len(result.checks) == 20
    assert result.site_health_score < 35.0
    assert result.orphans_count >= 1
    assert orphan_url.lower() in [u.lower() for u in result.graph.orphan_urls]
    assert len(result.graph.redirect_chains) == 1
    assert result.graph.redirect_chains[0].uses_temporary_302 is True

    issues = SiteCrawlAuditor.to_recommendation_issues(result)
    assert len(issues) >= 15
    assert all(item["evidence_label"].value == "Rule" for item in issues)


def test_module13_ai_crawler_view_multiset_parity_and_verdicts() -> None:
    analyzer = AICrawlerParityAnalyzer()
    url = "https://example.com/product-guide"

    # 1. Static / SSR fixture -> AI-visible
    ssr_html = """<!DOCTYPE html>
<html>
<head>
  <title>Enterprise GEO Guide</title>
  <meta name="description" content="Complete SSR guide for AI crawlers." />
  <link rel="canonical" href="https://example.com/product-guide" />
  <script type="application/ld+json">{"@context":"https://schema.org","@type":"Article","headline":"Enterprise GEO Guide"}</script>
</head>
<body>
  <h1>Enterprise GEO Guide</h1>
  <p>Server-side rendered documentation ensures full visibility for non-JS AI crawlers including GPTBot and ClaudeBot across every section and paragraph.</p>
  <p>Reciprocal Rank Fusion combines lexical BM25 and dense BGE embeddings with deterministic precision.</p>
  <a href="https://example.com/docs">Documentation</a>
</body>
</html>"""
    res_ssr = analyzer.analyze_parity(url=url, raw_html=ssr_html, rendered_html=ssr_html)
    assert res_ssr.verdict == RenderVerdict.AI_VISIBLE
    assert res_ssr.content_parity == 1.0
    assert res_ssr.link_parity == 1.0
    assert res_ssr.meta_parity == 1.0

    # 2. Client-side SPA shell fixture -> invisible without JS
    spa_raw = """<!DOCTYPE html>
<html>
<head><title>Loading...</title></head>
<body><div id="root"></div><script src="/bundle.js"></script></body>
</html>"""
    res_spa = analyzer.analyze_parity(url=url, raw_html=spa_raw, rendered_html=ssr_html)
    assert res_spa.verdict == RenderVerdict.INVISIBLE_WITHOUT_JS
    assert res_spa.content_parity < 0.15
    assert any(b.visibility == "rendered_only" for b in res_spa.diff_blocks)

    # 3. Multiset bag-of-words proof: raw HTML has each word once, rendered DOM repeats 10x
    unit_sentence = "alpha beta gamma delta epsilon zeta eta theta iota kappa"
    raw_once = f"<html><head><title>T</title></head><body><p>{unit_sentence}</p></body></html>"
    rendered_ten_times = (
        f"<html><head><title>T</title></head><body>"
        + "".join(f"<p>{unit_sentence}</p>" for _ in range(10))
        + "</body></html>"
    )
    res_multiset = analyzer.analyze_parity(url=url, raw_html=raw_once, rendered_html=rendered_ten_times)
    # 11 tokens in raw (including title 'T'), 101 tokens in rendered -> ~0.1089 parity (< 0.50)
    assert res_multiset.content_parity < 0.15
    assert res_multiset.verdict == RenderVerdict.INVISIBLE_WITHOUT_JS

