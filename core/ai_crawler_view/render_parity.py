"""
Module 13 — AI Crawler View: Raw vs Rendered HTML Parity Analyzer (V-31).
Implements exact multiset bag-of-words ContentParity, LinkParity, MetaParity,
side-by-side structural diff blocks, and AI visibility verdicts per methodology.md §8.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin
from uuid import UUID, uuid4

from bs4 import BeautifulSoup

from contracts.common import EvidenceLabel, RenderVerdict
from contracts.v2_schemas import RenderDiffBlock, RenderParitySchema

WORD_TOKEN_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)


def _tokenize_multiset(text: str) -> List[str]:
    """Tokenize text into lowercase word tokens (preserving multiset multiplicity)."""
    return [t.lower() for t in WORD_TOKEN_RE.findall(text) if t.strip()]


def _extract_main_text(soup: BeautifulSoup) -> str:
    """Extract main visible text after removing script, style, and noscript tags."""
    clone = BeautifulSoup(str(soup), "html.parser")
    for tag in clone(["script", "style", "noscript", "template"]):
        tag.decompose()
    return " ".join(clone.get_text(separator=" ").split())


def _extract_links(soup: BeautifulSoup, base_url: str) -> Set[str]:
    """Extract normalized href links from anchor tags."""
    links: Set[str] = set()
    for a_tag in soup.find_all("a", href=True):
        href = (a_tag.get("href") or "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        links.add(urljoin(base_url, href))
    return links


def _extract_meta_features(soup: BeautifulSoup, base_url: str) -> Dict[str, str]:
    """Extract the 5 core metadata/schema features: title, meta_desc, canonical, h1, jsonld."""
    title_tag = soup.find("title")
    title = " ".join((title_tag.get_text() if title_tag else "").split()).strip()

    meta_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    meta_desc = " ".join((meta_tag.get("content", "") if meta_tag else "").split()).strip()

    canon_tag = soup.find(
        "link",
        attrs={"rel": lambda r: r and "canonical" in (r if isinstance(r, list) else r.lower().split())},
    )
    canon_href = (canon_tag.get("href", "").strip() if canon_tag else "")
    canonical = urljoin(base_url, canon_href) if canon_href else ""

    h1_tag = soup.find("h1")
    h1 = " ".join((h1_tag.get_text() if h1_tag else "").split()).strip()

    jsonld_blocks: List[str] = []
    for script in soup.find_all("script", attrs={"type": re.compile(r"application/ld\+json", re.I)}):
        raw = (script.string or script.get_text() or "").strip()
        if not raw:
            continue
        try:
            parsed = json.loads(raw)
            jsonld_blocks.append(json.dumps(parsed, sort_keys=True))
        except json.JSONDecodeError:
            jsonld_blocks.append(" ".join(raw.split()))
    jsonld_norm = "|".join(sorted(jsonld_blocks))

    return {
        "title": title,
        "meta_desc": meta_desc,
        "canonical": canonical,
        "h1": h1,
        "jsonld": jsonld_norm,
    }


def _extract_structural_blocks(soup: BeautifulSoup, base_url: str) -> List[Tuple[str, str]]:
    """
    Extract ordered (element_type, text_snippet) blocks for side-by-side diffing.
    """
    blocks: List[Tuple[str, str]] = []
    meta_feats = _extract_meta_features(soup, base_url)
    if meta_feats["title"]:
        blocks.append(("meta", f"Title: {meta_feats['title']}"))
    if meta_feats["meta_desc"]:
        blocks.append(("meta", f"Description: {meta_feats['meta_desc']}"))
    if meta_feats["canonical"]:
        blocks.append(("meta", f"Canonical: {meta_feats['canonical']}"))
    if meta_feats["jsonld"]:
        blocks.append(("schema", f"JSON-LD: {meta_feats['jsonld'][:180]}"))

    clone = BeautifulSoup(str(soup), "html.parser")
    for tag in clone(["script", "style", "noscript", "template"]):
        tag.decompose()

    for el in clone.find_all(["h1", "h2", "h3", "h4", "p", "li", "table"]):
        txt = " ".join(el.get_text(separator=" ").split()).strip()
        if not txt:
            continue
        if el.name in ("h1", "h2", "h3", "h4"):
            blocks.append(("heading", f"<{el.name}> {txt}"))
        elif el.name == "table":
            blocks.append(("table", txt[:200]))
        else:
            blocks.append(("paragraph", txt[:240]))

    for link in sorted(_extract_links(soup, base_url)):
        blocks.append(("link", link))

    return blocks


class AICrawlerParityAnalyzer:
    """
    Module 13 — AI Crawler View (Raw vs Rendered HTML Parity Analyzer, V-31).
    """

    def analyze_parity(
        self,
        url: str,
        raw_html: str,
        rendered_html: str,
        page_id: Optional[UUID] = None,
    ) -> RenderParitySchema:
        """
        Compare raw HTML (what httpx / non-JS AI crawlers fetch) against Playwright-rendered DOM.
        Computes multiset ContentParity, LinkParity, MetaParity, side-by-side diff blocks,
        and verdict ('AI-visible', 'partially AI-visible', 'invisible without JS').
        """
        pid = page_id or uuid4()
        raw_soup = BeautifulSoup(raw_html or "", "html.parser")
        rend_soup = BeautifulSoup(rendered_html or "", "html.parser")

        raw_text = _extract_main_text(raw_soup)
        rend_text = _extract_main_text(rend_soup)

        raw_tokens = _tokenize_multiset(raw_text)
        rend_tokens = _tokenize_multiset(rend_text)

        raw_word_count = len(raw_tokens)
        rendered_word_count = len(rend_tokens)

        # 1. Multiset ContentParity (methodology.md §8)
        if rendered_word_count == 0:
            content_parity = 1.0 if raw_word_count == 0 else 0.0
        else:
            raw_counter = Counter(raw_tokens)
            rend_counter = Counter(rend_tokens)
            intersection_sum = sum(
                min(raw_counter[token], rend_cnt)
                for token, rend_cnt in rend_counter.items()
            )
            content_parity = min(1.0, max(0.0, intersection_sum / rendered_word_count))

        # 2. LinkParity
        raw_links = _extract_links(raw_soup, url)
        rend_links = _extract_links(rend_soup, url)
        if not rend_links:
            link_parity = 1.0
        else:
            link_parity = len(raw_links & rend_links) / len(rend_links)

        # 3. MetaParity (5 features: title, meta_desc, canonical, h1, jsonld)
        raw_meta = _extract_meta_features(raw_soup, url)
        rend_meta = _extract_meta_features(rend_soup, url)
        matches = 0
        for key in ("title", "meta_desc", "canonical", "h1", "jsonld"):
            if raw_meta[key] == rend_meta[key]:
                matches += 1
        meta_parity = matches / 5.0

        # 4. Verdict rules (methodology.md §8)
        nearly_empty_raw = (raw_word_count < 20) and (rendered_word_count >= 25)
        if content_parity < 0.50 or nearly_empty_raw:
            verdict = RenderVerdict.INVISIBLE_WITHOUT_JS
            recommendation = (
                "Critical: Most content or metadata is injected via client-side JavaScript and is invisible "
                "to non-JS AI crawlers (GPTBot, ClaudeBot, PerplexityBot). Implement Server-Side Rendering (SSR), "
                "Static Site Generation (SSG), or dynamic prerendering."
            )
        elif content_parity >= 0.90 and meta_parity == 1.0:
            verdict = RenderVerdict.AI_VISIBLE
            recommendation = (
                "Optimal: Raw HTML contains >= 90% of rendered content and 100% of metadata/JSON-LD schema. "
                "AI crawlers can index this page without executing JavaScript."
            )
        else:
            verdict = RenderVerdict.PARTIALLY_VISIBLE
            recommendation = (
                "Warning: Core page text is partially present in raw HTML, but key sections, internal links, "
                "or metadata/JSON-LD schemas depend on client-side JavaScript. Move all primary content and "
                "JSON-LD into initial server-rendered HTML."
            )

        # 5. Side-by-side structural diff blocks
        raw_blocks = _extract_structural_blocks(raw_soup, url)
        rend_blocks = _extract_structural_blocks(rend_soup, url)

        raw_block_set = set(raw_blocks)
        rend_block_set = set(rend_blocks)
        diff_blocks: List[RenderDiffBlock] = []
        seen_blocks: Set[Tuple[str, str]] = set()

        for el_type, snippet in rend_blocks:
            key = (el_type, snippet)
            if key in seen_blocks:
                continue
            seen_blocks.add(key)
            vis = "both" if key in raw_block_set else "rendered_only"
            diff_blocks.append(
                RenderDiffBlock(
                    element_type=el_type,  # type: ignore[arg-type]
                    text_snippet=snippet,
                    visibility=vis,  # type: ignore[arg-type]
                )
            )

        for el_type, snippet in raw_blocks:
            key = (el_type, snippet)
            if key in seen_blocks:
                continue
            seen_blocks.add(key)
            if key not in rend_block_set:
                diff_blocks.append(
                    RenderDiffBlock(
                        element_type=el_type,  # type: ignore[arg-type]
                        text_snippet=snippet,
                        visibility="raw_only",
                    )
                )

        return RenderParitySchema(
            page_id=pid,
            url=url,
            content_parity=round(content_parity, 4),
            link_parity=round(link_parity, 4),
            meta_parity=round(meta_parity, 4),
            verdict=verdict,
            raw_word_count=raw_word_count,
            rendered_word_count=rendered_word_count,
            diff_blocks=diff_blocks,
            recommendation=recommendation,
            evidence_label=EvidenceLabel.RULE,
        )

