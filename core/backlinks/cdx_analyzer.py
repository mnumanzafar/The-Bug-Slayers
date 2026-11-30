"""
Module 7 (B-07): Free Backlink Insights Engine (CommonCrawl CDX API + Observed Link Fallback).
Classifies referring domains by authenticity tier (.gov, .edu, Wikipedia, News, Blog, .com, Spam),
computes Domain Quality Score (0-100), and identifies Competitor Backlink Gaps.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Sequence
from urllib.parse import quote_plus, urlparse
from uuid import UUID

import httpx
import numpy as np

from contracts.common import DomainAuthenticityType, EvidenceLabel
from contracts.core_schemas import (
    BacklinkInsightsResult,
    BacklinkRecord,
    CompetitorBacklinkGap,
    PageData,
)

NEWS_DOMAINS = {
    "reuters.com",
    "bbc.com",
    "bbc.co.uk",
    "nytimes.com",
    "theguardian.com",
    "techcrunch.com",
    "wired.com",
    "forbes.com",
    "bloomberg.com",
    "wsj.com",
    "arstechnica.com",
    "theverge.com",
    "venturebeat.com",
    "dawn.com",
    "tribune.com.pk",
}

BLOG_DOMAINS = {
    "medium.com",
    "substack.com",
    "dev.to",
    "hashnode.dev",
    "wordpress.com",
    "blogspot.com",
    "ghost.io",
    "tumblr.com",
}

SPAM_KEYWORDS = (
    "free-backlink",
    "link-farm",
    "directory-submit",
    "cheap-seo",
    "casino",
    "payday-loan",
    "adult",
    "spam",
)
SPAM_TLDS = (".xyz", ".top", ".click", ".loan", ".work", ".gq", ".cf", ".tk", ".biz")

DOMAIN_TYPE_QUALITY_WEIGHTS: Dict[DomainAuthenticityType, float] = {
    DomainAuthenticityType.GOV: 100.0,
    DomainAuthenticityType.EDU: 98.0,
    DomainAuthenticityType.WIKIPEDIA: 95.0,
    DomainAuthenticityType.NEWS: 85.0,
    DomainAuthenticityType.COM: 68.0,
    DomainAuthenticityType.BLOG: 52.0,
    DomainAuthenticityType.OTHER: 45.0,
    DomainAuthenticityType.SPAM: 5.0,
}


def extract_domain(url_or_host: str) -> str:
    """Extract lowercase hostname without leading 'www.'."""
    raw = (url_or_host or "").strip().lower()
    if "://" in raw:
        host = urlparse(raw).hostname or ""
    else:
        host = raw.split("/")[0].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    return host.rstrip(".")


def classify_referring_domain(domain_or_url: str) -> DomainAuthenticityType:
    """
    Classify a referring domain into `DomainAuthenticityType` (`gov`, `edu`, `wikipedia`,
    `news`, `blog`, `com`, `spam`, `other`).
    """
    host = extract_domain(domain_or_url)
    if not host:
        return DomainAuthenticityType.OTHER

    if any(kw in host for kw in SPAM_KEYWORDS) or any(host.endswith(tld) for tld in SPAM_TLDS):
        return DomainAuthenticityType.SPAM

    if any(host.endswith(suf) for suf in (".gov", ".gov.uk", ".gov.pk", ".mil")):
        return DomainAuthenticityType.GOV

    if any(host.endswith(suf) for suf in (".edu", ".edu.pk", ".ac.uk", ".ac.jp")):
        return DomainAuthenticityType.EDU

    if any(host == w or host.endswith("." + w) for w in ("wikipedia.org", "wikimedia.org", "wikidata.org")):
        return DomainAuthenticityType.WIKIPEDIA

    if any(host == n or host.endswith("." + n) for n in NEWS_DOMAINS) or host.startswith("news."):
        return DomainAuthenticityType.NEWS

    if any(host == b or host.endswith("." + b) for b in BLOG_DOMAINS) or host.startswith("blog."):
        return DomainAuthenticityType.BLOG

    if any(host.endswith(suf) for suf in (".com", ".org", ".net", ".io", ".ai", ".co", ".dev")):
        return DomainAuthenticityType.COM

    return DomainAuthenticityType.OTHER


class CommonCrawlBacklinkAnalyzer:
    """
    Queries CommonCrawl CDX index (or uses supplied/crawled backlink records when offline)
    to compute referring domain distribution, domain quality score, and competitor backlink gaps.
    """

    def __init__(
        self,
        cdx_endpoint: str = "https://index.commoncrawl.org/CC-MAIN-2024-10-index",
        timeout_sec: float = 8.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self.cdx_endpoint = cdx_endpoint.rstrip("/")
        self.timeout_sec = timeout_sec
        self.transport = transport

    def fetch_cdx_backlinks_for_url(
        self,
        target_url: str,
        limit: int = 50,
    ) -> List[BacklinkRecord]:
        """
        Query CommonCrawl CDX JSON lines endpoint for pages referencing `target_url` domain.
        Gracefully returns `[]` if offline or rate-limited.
        """
        domain = extract_domain(target_url)
        if not domain:
            return []

        query_url = f"{self.cdx_endpoint}?url=*.{quote_plus(domain)}/*&output=json&limit={int(limit)}"
        records: List[BacklinkRecord] = []
        try:
            with httpx.Client(timeout=self.timeout_sec, transport=self.transport) as client:
                resp = client.get(query_url)
                if resp.status_code != 200 or not resp.text.strip():
                    return []
                for line in resp.text.splitlines():
                    line_s = line.strip()
                    if not line_s:
                        continue
                    data = json.loads(line_s)
                    src_url = str(data.get("url", "")).strip()
                    if not src_url.startswith(("http://", "https://")):
                        continue
                    src_dom = extract_domain(src_url)
                    if not src_dom or src_dom == domain:
                        continue
                    dtype = classify_referring_domain(src_dom)
                    records.append(
                        BacklinkRecord(
                            source_url=src_url,
                            source_domain=src_dom,
                            target_url=target_url,
                            domain_type=dtype,
                            crawled_date=str(data.get("timestamp", ""))[:8] or None,
                        )
                    )
        except Exception:
            return []
        return records

    def analyze_backlinks(
        self,
        job_id: UUID,
        target_url: str,
        competitor_urls: Optional[Sequence[str]] = None,
        target_backlinks: Optional[Sequence[BacklinkRecord]] = None,
        competitor_backlinks_by_url: Optional[Dict[str, Sequence[BacklinkRecord]]] = None,
        crawled_pages: Optional[Sequence[PageData]] = None,
    ) -> BacklinkInsightsResult:
        """
        Produce `BacklinkInsightsResult` (`B-07`) for Page 9.
        """
        t_links: List[BacklinkRecord] = (
            list(target_backlinks)
            if target_backlinks is not None
            else self.fetch_cdx_backlinks_for_url(target_url)
        )

        # Fallback: derive cross-domain links from crawled_pages if CDX was offline and no records passed
        target_dom = extract_domain(target_url)
        if not t_links and crawled_pages:
            for p in crawled_pages:
                p_dom = extract_domain(p.url)
                for ext in p.external_links:
                    ext_dom = extract_domain(ext)
                    if ext_dom == target_dom and p_dom != target_dom:
                        t_links.append(
                            BacklinkRecord(
                                source_url=p.url,
                                source_domain=p_dom,
                                target_url=target_url,
                                domain_type=classify_referring_domain(p_dom),
                            )
                        )

        comp_map: Dict[str, List[BacklinkRecord]] = {}
        if competitor_backlinks_by_url is not None:
            for c_url, recs in competitor_backlinks_by_url.items():
                comp_map[c_url] = list(recs)
        elif competitor_urls:
            for c_url in competitor_urls:
                comp_map[c_url] = self.fetch_cdx_backlinks_for_url(c_url)

        dist: Dict[DomainAuthenticityType, int] = {t: 0 for t in DomainAuthenticityType}
        your_domain_counts: Counter[str] = Counter()
        domain_types: Dict[str, DomainAuthenticityType] = {}

        for rec in t_links:
            s_dom = extract_domain(rec.source_domain or rec.source_url)
            dtype = rec.domain_type or classify_referring_domain(s_dom)
            your_domain_counts[s_dom] += 1
            domain_types[s_dom] = dtype

        for s_dom, dtype in domain_types.items():
            dist[dtype] = dist.get(dtype, 0) + 1

        if domain_types:
            weights = [DOMAIN_TYPE_QUALITY_WEIGHTS[dt] for dt in domain_types.values()]
            quality_score = round(float(np.clip(np.mean(weights), 0.0, 100.0)), 2)
        else:
            quality_score = 0.0

        # Build CompetitorBacklinkGap rows
        comp_domain_links: Dict[str, Dict[str, int]] = defaultdict(dict)
        for c_url, recs in comp_map.items():
            c_dom_label = extract_domain(c_url) or c_url
            per_ref_counter: Counter[str] = Counter()
            for r in recs:
                r_dom = extract_domain(r.source_domain or r.source_url)
                if r_dom:
                    per_ref_counter[r_dom] += 1
                    if r_dom not in domain_types:
                        domain_types[r_dom] = r.domain_type or classify_referring_domain(r_dom)
            for r_dom, cnt in per_ref_counter.items():
                comp_domain_links[r_dom][c_dom_label] = cnt

        gaps: List[CompetitorBacklinkGap] = []
        for r_dom, c_counts in comp_domain_links.items():
            your_cnt = your_domain_counts.get(r_dom, 0)
            max_comp = max(c_counts.values()) if c_counts else 0
            delta = max_comp - your_cnt
            if delta > 0:
                dtype = domain_types.get(r_dom, classify_referring_domain(r_dom))
                gaps.append(
                    CompetitorBacklinkGap(
                        referring_domain=r_dom,
                        domain_type=dtype,
                        your_links=your_cnt,
                        competitor_links=dict(c_counts),
                        gap_delta=delta,
                    )
                )

        gaps.sort(
            key=lambda g: (
                -DOMAIN_TYPE_QUALITY_WEIGHTS.get(g.domain_type, 40.0),
                -g.gap_delta,
                g.referring_domain,
            )
        )

        return BacklinkInsightsResult(
            job_id=job_id,
            backlinks_found=len(t_links),
            referring_domains=len(your_domain_counts),
            domain_quality_score=quality_score,
            distribution_by_type=dist,
            competitor_gaps=gaps,
            evidence_label=EvidenceLabel.OBSERVED,
        )

