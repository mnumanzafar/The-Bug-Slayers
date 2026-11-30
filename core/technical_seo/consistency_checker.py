"""
Cross-Element Consistency & AIO Internal Link Quality / Trust Page Auditor (Module 1 B-01).
Evaluates:
  1. Title <-> H1 <-> Meta Description <-> Schema.org headline alignment
  2. Internal link anchor text descriptiveness (penalizing 'click here', 'read more', empty anchors)
  3. Presence of E-E-A-T trust page links (/about, /contact, /privacy, /terms, /author)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Sequence, Set, Tuple
from urllib.parse import urlparse

from contracts.core_schemas import InternalLinkItem
from core.chunker.chunk_features import STOPWORDS_EN, split_words

GENERIC_ANCHORS: Set[str] = {
    "click here",
    "read more",
    "learn more",
    "more",
    "here",
    "link",
    "this link",
    "website",
    "page",
    "view",
    "details",
    "go",
    "visit",
}

TRUST_PAGE_SLUGS: Tuple[str, ...] = (
    "/about",
    "/contact",
    "/privacy",
    "/terms",
    "/legal",
    "/author",
    "/team",
    "/editorial",
    "/security",
)


@dataclass
class ConsistencyAnalysis:
    """Result of evaluating Title <-> H1 <-> Meta <-> Schema alignment."""

    consistency_score: float
    title_h1_overlap: float
    title_meta_overlap: float
    title_schema_overlap: float
    mismatches: List[str] = field(default_factory=list)


@dataclass
class InternalLinkAnalysis:
    """Result of evaluating internal link anchor quality and E-E-A-T trust page links."""

    quality_score: float
    total_internal_links: int
    descriptive_anchors_count: int
    generic_or_empty_anchors_count: int
    generic_anchor_examples: List[str] = field(default_factory=list)
    trust_pages_detected: List[str] = field(default_factory=list)


def _content_tokens(text: str) -> Set[str]:
    return {
        w.lower()
        for w in split_words(text or "")
        if len(w) > 2 and w.lower() not in STOPWORDS_EN
    }


def _pair_alignment(tokens_a: Set[str], tokens_b: Set[str]) -> float:
    """Compute directional + Jaccard hybrid token overlap in [0.0, 1.0]."""
    if not tokens_a or not tokens_b:
        return 0.0
    inter = len(tokens_a & tokens_b)
    if inter == 0:
        return 0.0
    min_coverage = inter / float(min(len(tokens_a), len(tokens_b)))
    jaccard = inter / float(len(tokens_a | tokens_b))
    return min(1.0, 0.65 * min_coverage + 0.35 * jaccard)


def evaluate_cross_page_consistency(
    title: str,
    h1_tags: Sequence[str],
    meta_description: str,
    schema_headlines: Sequence[str],
) -> ConsistencyAnalysis:
    """
    Measure semantic/lexical alignment across <title>, primary <h1>, <meta name="description">,
    and Schema.org headline/name fields.
    """
    t_tokens = _content_tokens(title)
    h1_primary = h1_tags[0] if h1_tags else ""
    h1_tokens = _content_tokens(h1_primary)
    m_tokens = _content_tokens(meta_description)
    s_tokens = _content_tokens(" ".join(schema_headlines))

    mismatches: List[str] = []
    pair_scores: List[float] = []

    if t_tokens and h1_tokens:
        th1 = _pair_alignment(t_tokens, h1_tokens)
        pair_scores.append(th1)
        if th1 < 0.25:
            mismatches.append("Page <title> and primary <h1> share minimal topic keywords.")
    else:
        th1 = 0.0
        pair_scores.append(0.0)
        mismatches.append("Missing either <title> or <h1> for title-heading alignment check.")

    if t_tokens and m_tokens:
        tm = _pair_alignment(t_tokens, m_tokens)
        pair_scores.append(tm)
        if tm < 0.20:
            mismatches.append("<meta name='description'> does not reflect the <title> topic.")
    else:
        tm = 0.0
        pair_scores.append(0.0)
        mismatches.append("Missing <meta name='description'> for title-meta consistency.")

    if s_tokens and t_tokens:
        ts = _pair_alignment(t_tokens, s_tokens)
        pair_scores.append(ts)
        if ts < 0.25:
            mismatches.append("Schema.org headline/name diverges from page <title>.")
    elif schema_headlines:
        ts = 0.5
        pair_scores.append(ts)
    else:
        ts = 0.0

    overall = sum(pair_scores) / float(len(pair_scores)) if pair_scores else 0.0
    return ConsistencyAnalysis(
        consistency_score=round(min(1.0, max(0.0, overall)), 4),
        title_h1_overlap=round(th1, 4),
        title_meta_overlap=round(tm, 4),
        title_schema_overlap=round(ts, 4),
        mismatches=mismatches,
    )


def evaluate_internal_link_quality(
    internal_link_items: Sequence[InternalLinkItem],
    internal_links: Sequence[str],
) -> InternalLinkAnalysis:
    """
    Evaluate internal link anchor text descriptiveness and E-E-A-T trust page coverage.
    """
    all_hrefs = list(internal_links) + [item.href for item in internal_link_items]
    trust_detected: List[str] = []
    for href in all_hrefs:
        path_lower = (urlparse(href).path or "").lower()
        for slug in TRUST_PAGE_SLUGS:
            if slug in path_lower and slug not in trust_detected:
                trust_detected.append(slug)

    total = len(internal_link_items)
    if total == 0:
        return InternalLinkAnalysis(
            quality_score=0.25 if trust_detected else 0.0,
            total_internal_links=len(internal_links),
            descriptive_anchors_count=0,
            generic_or_empty_anchors_count=0,
            generic_anchor_examples=[],
            trust_pages_detected=trust_detected,
        )

    descriptive = 0
    generic_or_empty = 0
    generic_examples: List[str] = []

    for item in internal_link_items:
        anchor_clean = (item.anchor_text or "").strip()
        anchor_lower = anchor_clean.lower().strip(".,!:;→»>")
        words = split_words(anchor_clean)

        is_generic = (
            not anchor_clean
            or anchor_lower in GENERIC_ANCHORS
            or anchor_lower.startswith(("http://", "https://"))
            or len(words) < 2
        )
        if is_generic:
            generic_or_empty += 1
            label = anchor_clean or "(empty anchor)"
            if label not in generic_examples and len(generic_examples) < 5:
                generic_examples.append(label)
        else:
            descriptive += 1

    anchor_ratio = descriptive / float(total)
    count_bonus = 1.0 if total >= 3 else (0.65 if total >= 1 else 0.0)
    trust_bonus = 1.0 if len(trust_detected) >= 1 else 0.45

    composite = 0.60 * anchor_ratio + 0.25 * count_bonus + 0.15 * trust_bonus
    return InternalLinkAnalysis(
        quality_score=round(min(1.0, max(0.0, composite)), 4),
        total_internal_links=total,
        descriptive_anchors_count=descriptive,
        generic_or_empty_anchors_count=generic_or_empty,
        generic_anchor_examples=generic_examples,
        trust_pages_detected=trust_detected,
    )
