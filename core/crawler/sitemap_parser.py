"""
XML Sitemap & SitemapIndex Parser with Gzip decompression and Hygiene Validation (Module 0 & Module 12 V-21).
"""
from __future__ import annotations

import gzip
from dataclasses import dataclass, field
from typing import List, Optional, Set, Union
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from core.crawler.canonical import normalize_url
from core.crawler.ssrf_guard import SSRFGuard, SSRFViolationError


@dataclass(frozen=True)
class SitemapEntry:
    """Single URL entry parsed from an XML <url> element."""

    loc: str
    normalized_loc: str
    lastmod: Optional[str] = None
    changefreq: Optional[str] = None
    priority: Optional[float] = None


@dataclass
class ParsedSitemapResult:
    """Complete result of parsing a sitemap.xml or sitemap_index.xml document."""

    sitemap_url: str
    is_sitemap_index: bool = False
    entries: List[SitemapEntry] = field(default_factory=list)
    child_sitemaps: List[str] = field(default_factory=list)
    duplicate_urls: List[str] = field(default_factory=list)
    cross_domain_urls: List[str] = field(default_factory=list)
    blocked_or_invalid_urls: List[str] = field(default_factory=list)
    parse_errors: List[str] = field(default_factory=list)


class SitemapParser:
    """
    Parses XML sitemaps (<urlset>) and sitemap indexes (<sitemapindex>),
    enforcing SSRF safety and collecting sitemap hygiene diagnostics.
    """

    def __init__(self, ssrf_guard: Optional[SSRFGuard] = None, max_urls: int = 5000) -> None:
        self.ssrf_guard = ssrf_guard or SSRFGuard(enabled=True)
        self.max_urls = max_urls

    @staticmethod
    def _decompress_if_gzipped(raw_payload: Union[str, bytes]) -> str:
        if isinstance(raw_payload, str):
            return raw_payload
        if len(raw_payload) >= 2 and raw_payload[:2] == b"\x1f\x8b":
            decompressed = gzip.decompress(raw_payload)
            return decompressed.decode("utf-8", errors="replace")
        return raw_payload.decode("utf-8", errors="replace")

    @staticmethod
    def _base_domain(url: str) -> str:
        host = (urlparse(url).hostname or "").lower()
        return host[4:] if host.startswith("www.") else host

    def parse(
        self,
        sitemap_url: str,
        raw_payload: Union[str, bytes],
        resolve_dns: bool = False,
    ) -> ParsedSitemapResult:
        """
        Parse XML sitemap or sitemapindex content into structured entries and hygiene metrics.
        By default resolve_dns=False during bulk XML parsing to avoid thousands of DNS lookups;
        individual crawled URLs are DNS-checked by PageFetcher before network dispatch.
        """
        result = ParsedSitemapResult(sitemap_url=sitemap_url)
        try:
            xml_text = self._decompress_if_gzipped(raw_payload).strip()
        except Exception as exc:
            result.parse_errors.append(f"Failed to decode sitemap payload: {exc}")
            return result

        if not xml_text:
            result.parse_errors.append("Sitemap payload is empty.")
            return result

        soup = BeautifulSoup(xml_text, "xml")
        expected_domain = self._base_domain(sitemap_url)

        sitemap_index_tag = soup.find("sitemapindex")
        if sitemap_index_tag is not None:
            result.is_sitemap_index = True
            for sm_tag in sitemap_index_tag.find_all("sitemap"):
                loc_tag = sm_tag.find("loc")
                if loc_tag is None or not loc_tag.text.strip():
                    continue
                loc_str = loc_tag.text.strip()
                try:
                    valid_loc = self.ssrf_guard.validate_url(loc_str, resolve_dns=resolve_dns)
                    if valid_loc not in result.child_sitemaps:
                        result.child_sitemaps.append(valid_loc)
                except SSRFViolationError:
                    result.blocked_or_invalid_urls.append(loc_str)
            return result

        urlset_tag = soup.find("urlset")
        if urlset_tag is None:
            result.parse_errors.append("Missing root <urlset> or <sitemapindex> XML element.")
            return result

        seen_normalized: Set[str] = set()
        for url_tag in urlset_tag.find_all("url"):
            if len(result.entries) >= self.max_urls:
                break
            loc_tag = url_tag.find("loc")
            if loc_tag is None or not loc_tag.text.strip():
                result.parse_errors.append("Encountered <url> element without <loc>.")
                continue

            raw_loc = loc_tag.text.strip()
            try:
                valid_loc = self.ssrf_guard.validate_url(raw_loc, resolve_dns=resolve_dns)
                norm_loc = normalize_url(valid_loc)
            except (SSRFViolationError, ValueError):
                result.blocked_or_invalid_urls.append(raw_loc)
                continue

            entry_domain = self._base_domain(valid_loc)
            if expected_domain and entry_domain and entry_domain != expected_domain:
                result.cross_domain_urls.append(valid_loc)

            if norm_loc in seen_normalized:
                result.duplicate_urls.append(valid_loc)
                continue
            seen_normalized.add(norm_loc)

            lastmod_tag = url_tag.find("lastmod")
            changefreq_tag = url_tag.find("changefreq")
            priority_tag = url_tag.find("priority")

            priority_val: Optional[float] = None
            if priority_tag is not None and priority_tag.text.strip():
                try:
                    p_float = float(priority_tag.text.strip())
                    if 0.0 <= p_float <= 1.0:
                        priority_val = p_float
                    else:
                        result.parse_errors.append(
                            f"Out-of-range <priority> ({p_float}) for {valid_loc}"
                        )
                except ValueError:
                    result.parse_errors.append(
                        f"Invalid numeric <priority> ('{priority_tag.text.strip()}') for {valid_loc}"
                    )

            result.entries.append(
                SitemapEntry(
                    loc=valid_loc,
                    normalized_loc=norm_loc,
                    lastmod=lastmod_tag.text.strip() if (lastmod_tag and lastmod_tag.text) else None,
                    changefreq=(
                        changefreq_tag.text.strip()
                        if (changefreq_tag and changefreq_tag.text)
                        else None
                    ),
                    priority=priority_val,
                )
            )

        return result

