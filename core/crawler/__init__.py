"""
Module 0 (Part A): Ethical Crawler & SSRF Security Package.
"""
from __future__ import annotations

from core.crawler.canonical import (
    CanonicalResolution,
    detect_url_duplicate_issues,
    extract_canonical_from_headers,
    extract_canonical_from_html,
    normalize_url,
    resolve_canonical_url,
)
from core.crawler.html_cleaner import HTMLCleaner
from core.crawler.page_fetcher import (
    CrawlBlockedByRobotsError,
    FetchArtifacts,
    PageFetcher,
    ResponseTooLargeError,
)
from core.crawler.robots_checker import (
    DEFAULT_AI_BOTS,
    ParsedRobotsPolicy,
    RobotsTxtChecker,
)
from core.crawler.sitemap_parser import (
    ParsedSitemapResult,
    SitemapEntry,
    SitemapParser,
)
from core.crawler.ssrf_guard import (
    SSRFGuard,
    SSRFViolationError,
    is_ip_address_blocked,
)

__all__ = [
    "CanonicalResolution",
    "CrawlBlockedByRobotsError",
    "DEFAULT_AI_BOTS",
    "FetchArtifacts",
    "HTMLCleaner",
    "PageFetcher",
    "ParsedRobotsPolicy",
    "ParsedSitemapResult",
    "ResponseTooLargeError",
    "RobotsTxtChecker",
    "SSRFGuard",
    "SSRFViolationError",
    "SitemapEntry",
    "SitemapParser",
    "detect_url_duplicate_issues",
    "extract_canonical_from_headers",
    "extract_canonical_from_html",
    "is_ip_address_blocked",
    "normalize_url",
    "resolve_canonical_url",
]

