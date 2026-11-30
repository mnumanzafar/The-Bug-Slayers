"""
Module 10 (B-10): Content Authenticity, Trust & E-E-A-T v1 Signal Extractors.
Implements deterministic rules and NLP patterns for:
  1. Author detection (Schema.org Person / author + HTML meta/byline extraction)
  2. Content freshness (dateModified / datePublished recency decay)
  3. Credible citations (.gov, .edu, peer-reviewed journals, standards bodies)
  4. Originality score (shingle & token near-duplicate check vs reference corpus)
  5. Expert quote NLP pattern counter
  6. Sourced statistics pattern counter
  7. FAQ content pattern scorer
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple
from urllib.parse import urlparse

import numpy as np

from contracts.core_schemas import ContentChunk, PageData
from core.chunker.chunk_features import (
    STOPWORDS_EN,
    detect_question_and_faq_pattern,
    split_sentences,
    split_words,
)

CREDIBLE_DOMAIN_SUFFIXES = (
    ".gov",
    ".gov.uk",
    ".gov.pk",
    ".edu",
    ".edu.pk",
    ".ac.uk",
    ".ac.jp",
    ".mil",
    ".int",
)

CREDIBLE_EXACT_OR_ROOT_DOMAINS = (
    "doi.org",
    "arxiv.org",
    "pubmed.ncbi.nlm.nih.gov",
    "ncbi.nlm.nih.gov",
    "nature.com",
    "science.org",
    "ieee.org",
    "acm.org",
    "springer.com",
    "sciencedirect.com",
    "thelancet.com",
    "nejm.org",
    "bmj.com",
    "jamanetwork.com",
    "w3.org",
    "ietf.org",
    "iso.org",
    "nist.gov",
    "who.int",
    "wikipedia.org",
    "scholar.google.com",
    "developers.google.com",
    "search.google.com",
    "schema.org",
    "openresearch.org",
)

BYLINE_REGEXES = [
    re.compile(
        r"(?:written\s+by|authored\s+by|reviewed\s+by|fact[- ]checked\s+by|by)\s+"
        r"((?:Dr\.|Prof\.|Engr\.)?\s*[A-Z][a-z]{1,20}(?:\s+[A-Z][a-z\.]{1,20}){1,3})",
    ),
    re.compile(
        r'<meta[^>]+name=["\']author["\'][^>]+content=["\']([^"\']{3,80})["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'<meta[^>]+content=["\']([^"\']{3,80})["\'][^>]+name=["\']author["\']',
        re.IGNORECASE,
    ),
]

ISO_DATE_REGEX = re.compile(r"\b(20\d{2})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b")
TEXT_DATE_REGEX = re.compile(
    r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\s+(\d{1,2}),?\s+(20\d{2})\b",
    re.IGNORECASE,
)

MONTH_MAP = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

EXPERT_QUOTE_PATTERNS = [
    # Direct quotation with attribution verb or em-dash
    re.compile(
        r'["“][^"”]{20,350}["”]\s*(?:—|--|-|,)?\s*'
        r"(?:says|said|notes|noted|explains|explained|according\s+to|states|stated|writes|wrote|"
        r"Dr\.|Prof\.|[A-Z][a-z]+\s+[A-Z][a-z]+)",
    ),
    # Attribution preceding quotation or claim by credentialed expert
    re.compile(
        r"\b(?:According\s+to|As\s+explained\s+by|As\s+noted\s+by)\s+"
        r"(?:Dr\.|Prof\.|Professor|CEO|CTO|VP|Director|Lead\s+Researcher|Principal\s+Engineer)"
        r"\s+[A-Z][a-z]+",
    ),
    re.compile(
        r"\b(?:Dr\.|Prof\.|Professor)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\s+"
        r"(?:explains|notes|demonstrated|found|argues|recommends|concludes)\s+that\b",
    ),
]

SOURCED_STAT_SENTENCE_NUM = re.compile(
    r"\b\d+(?:\.\d+)?(?:\s*%|\s*x\b|\s*ms\b|\s*seconds\b|\s*million\b|\s*billion\b|\s*fold\b)",
    re.IGNORECASE,
)
SOURCED_STAT_ATTRIBUTION = re.compile(
    r"(?:\([A-Z][A-Za-z0-9\s,&.\-]{2,45},?\s*20\d{2}\)"
    r"|\[\d+\]"
    r"|\baccording\s+to\s+[A-Z][A-Za-z0-9\s&\-]{2,35}"
    r"|\bstudy\s+by\s+[A-Z][A-Za-z0-9\s&\-]{2,35}"
    r"|\breport\s+(?:from|by)\s+[A-Z][A-Za-z0-9\s&\-]{2,35}"
    r"|\bbenchmark\s+(?:from|by|in)\s+[A-Z][A-Za-z0-9\s&\-]{2,35}"
    r"|\b202[0-9]\s+(?:study|report|survey|benchmark)\b)",
    re.IGNORECASE,
)


def _iter_schema_dicts(schema_blocks: Sequence[Dict[str, Any]]) -> Iterable[Dict[str, Any]]:
    """Recursively yield all dictionary nodes inside Schema.org JSON-LD blocks."""
    stack: List[Any] = list(schema_blocks or [])
    while stack:
        current = stack.pop()
        if isinstance(current, dict):
            yield current
            for val in current.values():
                if isinstance(val, (dict, list)):
                    stack.append(val)
        elif isinstance(current, list):
            for item in current:
                if isinstance(item, (dict, list)):
                    stack.append(item)


def detect_author_signal(page: PageData) -> Tuple[bool, Optional[str]]:
    """
    Detect explicit human authorship from Schema.org (`author`, `reviewedBy`, `Person`)
    or HTML/text bylines. Returns `(author_detected, author_name)`.
    """
    # 1. Check Schema.org JSON-LD
    for node in _iter_schema_dicts(page.schema_org):
        for field_key in ("author", "reviewedBy", "creator"):
            if field_key in node:
                author_val = node[field_key]
                if isinstance(author_val, str) and len(author_val.strip()) >= 3:
                    return True, author_val.strip()
                if isinstance(author_val, dict):
                    name = author_val.get("name")
                    if isinstance(name, str) and len(name.strip()) >= 3:
                        return True, name.strip()
                if isinstance(author_val, list):
                    for item in author_val:
                        if isinstance(item, dict) and isinstance(item.get("name"), str):
                            return True, item["name"].strip()
                        if isinstance(item, str) and len(item.strip()) >= 3:
                            return True, item.strip()

        node_type = node.get("@type")
        if node_type == "Person" or (isinstance(node_type, list) and "Person" in node_type):
            name = node.get("name")
            if isinstance(name, str) and len(name.strip()) >= 3:
                return True, name.strip()

    # 2. Check HTML meta & visible text bylines
    combined_source = f"{page.html_raw or ''}\n{page.clean_text or ''}"
    for pattern in BYLINE_REGEXES:
        match = pattern.search(combined_source)
        if match:
            candidate = match.group(1).strip(" .,|-")
            if 3 <= len(candidate) <= 60 and candidate.lower() not in {"admin", "staff", "team", "user"}:
                return True, candidate

    return False, None


def _parse_date_candidate(raw: str) -> Optional[datetime]:
    """Parse ISO YYYY-MM-DD or Month DD, YYYY string into UTC datetime."""
    if not raw:
        return None
    m_iso = ISO_DATE_REGEX.search(raw)
    if m_iso:
        try:
            return datetime(
                int(m_iso.group(1)),
                int(m_iso.group(2)),
                int(m_iso.group(3)),
                tzinfo=timezone.utc,
            )
        except ValueError:
            pass

    m_txt = TEXT_DATE_REGEX.search(raw)
    if m_txt:
        month_num = MONTH_MAP.get(m_txt.group(1)[:3].lower(), 1)
        try:
            return datetime(
                int(m_txt.group(3)),
                month_num,
                int(m_txt.group(2)),
                tzinfo=timezone.utc,
            )
        except ValueError:
            pass
    return None


def detect_freshness_signal(
    page: PageData,
    reference_now: Optional[datetime] = None,
) -> Tuple[Optional[str], float]:
    """
    Extract the most recent publication/update date from Schema.org, HTML meta/time tags,
    or page text, and compute a recency-weighted freshness score in [0.0, 1.0].
    """
    now = reference_now or datetime.now(timezone.utc)
    found_dates: List[datetime] = []

    # 1. Schema.org dateModified / datePublished
    for node in _iter_schema_dicts(page.schema_org):
        for key in ("dateModified", "datePublished", "dateCreated"):
            val = node.get(key)
            if isinstance(val, str):
                dt = _parse_date_candidate(val)
                if dt is not None:
                    found_dates.append(dt)

    # 2. HTML <time> or meta article:modified_time / published_time
    if page.html_raw:
        for m in ISO_DATE_REGEX.finditer(page.html_raw):
            dt = _parse_date_candidate(m.group(0))
            if dt is not None:
                found_dates.append(dt)

    # 3. Clean text dates
    if page.clean_text:
        for m in ISO_DATE_REGEX.finditer(page.clean_text):
            dt = _parse_date_candidate(m.group(0))
            if dt is not None:
                found_dates.append(dt)
        for m in TEXT_DATE_REGEX.finditer(page.clean_text):
            dt = _parse_date_candidate(m.group(0))
            if dt is not None:
                found_dates.append(dt)

    valid_dates = [d for d in found_dates if d <= now]
    if not valid_dates and found_dates:
        valid_dates = found_dates

    if not valid_dates:
        return None, 0.0

    latest = max(valid_dates)
    date_str = latest.strftime("%Y-%m-%d")
    age_days = max(0, (now - latest).days)

    if age_days <= 90:
        score = 1.0
    elif age_days <= 180:
        score = 0.88
    elif age_days <= 365:
        score = 0.75
    elif age_days <= 730:
        score = 0.50
    elif age_days <= 1095:
        score = 0.30
    else:
        score = 0.15

    return date_str, round(float(score), 4)


def is_credible_authority_url(url: str) -> bool:
    """Return True if URL belongs to a government, academic, scientific, or standards domain."""
    try:
        parsed = urlparse(url.strip())
        host = (parsed.hostname or "").lower().rstrip(".")
    except Exception:
        return False
    if not host:
        return False
    if any(host.endswith(suffix) for suffix in CREDIBLE_DOMAIN_SUFFIXES):
        return True
    if any(host == dom or host.endswith("." + dom) for dom in CREDIBLE_EXACT_OR_ROOT_DOMAINS):
        return True
    return False


def evaluate_credible_citations(page: PageData) -> Tuple[int, float]:
    """
    Count outbound links and inline URLs pointing to credible primary/academic/standards domains,
    returning `(credible_citations_count, credible_citation_score)`.
    """
    candidate_urls: Set[str] = set(page.external_links or [])
    if page.clean_text:
        for m in re.finditer(r"https?://[^\s)\]>\"']+", page.clean_text):
            candidate_urls.add(m.group(0).rstrip(".,;)"))

    credible_urls = {u for u in candidate_urls if is_credible_authority_url(u)}
    count = len(credible_urls)
    # Saturates at 4 credible primary sources -> 1.0
    score = round(float(np.clip(count / 4.0, 0.0, 1.0)), 4)
    return count, score


def _word_shingles(text: str, k: int = 4) -> Set[Tuple[str, ...]]:
    words = [
        w.lower()
        for w in split_words(text)
        if len(w) > 2 and w.lower() not in STOPWORDS_EN
    ]
    if len(words) < k:
        return {tuple(words)} if words else set()
    return {tuple(words[i : i + k]) for i in range(len(words) - k + 1)}


def compute_originality_score(
    target_chunks: Sequence[ContentChunk],
    reference_chunks: Optional[Sequence[ContentChunk]] = None,
) -> float:
    """
    Compute content originality in [0.0, 1.0] via 4-word shingle Jaccard near-duplicate
    detection against competitor chunks (and internal self-redundancy check).
    """
    if not target_chunks:
        return 0.0

    target_shingle_sets = [_word_shingles(c.text, k=4) for c in target_chunks if c.text.strip()]
    target_shingle_sets = [s for s in target_shingle_sets if s]
    if not target_shingle_sets:
        return 0.5

    ref_list = list(reference_chunks or [])
    max_overlaps: List[float] = []

    if ref_list:
        ref_shingle_sets = [_word_shingles(r.text, k=4) for r in ref_list if r.text.strip()]
        ref_shingle_sets = [s for s in ref_shingle_sets if s]
        for t_set in target_shingle_sets:
            best_jaccard = 0.0
            for r_set in ref_shingle_sets:
                union_len = len(t_set | r_set)
                if union_len > 0:
                    jacc = len(t_set & r_set) / float(union_len)
                    if jacc > best_jaccard:
                        best_jaccard = jacc
            max_overlaps.append(best_jaccard)
    else:
        # Compare chunks against each other for internal copy-paste boilerplate
        for i, t_set in enumerate(target_shingle_sets):
            best_jaccard = 0.0
            for j, other_set in enumerate(target_shingle_sets):
                if i == j:
                    continue
                union_len = len(t_set | other_set)
                if union_len > 0:
                    jacc = len(t_set & other_set) / float(union_len)
                    if jacc > best_jaccard:
                        best_jaccard = jacc
            max_overlaps.append(best_jaccard)

    mean_max_overlap = float(np.mean(max_overlaps)) if max_overlaps else 0.0
    originality = 1.0 - min(1.0, mean_max_overlap * 1.25)
    return round(float(np.clip(originality, 0.0, 1.0)), 4)


def _split_sentences_preserve_titles(text: str) -> List[str]:
    """Split text into sentences without breaking after Dr., Prof., Engr., etc."""
    protected = re.sub(
        r"\b(Dr|Prof|Engr|Mr|Mrs|Ms|vs|etc)\.\s+",
        r"\1<DOT> ",
        text or "",
        flags=re.IGNORECASE,
    )
    raw_sents = split_sentences(protected)
    return [s.replace("<DOT>", ".") for s in raw_sents]


def count_expert_quotes(text: str) -> int:
    """Count sentences containing attributed expert quotes or credentialed expert statements."""
    if not text or not text.strip():
        return 0
    sentences = _split_sentences_preserve_titles(text)
    matched_sentences = 0
    for sent in sentences:
        if any(p.search(sent) for p in EXPERT_QUOTE_PATTERNS):
            matched_sentences += 1
    return matched_sentences


def count_sourced_statistics(text: str) -> int:
    """Count sentences that pair a quantitative metric/percentage with an explicit source citation."""
    if not text or not text.strip():
        return 0
    sentences = _split_sentences_preserve_titles(text)
    count = 0
    for sent in sentences:
        if SOURCED_STAT_SENTENCE_NUM.search(sent) and SOURCED_STAT_ATTRIBUTION.search(sent):
            count += 1
    return count


def compute_faq_pattern_score(
    page: PageData,
    target_chunks: Sequence[ContentChunk],
) -> float:
    """
    Evaluate FAQ content pattern readiness in [0.0, 1.0] combining:
      - Schema.org FAQPage / QAPage markup presence (0.45)
      - Chunk-level question + declarative answer pairs (0.55)
    """
    has_faq_schema = False
    for node in _iter_schema_dicts(page.schema_org):
        t_val = node.get("@type")
        if t_val in {"FAQPage", "QAPage"} or (
            isinstance(t_val, list) and any(x in {"FAQPage", "QAPage"} for x in t_val)
        ):
            has_faq_schema = True
            break

    faq_chunks = 0
    for c in target_chunks:
        if c.features.has_faq_pattern:
            faq_chunks += 1
        else:
            _, is_faq = detect_question_and_faq_pattern(c.heading_text, c.text)
            if is_faq:
                faq_chunks += 1

    chunk_faq_ratio = min(1.0, faq_chunks / 3.0) if target_chunks else 0.0
    schema_bonus = 0.45 if has_faq_schema else 0.0
    score = schema_bonus + (0.55 if has_faq_schema else 0.85) * chunk_faq_ratio
    return round(float(np.clip(score, 0.0, 1.0)), 4)
