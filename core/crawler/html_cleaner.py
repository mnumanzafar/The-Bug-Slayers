"""
HTML Boilerplate Cleaner & Structured Metadata Extractor (Module 0 — Trafilatura + BeautifulSoup4).
Produces canonical PageData instances with clean text, headings, images, internal/external links,
and JSON-LD Schema.org blocks.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse
from uuid import UUID, uuid4

import trafilatura
from bs4 import BeautifulSoup, Tag

from contracts.core_schemas import ImageInfo, InternalLinkItem, PageData
from core.crawler.canonical import resolve_canonical_url

STRIP_TAGS = {
    "script",
    "style",
    "noscript",
    "svg",
    "canvas",
    "iframe",
    "nav",
    "footer",
    "aside",
    "form",
}


def _safe_int(val: Any) -> Optional[int]:
    if val is None:
        return None
    cleaned = re.sub(r"[^0-9]", "", str(val))
    if not cleaned:
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


def _base_domain(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


class HTMLCleaner:
    """
    Extracts boilerplate-free body text (via Trafilatura with BeautifulSoup fallback)
    and full SEO/AEO/GEO metadata from raw HTML into a validated PageData model.
    """

    def extract_clean_text(self, raw_html: str, url: str = "") -> str:
        """Extract clean readable text from HTML using Trafilatura with BS4 fallback."""
        if not raw_html or not raw_html.strip():
            return ""

        extracted: Optional[str] = None
        try:
            extracted = trafilatura.extract(
                raw_html,
                url=url or None,
                include_comments=False,
                include_tables=True,
                include_links=False,
                favor_recall=True,
            )
        except Exception:
            extracted = None

        bs4_text = self._bs4_clean_text(raw_html)
        if extracted and len(extracted.split()) >= max(15, int(len(bs4_text.split()) * 0.35)):
            return extracted.strip()
        return bs4_text

    @staticmethod
    def _bs4_clean_text(raw_html: str) -> str:
        soup = BeautifulSoup(raw_html, "lxml")
        for tag_name in STRIP_TAGS:
            for element in soup.find_all(tag_name):
                element.decompose()

        main_node = soup.find("main") or soup.find("article") or soup.find("body") or soup
        lines: List[str] = []
        for line in main_node.get_text(separator="\n").splitlines():
            collapsed = re.sub(r"\s+", " ", line).strip()
            if collapsed:
                lines.append(collapsed)
        return "\n".join(lines)

    @staticmethod
    def extract_json_ld_schemas(soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract all valid JSON-LD Schema.org objects from <script type='application/ld+json'>."""
        schemas: List[Dict[str, Any]] = []
        for script in soup.find_all("script"):
            script_type = (script.get("type") or "").strip().lower()
            if "ld+json" not in script_type:
                continue
            raw_json = (script.string or script.get_text() or "").strip()
            if not raw_json:
                continue
            try:
                parsed = json.loads(raw_json)
            except json.JSONDecodeError:
                continue

            if isinstance(parsed, dict):
                schemas.append(parsed)
            elif isinstance(parsed, list):
                for item in parsed:
                    if isinstance(item, dict):
                        schemas.append(item)
        return schemas

    def parse_page(
        self,
        url: str,
        final_url: str,
        raw_html: str,
        status_code: int = 200,
        content_type: str = "text/html; charset=utf-8",
        response_time_ms: int = 0,
        headers: Optional[Dict[str, str]] = None,
        job_id: Optional[UUID] = None,
        page_id: Optional[UUID] = None,
        is_target: bool = True,
        cached: bool = False,
        owner_id: str = "local_user",
    ) -> PageData:
        """Parse raw HTML and HTTP metadata into a strongly-typed PageData contract."""
        soup = BeautifulSoup(raw_html or "", "lxml")

        # 1. Title
        title_tag = soup.find("title")
        title = re.sub(r"\s+", " ", title_tag.get_text()).strip() if title_tag else ""
        if not title:
            og_title = soup.find("meta", attrs={"property": "og:title"})
            if isinstance(og_title, Tag):
                title = str(og_title.get("content") or "").strip()

        # 2. Meta Description & Meta Robots
        meta_desc = ""
        meta_robots = "index, follow"
        for meta in soup.find_all("meta"):
            if not isinstance(meta, Tag):
                continue
            name_attr = str(meta.get("name") or meta.get("property") or "").strip().lower()
            content_attr = str(meta.get("content") or "").strip()
            if name_attr in {"description", "og:description"} and not meta_desc and content_attr:
                meta_desc = content_attr
            elif name_attr == "robots" and content_attr:
                meta_robots = content_attr

        # 3. Canonical URL
        canon_res = resolve_canonical_url(
            original_url=url,
            final_url=final_url,
            html=raw_html,
            headers=headers,
        )
        canonical_url = canon_res.declared_canonical

        # 4. Headings (H1, H2, H3)
        def _collect_headings(tag_name: str) -> List[str]:
            items: List[str] = []
            for h in soup.find_all(tag_name):
                txt = re.sub(r"\s+", " ", h.get_text()).strip()
                if txt:
                    items.append(txt)
            return items

        h1_tags = _collect_headings("h1")
        h2_tags = _collect_headings("h2")
        h3_tags = _collect_headings("h3")

        # 5. Images
        images: List[ImageInfo] = []
        for idx, img in enumerate(soup.find_all("img")):
            if not isinstance(img, Tag):
                continue
            raw_src = str(img.get("src") or img.get("data-src") or "").strip()
            if not raw_src:
                continue
            resolved_src = urljoin(final_url, raw_src)
            alt_txt = str(img.get("alt") or "").strip()
            width = _safe_int(img.get("width"))
            height = _safe_int(img.get("height"))
            loading_attr = img.get("loading")
            loading_str = str(loading_attr).strip().lower() if loading_attr else None
            images.append(
                ImageInfo(
                    src=resolved_src,
                    alt=alt_txt,
                    width=width,
                    height=height,
                    loading=loading_str,
                    is_hero=(idx == 0),
                )
            )

        # 6. Internal & External Links
        target_domain = _base_domain(final_url)
        internal_links: List[str] = []
        internal_link_items: List[InternalLinkItem] = []
        external_links: List[str] = []

        for a_tag in soup.find_all("a"):
            if not isinstance(a_tag, Tag):
                continue
            raw_href = str(a_tag.get("href") or "").strip()
            if not raw_href or raw_href.startswith(("#", "javascript:", "mailto:", "tel:")):
                continue
            resolved_href = urljoin(final_url, raw_href)
            parsed_href = urlparse(resolved_href)
            if parsed_href.scheme.lower() not in {"http", "https"}:
                continue

            anchor_text = re.sub(r"\s+", " ", a_tag.get_text()).strip()
            rel_raw = a_tag.get("rel")
            if isinstance(rel_raw, list):
                rel_str: Optional[str] = " ".join(str(r) for r in rel_raw)
            elif isinstance(rel_raw, str):
                rel_str = rel_raw.strip()
            else:
                rel_str = None

            link_domain = _base_domain(resolved_href)
            if link_domain == target_domain:
                if resolved_href not in internal_links:
                    internal_links.append(resolved_href)
                internal_link_items.append(
                    InternalLinkItem(
                        href=resolved_href,
                        anchor_text=anchor_text,
                        rel=rel_str,
                    )
                )
            else:
                if resolved_href not in external_links:
                    external_links.append(resolved_href)

        # 7. JSON-LD Schema.org
        schema_org = self.extract_json_ld_schemas(soup)

        # 8. Clean Text, Word Count, and SHA-256 Content Hash
        clean_text = self.extract_clean_text(raw_html, url=final_url)
        words = [w for w in clean_text.split() if w.strip()]
        word_count = len(words)
        content_hash = hashlib.sha256(clean_text.encode("utf-8")).hexdigest()
        has_https = final_url.lower().startswith("https://")

        return PageData(
            page_id=page_id or uuid4(),
            job_id=job_id,
            url=url,
            final_url=final_url,
            status_code=status_code,
            content_type=content_type,
            html_raw=raw_html,
            title=title,
            meta_description=meta_desc,
            meta_robots=meta_robots,
            canonical_url=canonical_url,
            h1_tags=h1_tags,
            h2_tags=h2_tags,
            h3_tags=h3_tags,
            clean_text=clean_text,
            word_count=word_count,
            images=images,
            internal_links=internal_links,
            internal_link_items=internal_link_items,
            external_links=external_links,
            schema_org=schema_org,
            has_https=has_https,
            response_time_ms=max(0, int(response_time_ms)),
            content_hash=content_hash,
            is_target=is_target,
            cached=cached,
            owner_id=owner_id,
        )

