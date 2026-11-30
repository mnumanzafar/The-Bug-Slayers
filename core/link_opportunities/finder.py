"""
Module 8 (B-08): Link-Building & Citation Opportunity Finder.
Detects:
  1. Broken outbound links (HTTP 404/410/5xx) on competitor pages via `httpx` HEAD/GET probes
  2. Resource page, unlinked mention, digital PR, and guest contribution opportunities
  3. Spam/link-scheme warnings to avoid
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence
from uuid import UUID

import httpx

from contracts.common import DomainAuthenticityType
from contracts.core_schemas import (
    BrokenLinkOpportunity,
    CitationOpportunity,
    LinkBuildingResult,
    PageData,
)
from core.backlinks.cdx_analyzer import classify_referring_domain, extract_domain

RESOURCE_KEYWORDS = re.compile(
    r"\b(?:resources|further\s+reading|recommended\s+tools|useful\s+links|curated\s+list|"
    r"reference\s+guide|awesome\s+list|industry\s+benchmarks)\b",
    re.IGNORECASE,
)

GUEST_KEYWORDS = re.compile(
    r"\b(?:write\s+for\s+us|guest\s+post|contribute\s+an\s+article|editorial\s+guidelines|"
    r"submit\s+a\s+story|community\s+contributors)\b",
    re.IGNORECASE,
)


class LinkOpportunityFinder:
    """
    Identifies ethical white-hat link-building and AI citation opportunities (`B-08`).
    """

    def __init__(
        self,
        timeout_sec: float = 5.0,
        max_links_per_competitor: int = 15,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self.timeout_sec = timeout_sec
        self.max_links_per_competitor = max(1, int(max_links_per_competitor))
        self.transport = transport

    def _probe_url_status(self, client: httpx.Client, url: str) -> Optional[int]:
        """Probe a URL with HEAD (falling back to GET on 405) and return HTTP status code."""
        try:
            resp = client.head(url, follow_redirects=True)
            if resp.status_code == 405:
                resp = client.get(url, follow_redirects=True)
            return int(resp.status_code)
        except Exception:
            return None

    def find_opportunities(
        self,
        job_id: UUID,
        target_page: PageData,
        competitor_pages: Sequence[PageData],
        topic: str = "",
        precomputed_link_statuses: Optional[Dict[str, int]] = None,
    ) -> LinkBuildingResult:
        """
        Scan competitor pages for broken outbound links (`BrokenLinkOpportunity`) and
        resource/citation/digital-PR opportunities (`CitationOpportunity`).
        """
        broken_opps: List[BrokenLinkOpportunity] = []
        citation_opps: List[CitationOpportunity] = []
        avoid_warnings: List[str] = [
            "Avoid paid link exchanges, PBNs, and automated directory submissions (.xyz/.top/.biz link farms) which trigger search & AI trust penalties."
        ]

        target_domain = extract_domain(target_page.url)
        target_brand = target_domain.split(".")[0] if target_domain else ""
        target_sections = (
            target_page.h2_tags
            or target_page.h1_tags
            or [target_page.title or topic or "Main Guide Section"]
        )
        default_replacement = target_sections[0]

        status_map = dict(precomputed_link_statuses or {})

        with httpx.Client(timeout=self.timeout_sec, transport=self.transport) as client:
            for comp in competitor_pages:
                comp_dom = extract_domain(comp.url)
                if classify_referring_domain(comp_dom) == DomainAuthenticityType.SPAM:
                    avoid_warnings.append(
                        f"Skip outreach to low-trust domain '{comp_dom}' (classified as SPAM)."
                    )
                    continue

                # 1. Check outbound links on competitor page for 404/410 broken links
                anchor_by_href: Dict[str, str] = {
                    item.href: item.anchor_text
                    for item in comp.internal_link_items
                    if item.href
                }
                outbound_candidates = list(comp.external_links)[: self.max_links_per_competitor]

                for ext_url in outbound_candidates:
                    if not ext_url.startswith(("http://", "https://")):
                        continue
                    code = (
                        status_map[ext_url]
                        if ext_url in status_map
                        else self._probe_url_status(client, ext_url)
                    )
                    if code is not None:
                        status_map[ext_url] = code
                    if code is not None and (code in {404, 410} or code >= 500):
                        anchor = anchor_by_href.get(ext_url, "") or f"Reference link on {comp_dom}"
                        broken_opps.append(
                            BrokenLinkOpportunity(
                                competitor_url=comp.url,
                                broken_target_url=ext_url,
                                status_code=code,
                                anchor_text=anchor,
                                suggested_replacement_section=default_replacement,
                            )
                        )
                        citation_opps.append(
                            CitationOpportunity(
                                source_url=comp.url,
                                opportunity_type="broken_link",
                                context_snippet=f"Outbound link to {ext_url} returned HTTP {code}.",
                                recommended_pitch=(
                                    f"Notify {comp_dom} editors that their outbound reference ({ext_url}) "
                                    f"returns HTTP {code} and offer '{default_replacement}' ({target_page.url}) "
                                    "as an updated, live replacement."
                                ),
                            )
                        )

                # 2. Check for Resource Page / Curated Guide patterns
                combined_text = f"{comp.title} {' '.join(comp.h2_tags)} {comp.clean_text[:1500]}"
                if RESOURCE_KEYWORDS.search(combined_text):
                    citation_opps.append(
                        CitationOpportunity(
                            source_url=comp.url,
                            opportunity_type="resource_page",
                            context_snippet=(
                                f"Page '{comp.title or comp.url}' curates industry resources/benchmarks on {topic or 'this topic'}."
                            ),
                            recommended_pitch=(
                                f"Pitch {target_page.url} ('{default_replacement}') for inclusion in "
                                f"{comp_dom}'s resource/reference section with original benchmark data."
                            ),
                        )
                    )

                # 3. Check for Unlinked Brand / Topic Mention
                links_to_target = any(
                    extract_domain(u) == target_domain for u in comp.external_links
                )
                if (
                    target_brand
                    and len(target_brand) >= 4
                    and not links_to_target
                    and target_brand.lower() in (comp.clean_text or "").lower()
                ):
                    citation_opps.append(
                        CitationOpportunity(
                            source_url=comp.url,
                            opportunity_type="unlinked_mention",
                            context_snippet=f"Mentions '{target_brand}' in body text without linking to {target_domain}.",
                            recommended_pitch=(
                                f"Request an attribution hyperlink from the existing mention of '{target_brand}' "
                                f"on {comp.url} to {target_page.url}."
                            ),
                        )
                    )

                # 4. Check for Guest Contribution or Digital PR Benchmark Opportunity
                if GUEST_KEYWORDS.search(combined_text):
                    citation_opps.append(
                        CitationOpportunity(
                            source_url=comp.url,
                            opportunity_type="guest_contribution",
                            context_snippet=f"{comp_dom} accepts technical guest contributions.",
                            recommended_pitch=(
                                f"Propose an original technical deep-dive on '{topic or default_replacement}' "
                                f"citing primary empirical metrics from {target_page.url}."
                            ),
                        )
                    )
                else:
                    citation_opps.append(
                        CitationOpportunity(
                            source_url=comp.url,
                            opportunity_type="digital_pr",
                            context_snippet=(
                                f"Competitor page '{comp.title or comp.url}' covers '{topic or default_replacement}'."
                            ),
                            recommended_pitch=(
                                f"Publish a reproducible benchmark table on '{topic or default_replacement}' "
                                f"at {target_page.url} and share the dataset with authors covering {comp_dom}."
                            ),
                        )
                    )

        return LinkBuildingResult(
            job_id=job_id,
            broken_link_opportunities=broken_opps,
            citation_opportunities=citation_opps,
            avoid_warnings=avoid_warnings,
        )

