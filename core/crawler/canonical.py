"""
URL Canonicalization, Normalization, and Duplicate Variant Detector (Module 0, Module 1, Module 12).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Mapping, Optional, Set
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup

TRACKING_QUERY_PARAMS: Set[str] = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "utm_id",
    "gclid",
    "gclsrc",
    "fbclid",
    "msclkid",
    "twclid",
    "mc_cid",
    "mc_eid",
    "_ga",
    "_gl",
    "igshid",
    "vero_id",
    "mkt_tok",
}


@dataclass(frozen=True)
class CanonicalResolution:
    """Resolved canonical URL analysis for a crawled webpage."""

    original_url: str
    final_url: str
    normalized_final_url: str
    declared_canonical: Optional[str]
    resolved_canonical: str
    is_self_referencing: bool
    is_cross_domain: bool
    source: str  # 'html_link', 'http_header', or 'fallback_final_url'


def normalize_url(
    raw_url: str,
    strip_tracking_params: bool = True,
    strip_trailing_slash: bool = True,
) -> str:
    """
    Normalize a URL for deterministic caching, graph indexing, and canonical comparison:
      1. Lowercase scheme and hostname
      2. Remove default ports (:80 for http, :443 for https)
      3. Strip URL fragments (#...)
      4. Optionally remove tracking query parameters (utm_*, gclid, fbclid, etc.) and sort remaining
      5. Collapse duplicate slashes in path and normalize trailing slash (except root '/')
    """
    if not raw_url or not raw_url.strip():
        raise ValueError("Cannot normalize an empty URL.")

    parsed = urlparse(raw_url.strip())
    scheme = (parsed.scheme or "https").lower()
    hostname = (parsed.hostname or "").lower().rstrip(".")
    if not hostname:
        raise ValueError(f"URL '{raw_url}' is missing a valid hostname.")

    port = parsed.port
    if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
        port = None
    netloc = f"{hostname}:{port}" if port else hostname

    path = re.sub(r"/{2,}", "/", parsed.path or "/")
    if strip_trailing_slash and len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")

    query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
    if strip_tracking_params:
        query_pairs = [
            (k, v)
            for k, v in query_pairs
            if k.lower() not in TRACKING_QUERY_PARAMS and not k.lower().startswith("utm_")
        ]
    query_pairs.sort(key=lambda item: (item[0], item[1]))
    normalized_query = urlencode(query_pairs, doseq=True)

    return urlunparse((scheme, netloc, path, "", normalized_query, ""))


def extract_canonical_from_headers(
    headers: Optional[Mapping[str, str]], base_url: str
) -> Optional[str]:
    """Extract canonical URL from HTTP Link header if present (e.g., Link: <url>; rel="canonical")."""
    if not headers:
        return None
    for k, v in headers.items():
        if k.lower() == "link" and "canonical" in v.lower():
            match = re.search(r"<([^>]+)>\s*;\s*rel=[\"']?canonical[\"']?", v, re.IGNORECASE)
            if match:
                return urljoin(base_url, match.group(1).strip())
    return None


def extract_canonical_from_html(html: str, base_url: str) -> Optional[str]:
    """Extract <link rel="canonical" href="..."> from HTML <head> and resolve relative URLs."""
    if not html or not html.strip():
        return None
    soup = BeautifulSoup(html, "lxml")
    for link_tag in soup.find_all("link"):
        rel_val = link_tag.get("rel")
        if isinstance(rel_val, list):
            rels = [str(r).lower() for r in rel_val]
        elif isinstance(rel_val, str):
            rels = [r.strip().lower() for r in rel_val.split()]
        else:
            rels = []

        if "canonical" in rels:
            href = (link_tag.get("href") or "").strip()
            if href:
                return urljoin(base_url, href)
    return None


def resolve_canonical_url(
    original_url: str,
    final_url: str,
    html: str = "",
    headers: Optional[Mapping[str, str]] = None,
) -> CanonicalResolution:
    """
    Resolve the authoritative canonical URL for a page from HTML <link rel="canonical">,
    HTTP Link header, or fallback to normalized final_url.
    """
    norm_final = normalize_url(final_url)

    html_canonical = extract_canonical_from_html(html, final_url)
    header_canonical = extract_canonical_from_headers(headers, final_url)

    if html_canonical:
        declared = html_canonical
        source = "html_link"
    elif header_canonical:
        declared = header_canonical
        source = "http_header"
    else:
        declared = None
        source = "fallback_final_url"

    if declared:
        try:
            resolved = normalize_url(declared)
        except ValueError:
            resolved = norm_final
    else:
        resolved = norm_final

    final_host = (urlparse(norm_final).hostname or "").lower()
    canon_host = (urlparse(resolved).hostname or "").lower()
    if final_host.startswith("www."):
        final_host = final_host[4:]
    if canon_host.startswith("www."):
        canon_host = canon_host[4:]

    is_self = resolved == norm_final
    is_cross_domain = bool(final_host and canon_host and final_host != canon_host)

    return CanonicalResolution(
        original_url=original_url,
        final_url=final_url,
        normalized_final_url=norm_final,
        declared_canonical=declared,
        resolved_canonical=resolved,
        is_self_referencing=is_self,
        is_cross_domain=is_cross_domain,
        source=source,
    )


def detect_url_duplicate_issues(url_a: str, url_b: str) -> Dict[str, bool]:
    """
    Compare two URLs that serve identical or near-identical content and identify
    whether the duplication is caused by trailing slash, case variation, or tracking parameters.
    """
    parsed_a = urlparse(url_a.strip())
    parsed_b = urlparse(url_b.strip())

    path_a = parsed_a.path or "/"
    path_b = parsed_b.path or "/"

    trailing_slash_dup = (
        path_a != path_b and path_a.rstrip("/") == path_b.rstrip("/") and path_a.rstrip("/") != ""
    )
    case_dup = path_a != path_b and path_a.lower() == path_b.lower()
    param_dup = (
        parsed_a.query != parsed_b.query
        and normalize_url(url_a, strip_tracking_params=True)
        == normalize_url(url_b, strip_tracking_params=True)
    )

    return {
        "trailing_slash_duplicate": trailing_slash_dup,
        "case_duplicate": case_dup,
        "parameter_duplicate": param_dup,
    }

