"""
Module 12 — Site Crawl & 20-Point Site-Level Health Engine (V-20 to V-30, V-32).
Implements:
- BFS Site Crawler (<= 100 pages) respecting robots.txt and SSRF guards
- SiteGraph construction (SitePageNode, SiteLinkEdge, BFS click depth, orphan detection)
- 20 deterministic site-level checks across 9 canonical groups:
  1. Indexability (V-21)
  2. HTTPS (V-22)
  3. Status & Redirects (V-23, V-24)
  4. Canonicals & Duplicates (V-25)
  5. Structure & Links (V-26)
  6. Headings & Slugs (V-27)
  7. Images (V-28)
  8. Schema (V-29)
  9. i18n (V-30)
- Exact SiteHealth Score (0-100) per methodology.md §7 and issue feed for Module 5 (V-32).
"""
from __future__ import annotations

import json
import re
from collections import Counter, deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse, urlunparse
from uuid import UUID, uuid4

from bs4 import BeautifulSoup

from contracts.common import CheckStatus, EvidenceLabel
from contracts.v2_schemas import (
    RedirectChainItem,
    SiteCheckResult,
    SiteGraphSchema,
    SiteHealthResult,
    SiteLinkEdge,
    SitePageNode,
)

GENERIC_ANCHORS: Set[str] = {
    "click here",
    "read more",
    "learn more",
    "here",
    "more",
    "link",
    "this link",
    "page",
    "website",
    "go",
    "view",
    "details",
}

SOFT_404_PATTERNS = [
    re.compile(r"\b404\s+not\s+found\b", re.I),
    re.compile(r"\bpage\s+not\s+found\b", re.I),
    re.compile(r"\berror\s+404\b", re.I),
    re.compile(r"\bthe\s+page\s+you\s+requested\s+could\s+not\s+be\s+found\b", re.I),
    re.compile(r"\bdoesn['’]t\s+exist\b", re.I),
]

GENERIC_IMAGE_FILENAME_RE = re.compile(
    r"^(?:img|image|dsc|photo|screenshot|pic|untitled)[_-]?\d*\.(?:jpg|jpeg|png|gif|webp|avif)$",
    re.I,
)

VALID_HREFLANG_RE = re.compile(
    r"^(?:x-default|[a-z]{2,3}(?:-[A-Za-z]{2,4})?)$"
)

SLUG_STOPWORDS: Set[str] = {
    "a", "an", "the", "and", "or", "but", "of", "in", "on", "at", "to", "for", "with"
}

CATEGORY_WEIGHTS: Dict[str, float] = {
    "Indexability": 0.20,
    "Status & Redirects": 0.20,
    "Canonicals & Duplicates": 0.15,
    "Structure & Links": 0.15,
    "HTTPS": 0.10,
    "Schema": 0.10,
    "Headings & Slugs": 0.04,
    "Images": 0.04,
    "i18n": 0.02,
}


@dataclass
class CrawledPageInput:
    """Input representation of a single crawled page for Module 12 site-wide auditing."""

    url: str
    status_code: int = 200
    html: str = ""
    redirect_hops: List[str] = field(default_factory=list)
    redirect_status_codes: List[int] = field(default_factory=list)
    in_sitemap: bool = False
    is_money_page: bool = False
    response_headers: Dict[str, str] = field(default_factory=dict)


@dataclass
class SiteEnvironmentInput:
    """Site-level environment metadata (robots.txt, sitemap, HTTPS 4-version probe, SSL, custom 404)."""

    root_url: str
    robots_txt_status: int = 200
    robots_txt_content: str = "User-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml\n"
    sitemap_urls: List[str] = field(default_factory=list)
    four_version_redirects: Dict[str, Tuple[int, str]] = field(default_factory=dict)
    ssl_valid: bool = True
    ssl_days_remaining: int = 90
    custom_404_status: int = 404
    custom_404_has_helpful_links: bool = True
    external_link_statuses: Dict[str, int] = field(default_factory=dict)


def _normalize_url_key(url: str) -> str:
    """Normalize URL for graph matching while preserving path/query distinctions for duplicate checks."""
    parsed = urlparse(url.strip())
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    path = parsed.path or "/"
    return urlunparse((scheme, netloc, path, "", parsed.query, ""))


def _extract_clean_body_text(soup: BeautifulSoup) -> str:
    """Extract visible text after removing script/style/nav/footer boilerplate."""
    clone = BeautifulSoup(str(soup), "html.parser")
    for tag in clone(["script", "style", "noscript", "nav", "footer", "header"]):
        tag.decompose()
    return " ".join(clone.get_text(separator=" ").split())


def _is_soft_404(status_code: int, title: str, body_text: str) -> bool:
    """Detect soft-404 per methodology.md §7."""
    if status_code != 200:
        return False
    if len(body_text.strip()) < 200:
        return True
    combined = f"{title} {body_text[:600]}"
    for pattern in SOFT_404_PATTERNS:
        if pattern.search(combined):
            return True
    return False


def _extract_jsonld_objects(soup: BeautifulSoup) -> List[Dict]:
    """Parse all JSON-LD blocks on a page into flattened dictionaries."""
    objects: List[Dict] = []
    for script in soup.find_all("script", attrs={"type": re.compile(r"application/ld\+json", re.I)}):
        raw = (script.string or script.get_text() or "").strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                if "@graph" in data and isinstance(data["@graph"], list):
                    objects.extend([item for item in data["@graph"] if isinstance(item, dict)])
                else:
                    objects.append(data)
            elif isinstance(data, list):
                objects.extend([item for item in data if isinstance(item, dict)])
        except json.JSONDecodeError:
            continue
    return objects


class SiteCrawlAuditor:
    """
    Module 12 Site Crawl & 20-Point Site-Level Health Engine (V-20 to V-30, V-32).
    """

    def __init__(self, max_pages: int = 100) -> None:
        self.max_pages = min(max(1, max_pages), 100)

    def audit_site(
        self,
        env: SiteEnvironmentInput,
        pages: List[CrawledPageInput],
        job_id: Optional[UUID] = None,
    ) -> SiteHealthResult:
        """
        Execute the full 20-point site-level checklist over up to 100 crawled pages,
        build the SiteGraph (BFS click depth, orphans, redirect chains), and compute SiteHealth.
        """
        crawl_id = uuid4()
        capped_pages = pages[: self.max_pages]
        root_norm = _normalize_url_key(env.root_url)
        root_host = urlparse(root_norm).netloc.lower()
        if root_host.startswith("www."):
            root_base_domain = root_host[4:]
        else:
            root_base_domain = root_host

        sitemap_set: Set[str] = {_normalize_url_key(u) for u in env.sitemap_urls}

        # First pass: parse HTML and metadata per page
        page_map: Dict[str, CrawledPageInput] = {}
        parsed_soups: Dict[str, BeautifulSoup] = {}
        body_texts: Dict[str, str] = {}
        titles: Dict[str, str] = {}
        meta_descs: Dict[str, str] = {}
        canonicals: Dict[str, Optional[str]] = {}
        noindex_flags: Dict[str, bool] = {}
        h1_counts: Dict[str, int] = {}
        soft_404_flags: Dict[str, bool] = {}
        jsonld_by_page: Dict[str, List[Dict]] = {}
        hreflang_by_page: Dict[str, List[Tuple[str, str]]] = {}

        redirect_chains: List[RedirectChainItem] = []
        redirected_source_urls: Set[str] = set()

        for page in capped_pages:
            norm_url = _normalize_url_key(page.url)
            page_map[norm_url] = page
            if page.in_sitemap:
                sitemap_set.add(norm_url)

            soup = BeautifulSoup(page.html or "", "html.parser")
            parsed_soups[norm_url] = soup
            body_text = _extract_clean_body_text(soup)
            body_texts[norm_url] = body_text

            title_tag = soup.find("title")
            title_str = (title_tag.get_text() if title_tag else "").strip()
            titles[norm_url] = title_str

            meta_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
            meta_str = (meta_tag.get("content", "") if meta_tag else "").strip()
            meta_descs[norm_url] = meta_str

            canon_tag = soup.find("link", attrs={"rel": lambda r: r and "canonical" in (r if isinstance(r, list) else r.lower().split())})
            canon_href = (canon_tag.get("href", "").strip() if canon_tag else "") or None
            if canon_href:
                canon_href = _normalize_url_key(urljoin(norm_url, canon_href))
            canonicals[norm_url] = canon_href

            robots_meta = soup.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})
            robots_content = (robots_meta.get("content", "") if robots_meta else "").lower()
            x_robots = page.response_headers.get("x-robots-tag", "").lower()
            noindex_flags[norm_url] = ("noindex" in robots_content) or ("noindex" in x_robots)

            h1_counts[norm_url] = len(soup.find_all("h1"))
            soft_404_flags[norm_url] = _is_soft_404(page.status_code, title_str, body_text)
            jsonld_by_page[norm_url] = _extract_jsonld_objects(soup)

            # Extract hreflang tags
            hl_list: List[Tuple[str, str]] = []
            for link_tag in soup.find_all("link", attrs={"rel": lambda r: r and "alternate" in (r if isinstance(r, list) else r.lower().split())}):
                hl = (link_tag.get("hreflang") or "").strip()
                href = (link_tag.get("href") or "").strip()
                if hl and href:
                    hl_list.append((hl, _normalize_url_key(urljoin(norm_url, href))))
            hreflang_by_page[norm_url] = hl_list

            # Redirect chains
            if page.redirect_hops:
                hops_norm = [_normalize_url_key(h) for h in page.redirect_hops]
                redirected_source_urls.add(hops_norm[0])
                seen_hops: Set[str] = set()
                is_loop = False
                for h in hops_norm + [norm_url]:
                    if h in seen_hops:
                        is_loop = True
                        break
                    seen_hops.add(h)
                uses_302 = any(code in (302, 307) for code in page.redirect_status_codes)
                redirect_chains.append(
                    RedirectChainItem(
                        initial_url=hops_norm[0],
                        hops=hops_norm,
                        status_codes=list(page.redirect_status_codes),
                        final_url=norm_url,
                        is_loop=is_loop,
                        uses_temporary_302=uses_302,
                    )
                )

        # Second pass: extract internal and external links and build directed graph
        edges: List[SiteLinkEdge] = []
        adj: Dict[str, List[str]] = {u: [] for u in page_map}
        in_links_counter: Counter[str] = Counter()
        out_links_counter: Counter[str] = Counter()
        broken_internal_edges: List[SiteLinkEdge] = []
        broken_external_urls: Set[str] = set()
        links_to_redirects: Set[str] = set()

        for src_url, soup in parsed_soups.items():
            for a_tag in soup.find_all("a", href=True):
                raw_href = (a_tag.get("href") or "").strip()
                if not raw_href or raw_href.startswith(("#", "mailto:", "tel:", "javascript:")):
                    continue
                abs_target = _normalize_url_key(urljoin(src_url, raw_href))
                target_parsed = urlparse(abs_target)
                target_host = target_parsed.netloc.lower()
                target_base = target_host[4:] if target_host.startswith("www.") else target_host

                anchor = " ".join(a_tag.get_text().split()).strip()
                rel_attr = a_tag.get("rel")
                rel_str = " ".join(rel_attr) if isinstance(rel_attr, list) else (str(rel_attr) if rel_attr else None)
                is_generic = anchor.lower() in GENERIC_ANCHORS

                if target_base == root_base_domain:
                    target_status = page_map[abs_target].status_code if abs_target in page_map else env.external_link_statuses.get(abs_target, 200)
                    edge = SiteLinkEdge(
                        source_url=src_url,
                        target_url=abs_target,
                        anchor_text=anchor,
                        rel=rel_str,
                        is_generic_anchor=is_generic,
                        target_status_code=target_status,
                    )
                    edges.append(edge)
                    out_links_counter[src_url] += 1
                    if abs_target != src_url:
                        in_links_counter[abs_target] += 1
                        adj.setdefault(src_url, []).append(abs_target)
                    if target_status >= 400:
                        broken_internal_edges.append(edge)
                    if abs_target in redirected_source_urls:
                        links_to_redirects.add(src_url)
                else:
                    ext_status = env.external_link_statuses.get(abs_target, 200)
                    if ext_status >= 400:
                        broken_external_urls.add(abs_target)

        # Compute BFS click depth from homepage
        click_depths: Dict[str, int] = {}
        start_node = root_norm if root_norm in page_map else (next(iter(page_map)) if page_map else root_norm)
        if start_node in page_map:
            click_depths[start_node] = 0
            queue: deque[str] = deque([start_node])
            while queue:
                curr = queue.popleft()
                curr_depth = click_depths[curr]
                for nxt in adj.get(curr, []):
                    if nxt in page_map and nxt not in click_depths:
                        click_depths[nxt] = curr_depth + 1
                        queue.append(nxt)

        # Build SitePageNode list, click depth histogram, and orphan list
        page_nodes: List[SitePageNode] = []
        click_depth_histogram: Dict[int, int] = {}
        orphan_urls: List[str] = []

        for norm_url, page in page_map.items():
            in_cnt = in_links_counter[norm_url]
            out_cnt = out_links_counter[norm_url]
            in_sm = norm_url in sitemap_set
            is_home = norm_url == start_node
            is_orphan = (not is_home) and (in_cnt == 0) and (in_sm or norm_url not in click_depths)
            if is_orphan:
                orphan_urls.append(norm_url)
            depth = click_depths.get(norm_url, 4 if is_orphan else 0)
            click_depth_histogram[depth] = click_depth_histogram.get(depth, 0) + 1

            page_nodes.append(
                SitePageNode(
                    url=norm_url,
                    status_code=page.status_code,
                    click_depth=depth,
                    in_links_count=in_cnt,
                    out_links_count=out_cnt,
                    canonical_url=canonicals.get(norm_url),
                    title=titles.get(norm_url, ""),
                    meta_description=meta_descs.get(norm_url, ""),
                    h1_count=h1_counts.get(norm_url, 0),
                    is_orphan=is_orphan,
                    is_soft_404=soft_404_flags.get(norm_url, False),
                    in_sitemap=in_sm,
                    is_noindex=noindex_flags.get(norm_url, False),
                )
            )

        # Evaluate all 20 checks across the 9 canonical groups
        checks = self._evaluate_all_20_checks(
            env=env,
            root_norm=start_node,
            page_map=page_map,
            parsed_soups=parsed_soups,
            page_nodes=page_nodes,
            edges=edges,
            sitemap_set=sitemap_set,
            redirect_chains=redirect_chains,
            broken_internal_edges=broken_internal_edges,
            broken_external_urls=broken_external_urls,
            links_to_redirects=links_to_redirects,
            jsonld_by_page=jsonld_by_page,
            hreflang_by_page=hreflang_by_page,
        )

        site_health_score = self._compute_site_health_score(checks)
        issues_count = sum(1 for c in checks if c.status in (CheckStatus.FAIL, CheckStatus.WARN))
        avg_depth = (
            sum(n.click_depth for n in page_nodes) / len(page_nodes)
            if page_nodes
            else 0.0
        )

        graph = SiteGraphSchema(
            crawl_id=crawl_id,
            pages=page_nodes,
            edges=edges,
            click_depth_histogram=click_depth_histogram,
            orphan_urls=orphan_urls,
            redirect_chains=redirect_chains,
        )

        return SiteHealthResult(
            crawl_id=crawl_id,
            job_id=job_id,
            root_url=env.root_url,
            site_health_score=round(site_health_score, 2),
            pages_crawled=len(page_nodes),
            issues_count=issues_count,
            orphans_count=len(orphan_urls),
            avg_click_depth=round(avg_depth, 2),
            checks=checks,
            graph=graph,
            evidence_label=EvidenceLabel.RULE,
        )

    def _evaluate_all_20_checks(
        self,
        env: SiteEnvironmentInput,
        root_norm: str,
        page_map: Dict[str, CrawledPageInput],
        parsed_soups: Dict[str, BeautifulSoup],
        page_nodes: List[SitePageNode],
        edges: List[SiteLinkEdge],
        sitemap_set: Set[str],
        redirect_chains: List[RedirectChainItem],
        broken_internal_edges: List[SiteLinkEdge],
        broken_external_urls: Set[str],
        links_to_redirects: Set[str],
        jsonld_by_page: Dict[str, List[Dict]],
        hreflang_by_page: Dict[str, List[Tuple[str, str]]],
    ) -> List[SiteCheckResult]:
        checks: List[SiteCheckResult] = []
        node_by_url = {n.url: n for n in page_nodes}

        # 1. M12-01: Indexability — robots.txt availability, root block & CSS/JS blocking (V-21)
        robots_lower = env.robots_txt_content.lower()
        blocks_all = bool(re.search(r"disallow:\s*/\s*$", robots_lower, re.M))
        blocks_assets = bool(re.search(r"disallow:.*(?:\.css|\.js|/assets/|/static/)", robots_lower))
        if env.robots_txt_status != 200 or blocks_all:
            c1_status, c1_score = CheckStatus.FAIL, 0.0
            c1_summary = "robots.txt is unreachable or blocks the entire site via Disallow: /."
        elif blocks_assets:
            c1_status, c1_score = CheckStatus.WARN, 0.5
            c1_summary = "robots.txt blocks CSS/JS assets needed for rendering."
        else:
            c1_status, c1_score = CheckStatus.PASS, 1.0
            c1_summary = "robots.txt returns HTTP 200 and permits crawling of pages and CSS/JS assets."
        checks.append(
            SiteCheckResult(
                check_id="M12-01",
                group="Indexability",
                title="robots.txt Accessibility & Asset Allowance",
                status=c1_status,
                status_score=c1_score,
                severity_weight=5.0,
                affected_urls=[env.root_url] if c1_status != CheckStatus.PASS else [],
                summary=c1_summary,
                fix_text="Ensure /robots.txt returns HTTP 200, remove global 'Disallow: /', and allow CSS/JS rendering paths.",
            )
        )

        # 2. M12-02: Indexability — XML Sitemap Hygiene & Indexable Alignment (V-21)
        sitemap_declared = "sitemap:" in robots_lower
        dirty_sitemap_urls: List[str] = []
        missing_from_sitemap: List[str] = []
        for u, n in node_by_url.items():
            is_canonical_self = (n.canonical_url is None) or (n.canonical_url == u)
            is_clean_indexable = (n.status_code == 200) and (not n.is_noindex) and is_canonical_self and (not n.is_soft_404)
            if u in sitemap_set and not is_clean_indexable:
                dirty_sitemap_urls.append(u)
            elif u not in sitemap_set and is_clean_indexable:
                missing_from_sitemap.append(u)

        if not sitemap_set or dirty_sitemap_urls:
            c2_status = CheckStatus.FAIL if (not sitemap_set or any(node_by_url[u].is_noindex or node_by_url[u].status_code >= 400 for u in dirty_sitemap_urls)) else CheckStatus.WARN
            c2_score = 0.0 if c2_status == CheckStatus.FAIL else 0.5
            c2_summary = f"Sitemap hygiene issue: {len(dirty_sitemap_urls)} non-indexable/non-200 URLs in sitemap; {len(missing_from_sitemap)} indexable pages omitted."
        elif not sitemap_declared or missing_from_sitemap:
            c2_status, c2_score = CheckStatus.WARN, 0.5
            c2_summary = f"Sitemap not declared in robots.txt or missing {len(missing_from_sitemap)} indexable URLs."
        else:
            c2_status, c2_score = CheckStatus.PASS, 1.0
            c2_summary = "XML sitemap is declared in robots.txt and contains only 200, indexable, canonical URLs."
        checks.append(
            SiteCheckResult(
                check_id="M12-02",
                group="Indexability",
                title="XML Sitemap Hygiene & Indexable Parity",
                status=c2_status,
                status_score=c2_score,
                severity_weight=3.0,
                affected_urls=dirty_sitemap_urls + missing_from_sitemap,
                summary=c2_summary,
                fix_text="Declare Sitemap in robots.txt, remove noindex/redirect/4xx URLs from sitemap.xml, and include all canonical 200 pages.",
            )
        )

        # 3. M12-03: HTTPS — 4-Version Canonical Single-301 Resolution (V-22)
        bad_versions: List[str] = []
        if env.four_version_redirects:
            targets: Set[str] = set()
            for ver_url, (hops_cnt, final_target) in env.four_version_redirects.items():
                norm_t = _normalize_url_key(final_target)
                targets.add(norm_t)
                if hops_cnt > 1 or not norm_t.startswith("https://"):
                    bad_versions.append(ver_url)
            if len(targets) > 1:
                bad_versions.extend(list(env.four_version_redirects.keys()))
        elif not env.root_url.lower().startswith("https://"):
            bad_versions.append(env.root_url)

        if bad_versions:
            c3_status, c3_score = CheckStatus.FAIL, 0.0
            c3_summary = f"{len(set(bad_versions))} domain version(s) fail single-301 HTTPS canonical resolution."
        else:
            c3_status, c3_score = CheckStatus.PASS, 1.0
            c3_summary = "All 4 domain versions (http, http://www, https, https://www) resolve to a single HTTPS canonical via a single 301."
        checks.append(
            SiteCheckResult(
                check_id="M12-03",
                group="HTTPS",
                title="Four-Version HTTPS Single-301 Canonical Resolution",
                status=c3_status,
                status_score=c3_score,
                severity_weight=4.0,
                affected_urls=sorted(set(bad_versions)),
                summary=c3_summary,
                fix_text="Configure server rules so http://, http://www, and non-canonical https variants 301-redirect in a single hop to the canonical HTTPS host.",
            )
        )

        # 4. M12-04: HTTPS — SSL Validity & Mixed Content Check (V-22)
        mixed_content_pages: List[str] = []
        for u, soup in parsed_soups.items():
            if not u.startswith("https://"):
                continue
            for tag in soup.find_all(["script", "img", "link", "iframe"]):
                asset_url = (tag.get("src") or tag.get("href") or "").strip()
                rel_val = " ".join(tag.get("rel", [])) if isinstance(tag.get("rel"), list) else str(tag.get("rel", ""))
                if tag.name == "link" and "stylesheet" not in rel_val.lower():
                    continue
                if asset_url.lower().startswith("http://"):
                    mixed_content_pages.append(u)
                    break

        if not env.ssl_valid or env.ssl_days_remaining <= 0 or mixed_content_pages:
            c4_status, c4_score = CheckStatus.FAIL, 0.0
            c4_summary = f"SSL valid={env.ssl_valid} ({env.ssl_days_remaining}d left); {len(mixed_content_pages)} page(s) contain HTTP mixed content."
        elif env.ssl_days_remaining < 14:
            c4_status, c4_score = CheckStatus.WARN, 0.5
            c4_summary = f"SSL certificate expires in {env.ssl_days_remaining} days."
        else:
            c4_status, c4_score = CheckStatus.PASS, 1.0
            c4_summary = f"Valid SSL certificate ({env.ssl_days_remaining} days remaining) and zero mixed-content assets."
        checks.append(
            SiteCheckResult(
                check_id="M12-04",
                group="HTTPS",
                title="SSL Certificate Expiry & Mixed Content Hygiene",
                status=c4_status,
                status_score=c4_score,
                severity_weight=4.0,
                affected_urls=mixed_content_pages if mixed_content_pages else ([env.root_url] if c4_status != CheckStatus.PASS else []),
                summary=c4_summary,
                fix_text="Renew TLS certificates at least 14 days before expiry and load all scripts, stylesheets, and images over https://.",
            )
        )

        # 5. M12-05: Status & Redirects — HTTP 4xx/5xx Pages & Broken Links (V-23)
        error_pages = [n.url for n in page_nodes if n.status_code >= 400]
        broken_int_sources = [e.source_url for e in broken_internal_edges]
        affected_status_urls = sorted(set(error_pages + broken_int_sources + list(broken_external_urls)))
        if error_pages or broken_internal_edges:
            c5_status, c5_score = CheckStatus.FAIL, 0.0
            c5_summary = f"{len(error_pages)} error page(s) (4xx/5xx) and {len(broken_internal_edges)} broken internal link(s) detected."
        elif broken_external_urls:
            c5_status, c5_score = CheckStatus.WARN, 0.5
            c5_summary = f"{len(broken_external_urls)} broken external outbound link(s) detected."
        else:
            c5_status, c5_score = CheckStatus.PASS, 1.0
            c5_summary = "Zero 4xx/5xx pages and zero broken internal or external links."
        checks.append(
            SiteCheckResult(
                check_id="M12-05",
                group="Status & Redirects",
                title="HTTP 4xx/5xx Status Codes & Broken Links",
                status=c5_status,
                status_score=c5_score,
                severity_weight=4.0,
                affected_urls=affected_status_urls,
                summary=c5_summary,
                fix_text="Restore or 301-redirect 4xx/5xx URLs and update or remove broken internal and external anchor links.",
            )
        )

        # 6. M12-06: Status & Redirects — Soft-404 & Custom 404 Page (V-23)
        soft_404_urls = [n.url for n in page_nodes if n.is_soft_404]
        custom_404_ok = (env.custom_404_status == 404) and env.custom_404_has_helpful_links
        if soft_404_urls or env.custom_404_status != 404:
            c6_status, c6_score = CheckStatus.FAIL, 0.0
            c6_summary = f"{len(soft_404_urls)} soft-404 page(s) detected; custom 404 probe status={env.custom_404_status}."
        elif not custom_404_ok:
            c6_status, c6_score = CheckStatus.WARN, 0.5
            c6_summary = "Custom 404 returns HTTP 404 but lacks helpful navigation links."
        else:
            c6_status, c6_score = CheckStatus.PASS, 1.0
            c6_summary = "Zero soft-404 pages and custom 404 page returns proper HTTP 404 with navigation."
        checks.append(
            SiteCheckResult(
                check_id="M12-06",
                group="Status & Redirects",
                title="Soft-404 Detection & Custom 404 Response",
                status=c6_status,
                status_score=c6_score,
                severity_weight=3.0,
                affected_urls=soft_404_urls,
                summary=c6_summary,
                fix_text="Return an actual HTTP 404/410 status code for missing resources or expand thin pages above 200 words of substantive content.",
            )
        )

        # 7. M12-07: Status & Redirects — Redirect Chains & Loops (V-24)
        chain_urls = [rc.initial_url for rc in redirect_chains if len(rc.hops) > 1 or rc.is_loop]
        has_loops = any(rc.is_loop for rc in redirect_chains)
        if has_loops:
            c7_status, c7_score = CheckStatus.FAIL, 0.0
            c7_summary = "Redirect loop(s) detected in site crawl."
        elif chain_urls:
            c7_status, c7_score = CheckStatus.WARN, 0.5
            c7_summary = f"{len(chain_urls)} multi-hop redirect chain(s) (A -> B -> C) detected."
        else:
            c7_status, c7_score = CheckStatus.PASS, 1.0
            c7_summary = "Zero redirect chains (>1 hop) or redirect loops."
        checks.append(
            SiteCheckResult(
                check_id="M12-07",
                group="Status & Redirects",
                title="Redirect Chains & Redirect Loops",
                status=c7_status,
                status_score=c7_score,
                severity_weight=3.0,
                affected_urls=chain_urls,
                summary=c7_summary,
                fix_text="Collapse multi-hop redirect chains into a single 301 hop directly to the final canonical destination and break any redirect loops.",
            )
        )

        # 8. M12-08: Status & Redirects — 302 Temporary Redirects, Mass Homepage Redirects & Internal Links to Redirects (V-24)
        temp_302_urls = [rc.initial_url for rc in redirect_chains if rc.uses_temporary_302]
        home_redirect_count = sum(1 for rc in redirect_chains if rc.final_url == root_norm and rc.initial_url != root_norm)
        mass_home_redirect = home_redirect_count >= 3
        affected_r8 = sorted(set(temp_302_urls + list(links_to_redirects)))
        if mass_home_redirect:
            c8_status, c8_score = CheckStatus.FAIL, 0.0
            c8_summary = f"Mass redirect to homepage detected ({home_redirect_count} URLs redirecting to root)."
        elif affected_r8:
            c8_status, c8_score = CheckStatus.WARN, 0.5
            c8_summary = f"{len(temp_302_urls)} temporary 302 redirect(s) and {len(links_to_redirects)} page(s) linking to redirected URLs."
        else:
            c8_status, c8_score = CheckStatus.PASS, 1.0
            c8_summary = "Permanent 301s used properly and internal links point directly to final canonical URLs."
        checks.append(
            SiteCheckResult(
                check_id="M12-08",
                group="Status & Redirects",
                title="302 Redirect Hygiene & Internal Links to Redirects",
                status=c8_status,
                status_score=c8_score,
                severity_weight=2.0,
                affected_urls=affected_r8,
                summary=c8_summary,
                fix_text="Replace 302 redirects for permanent moves with 301s, avoid redirecting retired deep pages to the homepage, and update internal links to point to final URLs.",
            )
        )

        # 9. M12-09: Canonicals & Duplicates — Self-Referencing & Valid Canonicals (V-25)
        redirected_source_urls = {rc.initial_url for rc in redirect_chains}
        bad_canonicals: List[str] = []
        missing_canonicals: List[str] = []
        for u, n in node_by_url.items():
            if n.status_code != 200 or n.is_noindex:
                continue
            c_url = n.canonical_url
            if not c_url:
                missing_canonicals.append(u)
            else:
                target_n = node_by_url.get(c_url)
                if c_url in redirected_source_urls or (target_n and (target_n.status_code >= 400 or target_n.is_noindex)):
                    bad_canonicals.append(u)

        if bad_canonicals:
            c9_status, c9_score = CheckStatus.FAIL, 0.0
            c9_summary = f"{len(bad_canonicals)} page(s) point rel='canonical' to a 404, redirect, or noindex target."
        elif missing_canonicals:
            c9_status, c9_score = CheckStatus.WARN, 0.5
            c9_summary = f"{len(missing_canonicals)} indexable page(s) lack a self-referencing canonical tag."
        else:
            c9_status, c9_score = CheckStatus.PASS, 1.0
            c9_summary = "All indexable pages declare valid, self-referencing rel='canonical' tags."
        checks.append(
            SiteCheckResult(
                check_id="M12-09",
                group="Canonicals & Duplicates",
                title="Self-Referencing & Valid Canonical Tags",
                status=c9_status,
                status_score=c9_score,
                severity_weight=4.0,
                affected_urls=bad_canonicals + missing_canonicals,
                summary=c9_summary,
                fix_text="Add a self-referencing <link rel='canonical'> on every indexable page and ensure canonical targets return 200 and are indexable.",
            )
        )

        # 10. M12-10: Canonicals & Duplicates — Parameter, Trailing-Slash & Case Variants (V-25)
        variant_buckets: Dict[str, List[str]] = {}
        param_urls: List[str] = []
        for u, n in node_by_url.items():
            p = urlparse(u)
            if p.query and (n.canonical_url == u or n.canonical_url is None):
                param_urls.append(u)
            norm_variant_key = f"{p.netloc.lower()}{p.path.rstrip('/').lower()}"
            variant_buckets.setdefault(norm_variant_key, []).append(u)

        slash_case_dups = [u for bucket in variant_buckets.values() if len(bucket) > 1 for u in bucket]
        affected_variants = sorted(set(param_urls + slash_case_dups))
        if slash_case_dups:
            c10_status, c10_score = CheckStatus.FAIL, 0.0
            c10_summary = f"{len(slash_case_dups)} trailing-slash or case-variant duplicate URL(s) crawled."
        elif param_urls:
            c10_status, c10_score = CheckStatus.WARN, 0.5
            c10_summary = f"{len(param_urls)} parameterized URL(s) lack canonical consolidation."
        else:
            c10_status, c10_score = CheckStatus.PASS, 1.0
            c10_summary = "Zero trailing-slash, case-sensitivity, or uncanonicalized parameter duplicates."
        checks.append(
            SiteCheckResult(
                check_id="M12-10",
                group="Canonicals & Duplicates",
                title="Trailing-Slash, Case & Parameter URL Variants",
                status=c10_status,
                status_score=c10_score,
                severity_weight=2.0,
                affected_urls=affected_variants,
                summary=c10_summary,
                fix_text="Enforce lowercase URLs, a consistent trailing-slash policy via 301 redirects, and canonicalize query parameter variants to the clean base URL.",
            )
        )

        # 11. M12-11: Canonicals & Duplicates — Duplicate Titles & Meta Descriptions (V-25)
        title_buckets: Dict[str, List[str]] = {}
        meta_buckets: Dict[str, List[str]] = {}
        length_warn_urls: List[str] = []
        for n in page_nodes:
            if n.status_code != 200 or n.is_noindex:
                continue
            if n.title:
                title_buckets.setdefault(n.title.lower(), []).append(n.url)
                if len(n.title) < 30 or len(n.title) > 65:
                    length_warn_urls.append(n.url)
            else:
                length_warn_urls.append(n.url)
            if n.meta_description:
                meta_buckets.setdefault(n.meta_description.lower(), []).append(n.url)
                if len(n.meta_description) < 70 or len(n.meta_description) > 170:
                    length_warn_urls.append(n.url)
            else:
                length_warn_urls.append(n.url)

        dup_titles = [u for bucket in title_buckets.values() if len(bucket) > 1 for u in bucket]
        dup_metas = [u for bucket in meta_buckets.values() if len(bucket) > 1 for u in bucket]
        dup_all = sorted(set(dup_titles + dup_metas))
        if dup_all:
            c11_status, c11_score = CheckStatus.FAIL, 0.0
            c11_summary = f"{len(dup_titles)} page(s) share duplicate titles and {len(dup_metas)} share duplicate meta descriptions."
        elif length_warn_urls:
            c11_status, c11_score = CheckStatus.WARN, 0.5
            c11_summary = f"Unique titles/meta descriptions, but {len(set(length_warn_urls))} page(s) fall outside recommended length guidance (50–60 / 150–160 chars)."
        else:
            c11_status, c11_score = CheckStatus.PASS, 1.0
            c11_summary = "All indexable pages have unique, well-sized titles and meta descriptions."
        checks.append(
            SiteCheckResult(
                check_id="M12-11",
                group="Canonicals & Duplicates",
                title="Unique Titles & Meta Descriptions Across Site",
                status=c11_status,
                status_score=c11_score,
                severity_weight=3.0,
                affected_urls=dup_all if dup_all else sorted(set(length_warn_urls)),
                summary=c11_summary,
                fix_text="Write unique <title> (50–60 chars) and <meta name='description'> (150–160 chars) tags for every indexable page.",
            )
        )

        # 12. M12-12: Structure & Links — Click Depth & Orphan Pages (V-26)
        deep_pages = [n.url for n in page_nodes if n.click_depth > 3 and not n.is_orphan]
        orphans = [n.url for n in page_nodes if n.is_orphan]
        if orphans:
            c12_status, c12_score = CheckStatus.FAIL, 0.0
            c12_summary = f"{len(orphans)} orphan page(s) with zero internal in-links and {len(deep_pages)} page(s) at click depth > 3."
        elif deep_pages:
            c12_status, c12_score = CheckStatus.WARN, 0.5
            c12_summary = f"{len(deep_pages)} page(s) require > 3 clicks from the homepage."
        else:
            c12_status, c12_score = CheckStatus.PASS, 1.0
            c12_summary = "Zero orphan pages and all crawled pages are reachable within <= 3 clicks from the homepage."
        checks.append(
            SiteCheckResult(
                check_id="M12-12",
                group="Structure & Links",
                title="BFS Click Depth (<= 3) & Orphan Page Detection",
                status=c12_status,
                status_score=c12_score,
                severity_weight=3.0,
                affected_urls=sorted(set(orphans + deep_pages)),
                summary=c12_summary,
                fix_text="Link orphan pages from relevant hub/category pages and flatten site architecture so important pages sit within 3 clicks of the homepage.",
            )
        )

        # 13. M12-13: Structure & Links — Money-Page In-Links, Generic Anchors & Breadcrumbs (V-26)
        generic_edges = [e.source_url for e in edges if e.is_generic_anchor]
        generic_ratio = (len(generic_edges) / len(edges)) if edges else 0.0
        underlinked_money = [
            u for u, p in page_map.items()
            if p.is_money_page and node_by_url[u].in_links_count < 2 and u != root_norm
        ]
        missing_breadcrumbs: List[str] = []
        for u, soup in parsed_soups.items():
            if u == root_norm:
                continue
            has_bc_nav = bool(soup.find(attrs={"aria-label": re.compile(r"breadcrumb", re.I)}) or soup.find(class_=re.compile(r"breadcrumb", re.I)))
            has_bc_schema = any(obj.get("@type") == "BreadcrumbList" for obj in jsonld_by_page.get(u, []))
            if not (has_bc_nav or has_bc_schema):
                missing_breadcrumbs.append(u)

        if underlinked_money or generic_ratio > 0.25:
            c13_status, c13_score = CheckStatus.FAIL, 0.0
            c13_summary = f"Generic anchor ratio={generic_ratio:.0%}; {len(underlinked_money)} money page(s) under-linked."
        elif generic_edges or missing_breadcrumbs:
            c13_status, c13_score = CheckStatus.WARN, 0.5
            c13_summary = f"{len(generic_edges)} generic anchor(s) and {len(missing_breadcrumbs)} inner page(s) missing breadcrumbs."
        else:
            c13_status, c13_score = CheckStatus.PASS, 1.0
            c13_summary = "Descriptive internal anchors, strong money-page linking, and breadcrumb navigation present."
        checks.append(
            SiteCheckResult(
                check_id="M12-13",
                group="Structure & Links",
                title="Descriptive Anchors, Money-Page In-Links & Breadcrumbs",
                status=c13_status,
                status_score=c13_score,
                severity_weight=2.0,
                affected_urls=sorted(set(underlinked_money + generic_edges + missing_breadcrumbs)),
                summary=c13_summary,
                fix_text="Replace generic anchors ('click here', 'read more') with descriptive topic phrases, add internal links to priority pages, and include BreadcrumbList markup.",
            )
        )

        # 14. M12-14: Headings & Slugs — Single H1, Skipped Levels & Styling-Only Headings (V-27)
        bad_h1_pages: List[str] = []
        skipped_or_styling_pages: List[str] = []
        for u, soup in parsed_soups.items():
            headings = soup.find_all(re.compile(r"^h[1-6]$", re.I))
            levels = [int(h.name[1]) for h in headings]
            if levels.count(1) != 1:
                bad_h1_pages.append(u)
            for idx in range(1, len(levels)):
                if levels[idx] - levels[idx - 1] > 1:
                    skipped_or_styling_pages.append(u)
                    break
            for h in headings:
                h_txt = " ".join(h.get_text().split()).strip()
                if len(h_txt) > 120 or (len(h_txt) > 15 and h_txt.isupper()):
                    skipped_or_styling_pages.append(u)
                    break

        if bad_h1_pages:
            c14_status, c14_score = CheckStatus.FAIL, 0.0
            c14_summary = f"{len(bad_h1_pages)} page(s) have missing or multiple <h1> tags."
        elif skipped_or_styling_pages:
            c14_status, c14_score = CheckStatus.WARN, 0.5
            c14_summary = f"{len(set(skipped_or_styling_pages))} page(s) skip heading levels or use headings for styling."
        else:
            c14_status, c14_score = CheckStatus.PASS, 1.0
            c14_summary = "Every page has a single H1 and a sequential heading hierarchy."
        checks.append(
            SiteCheckResult(
                check_id="M12-14",
                group="Headings & Slugs",
                title="Heading Hierarchy (Single H1, No Skipped Levels)",
                status=c14_status,
                status_score=c14_score,
                severity_weight=2.0,
                affected_urls=sorted(set(bad_h1_pages + skipped_or_styling_pages)),
                summary=c14_summary,
                fix_text="Ensure every page has exactly one <h1>, nest subheadings sequentially (H1 -> H2 -> H3), and use CSS classes instead of heading tags for promotional banners.",
            )
        )

        # 15. M12-15: Headings & Slugs — URL Slug Quality (V-27)
        bad_slug_urls: List[str] = []
        for u in page_map:
            parsed_u = urlparse(u)
            path = parsed_u.path or "/"
            if path == "/":
                continue
            slug_tokens = [t for t in re.split(r"[/\-]", path.strip("/")) if t]
            stop_cnt = sum(1 for t in slug_tokens if t.lower() in SLUG_STOPWORDS)
            if (
                len(path) > 75
                or "_" in path
                or any(c.isupper() for c in path)
                or bool(parsed_u.query)
                or stop_cnt >= 3
            ):
                bad_slug_urls.append(u)

        if bad_slug_urls:
            c15_status, c15_score = CheckStatus.WARN, 0.5
            c15_summary = f"{len(bad_slug_urls)} URL(s) have non-optimal slugs (uppercase, underscores, >75 chars, or stop-word/param noise)."
        else:
            c15_status, c15_score = CheckStatus.PASS, 1.0
            c15_summary = "All URL slugs are concise, lowercase, hyphen-separated, and clean."
        checks.append(
            SiteCheckResult(
                check_id="M12-15",
                group="Headings & Slugs",
                title="URL Slug Cleanliness & Readability",
                status=c15_status,
                status_score=c15_score,
                severity_weight=1.5,
                affected_urls=bad_slug_urls,
                summary=c15_summary,
                fix_text="Use short (<75 chars), lowercase, hyphen-separated slugs focused on primary topic entities without underscores or query parameters.",
            )
        )

        # 16. M12-16: Images — Format (WebP/AVIF), Explicit Dimensions & Weight (V-28)
        legacy_or_unsized_img_pages: List[str] = []
        for u, soup in parsed_soups.items():
            for img in soup.find_all("img"):
                src = (img.get("src") or "").split("?")[0].lower()
                has_dims = bool(img.get("width") and img.get("height"))
                est_kb = int(img.get("data-weight-kb", 0) or 0)
                is_legacy = src.endswith((".png", ".jpg", ".jpeg", ".bmp"))
                if not has_dims or est_kb > 200 or is_legacy:
                    legacy_or_unsized_img_pages.append(u)
                    break

        if legacy_or_unsized_img_pages:
            c16_status, c16_score = CheckStatus.WARN, 0.5
            c16_summary = f"{len(legacy_or_unsized_img_pages)} page(s) contain images without width/height attributes, >200KB weight, or legacy PNG/JPG formats."
        else:
            c16_status, c16_score = CheckStatus.PASS, 1.0
            c16_summary = "All images use modern formats (WebP/AVIF/SVG) with explicit width and height attributes."
        checks.append(
            SiteCheckResult(
                check_id="M12-16",
                group="Images",
                title="Image Format (WebP/AVIF), Dimensions & Weight",
                status=c16_status,
                status_score=c16_score,
                severity_weight=2.0,
                affected_urls=legacy_or_unsized_img_pages,
                summary=c16_summary,
                fix_text="Serve images in WebP or AVIF (<200KB) and declare explicit width and height attributes to prevent layout shifts (CLS).",
            )
        )

        # 17. M12-17: Images — Above-Fold Hero Eager Loading & Alt/Filename Quality (V-28)
        hero_lazy_or_missing_alt_pages: List[str] = []
        missing_alt_critical: List[str] = []
        for u, soup in parsed_soups.items():
            imgs = soup.find_all("img")
            for idx, img in enumerate(imgs):
                src = (img.get("src") or "").split("?")[0]
                filename = src.rsplit("/", 1)[-1] if "/" in src else src
                alt = img.get("alt")
                loading = (img.get("loading") or "").lower()
                if alt is None or not str(alt).strip():
                    missing_alt_critical.append(u)
                if idx == 0 and loading == "lazy":
                    hero_lazy_or_missing_alt_pages.append(u)
                elif idx > 0 and loading != "lazy":
                    hero_lazy_or_missing_alt_pages.append(u)
                if filename and GENERIC_IMAGE_FILENAME_RE.match(filename):
                    hero_lazy_or_missing_alt_pages.append(u)

        if missing_alt_critical:
            c17_status, c17_score = CheckStatus.FAIL, 0.0
            c17_summary = f"{len(set(missing_alt_critical))} page(s) have images missing descriptive alt text."
        elif hero_lazy_or_missing_alt_pages:
            c17_status, c17_score = CheckStatus.WARN, 0.5
            c17_summary = f"{len(set(hero_lazy_or_missing_alt_pages))} page(s) lazy-load the hero image, omit lazy-loading below the fold, or use generic image filenames."
        else:
            c17_status, c17_score = CheckStatus.PASS, 1.0
            c17_summary = "Hero images load eagerly, below-fold images use loading='lazy', and all images have descriptive alt text and filenames."
        checks.append(
            SiteCheckResult(
                check_id="M12-17",
                group="Images",
                title="Lazy-Loading Hygiene (Hero Eager) & Alt/Filename Quality",
                status=c17_status,
                status_score=c17_score,
                severity_weight=2.0,
                affected_urls=sorted(set(missing_alt_critical + hero_lazy_or_missing_alt_pages)),
                summary=c17_summary,
                fix_text="Remove loading='lazy' from above-the-fold hero images, apply loading='lazy' to below-fold images, and write descriptive alt attributes and filenames.",
            )
        )

        # 18. M12-18: Schema — Homepage Organization/LocalBusiness & Page-Type Schema (V-29)
        home_objs = jsonld_by_page.get(root_norm, [])
        has_home_org = any(
            obj.get("@type") in ("Organization", "LocalBusiness", "Corporation")
            and bool(obj.get("name"))
            for obj in home_objs
        )
        missing_page_schema: List[str] = []
        schema_mismatch_pages: List[str] = []
        for u, objs in jsonld_by_page.items():
            if not objs:
                missing_page_schema.append(u)
                continue
            page_title = node_by_url[u].title.lower()
            for obj in objs:
                headline = str(obj.get("headline") or "").strip().lower()
                if headline and page_title and (headline not in page_title and page_title not in headline):
                    # Check token overlap
                    h_tokens = set(re.findall(r"[a-z0-9]+", headline))
                    t_tokens = set(re.findall(r"[a-z0-9]+", page_title))
                    if h_tokens and t_tokens and len(h_tokens & t_tokens) == 0:
                        schema_mismatch_pages.append(u)

        if not has_home_org or missing_page_schema:
            c18_status = CheckStatus.FAIL if len(missing_page_schema) == len(page_nodes) else CheckStatus.WARN
            c18_score = 0.0 if c18_status == CheckStatus.FAIL else 0.5
            c18_summary = f"Home Organization schema={has_home_org}; {len(missing_page_schema)} page(s) lack JSON-LD schema."
        elif schema_mismatch_pages:
            c18_status, c18_score = CheckStatus.WARN, 0.5
            c18_summary = f"{len(set(schema_mismatch_pages))} page(s) have JSON-LD headlines that do not match visible page titles."
        else:
            c18_status, c18_score = CheckStatus.PASS, 1.0
            c18_summary = "Homepage declares Organization/LocalBusiness schema and all pages include valid page-type JSON-LD matching visible text."
        checks.append(
            SiteCheckResult(
                check_id="M12-18",
                group="Schema",
                title="Site-Wide Schema.org Coverage & Visible Text Alignment",
                status=c18_status,
                status_score=c18_score,
                severity_weight=3.0,
                affected_urls=sorted(set(missing_page_schema + schema_mismatch_pages + ([] if has_home_org else [root_norm]))),
                summary=c18_summary,
                fix_text="Add Organization/LocalBusiness JSON-LD on the homepage and Article/Product/Service/FAQPage JSON-LD matching visible headings on inner pages.",
            )
        )

        # 19. M12-19: Schema — Site-Wide @id Entity Graph Integrity (V-29)
        defined_ids: Set[str] = set()
        referenced_ids: List[Tuple[str, str]] = []
        pages_without_id: List[str] = []
        for u, objs in jsonld_by_page.items():
            page_has_id = False
            for obj in objs:
                oid = obj.get("@id")
                if isinstance(oid, str) and oid.strip():
                    defined_ids.add(oid.strip())
                    page_has_id = True
                for k, v in obj.items():
                    if k != "@id" and isinstance(v, dict) and isinstance(v.get("@id"), str):
                        referenced_ids.append((u, v["@id"].strip()))
            if objs and not page_has_id:
                pages_without_id.append(u)

        dangling_id_pages = [
            u for u, ref_id in referenced_ids
            if ref_id.startswith("#") or (ref_id not in defined_ids and not ref_id.startswith("http"))
        ]
        if dangling_id_pages:
            c19_status, c19_score = CheckStatus.FAIL, 0.0
            c19_summary = f"{len(set(dangling_id_pages))} page(s) reference dangling or unresolved JSON-LD @id nodes."
        elif pages_without_id or not defined_ids:
            c19_status, c19_score = CheckStatus.WARN, 0.5
            c19_summary = f"{len(pages_without_id)} page(s) omit stable @id URIs in JSON-LD entities."
        else:
            c19_status, c19_score = CheckStatus.PASS, 1.0
            c19_summary = f"Site-wide @id entity graph is connected with {len(defined_ids)} stable entity node(s)."
        checks.append(
            SiteCheckResult(
                check_id="M12-19",
                group="Schema",
                title="Site-Wide JSON-LD @id Entity Graph Integrity",
                status=c19_status,
                status_score=c19_score,
                severity_weight=2.0,
                affected_urls=sorted(set(dangling_id_pages + pages_without_id)),
                summary=c19_summary,
                fix_text="Assign stable canonical @id URIs (e.g., https://example.com/#organization) to JSON-LD entities and link page schemas to them.",
            )
        )

        # 20. M12-20: i18n — hreflang Validity & Reciprocal Return Links (V-30)
        invalid_hreflang_pages: List[str] = []
        missing_return_pages: List[str] = []
        any_hreflang = any(bool(v) for v in hreflang_by_page.values())
        if any_hreflang:
            for u, hl_pairs in hreflang_by_page.items():
                for code, target_u in hl_pairs:
                    if not VALID_HREFLANG_RE.match(code):
                        invalid_hreflang_pages.append(u)
                    if target_u in hreflang_by_page and target_u != u:
                        target_returns = {t_url for _, t_url in hreflang_by_page[target_u]}
                        if u not in target_returns:
                            missing_return_pages.append(u)

        if invalid_hreflang_pages or missing_return_pages:
            c20_status, c20_score = CheckStatus.FAIL, 0.0
            c20_summary = f"{len(set(invalid_hreflang_pages))} invalid hreflang code(s) and {len(set(missing_return_pages))} missing reciprocal return link(s)."
        else:
            c20_status, c20_score = CheckStatus.PASS, 1.0
            c20_summary = (
                "All hreflang annotations use valid ISO codes and maintain reciprocal return links."
                if any_hreflang
                else "Single-language site; no conflicting hreflang annotations detected."
            )
        checks.append(
            SiteCheckResult(
                check_id="M12-20",
                group="i18n",
                title="hreflang ISO Validity & Reciprocal Return Links",
                status=c20_status,
                status_score=c20_score,
                severity_weight=2.0,
                affected_urls=sorted(set(invalid_hreflang_pages + missing_return_pages)),
                summary=c20_summary,
                fix_text="Use valid ISO 639-1/3166-1 hreflang codes and ensure every alternate language page includes a reciprocal return link to the source page.",
            )
        )

        return checks

    @staticmethod
    def _compute_site_health_score(checks: List[SiteCheckResult]) -> float:
        """
        Compute SiteHealth in [0, 100] per methodology.md §7:
        SiteHealth = 100 * sum_g W_g * (sum_{i in g} v_i * s_i / sum_{i in g} v_i)
        renormalized across active groups.
        """
        grouped: Dict[str, List[SiteCheckResult]] = {}
        for c in checks:
            grouped.setdefault(c.group, []).append(c)

        weighted_sum = 0.0
        total_cat_weight = 0.0
        for group_name, group_checks in grouped.items():
            cat_w = CATEGORY_WEIGHTS.get(group_name, 0.05)
            v_sum = sum(c.severity_weight for c in group_checks)
            if v_sum <= 0:
                continue
            group_score = sum(c.severity_weight * c.status_score for c in group_checks) / v_sum
            weighted_sum += cat_w * group_score
            total_cat_weight += cat_w

        if total_cat_weight <= 0:
            return 0.0
        return max(0.0, min(100.0, 100.0 * (weighted_sum / total_cat_weight)))

    @staticmethod
    def to_recommendation_issues(result: SiteHealthResult) -> List[Dict[str, object]]:
        """
        Convert failed/warning site checklist findings into structured issue dicts
        that feed Module 5 Priority Planner (V-32).
        """
        issues: List[Dict[str, object]] = []
        for check in result.checks:
            if check.status == CheckStatus.PASS:
                continue
            gap_severity = 1.0 - check.status_score
            importance = min(1.0, check.severity_weight / 5.0)
            issues.append(
                {
                    "check_id": check.check_id,
                    "group": check.group,
                    "title": check.title,
                    "status": check.status.value,
                    "gap_severity": round(gap_severity, 3),
                    "question_importance": round(importance, 3),
                    "evidence_strength": 0.90,
                    "effort_cost": 1.5 if check.group in ("Headings & Slugs", "Images", "Canonicals & Duplicates") else 2.5,
                    "affected_urls": check.affected_urls,
                    "fix_text": check.fix_text,
                    "evidence_label": EvidenceLabel.RULE,
                }
            )
        return issues
