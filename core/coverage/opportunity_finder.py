"""
Module 3 (B-03): Gold Opportunity Outline Generator & Semantic Entity Coverage Analyzer.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import List, Sequence, Tuple

from contracts.core_schemas import ContentChunk, GapItem
from core.chunker.chunk_features import STOPWORDS_EN


def build_gold_opportunity_outline(question_text: str, topic: str = "") -> List[str]:
    """
    Generate a 4-point structured H2/H3 section outline for a Gold Opportunity sub-question
    (where both Target < 0.50 and all References < 0.50).
    """
    q_clean = question_text.strip().rstrip("?؟.")
    t_clean = topic.strip() or "this topic"
    return [
        f"H2: {q_clean}?",
        f"BLUF Opening (40–60 words): Direct, definitional answer explaining how {t_clean} addresses '{q_clean}' with primary empirical metrics.",
        "Structured Breakdown: 3–5 bullet points or a comparison table detailing architecture, prerequisites, and quantitative thresholds.",
        "Verification & Edge Cases: Concrete code/configuration example, common failure modes, and authoritative primary source citation.",
    ]


def extract_named_and_technical_entities(chunks: Sequence[ContentChunk]) -> Counter[str]:
    """
    Extract multi-word capitalized named entities, technical acronyms, and hyphenated/versioned
    identifiers across a list of ContentChunk objects.
    """
    counts: Counter[str] = Counter()
    IGNORE_LOWER = STOPWORDS_EN | {
        "introduction",
        "overview",
        "summary",
        "conclusion",
        "section",
        "guide",
        "chapter",
        "example",
        "table",
        "figure",
        "note",
        "read",
        "more",
        "click",
        "here",
    }

    pattern = re.compile(
        r"\b(?:"
        r"[A-Z][A-Za-z0-9_-]+(?:\s+[A-Z][A-Za-z0-9_-]+)+"
        r"|[A-Z][a-z0-9]+[A-Z][A-Za-z0-9_-]*"
        r"|[A-Z]{2,}[0-9A-Za-z_-]*"
        r")\b"
    )

    for chunk in chunks:
        source_text = f"{chunk.heading_text}\n{chunk.text}"
        for match in pattern.findall(source_text):
            ent = match.strip(".,:;()[]{}\"'")
            if len(ent) < 2:
                continue
            words = ent.split()
            if all(w.lower() in IGNORE_LOWER for w in words):
                continue
            if len(words) == 1 and ent.lower() in IGNORE_LOWER:
                continue
            counts[ent] += 1

    return counts


def compute_semantic_entity_coverage(
    target_chunks: Sequence[ContentChunk],
    reference_chunks: Sequence[ContentChunk],
    max_missing: int = 15,
) -> Tuple[float, List[str]]:
    """
    Compare named/technical entities across target_chunks and reference_chunks.
    Returns (entity_coverage_ratio_in_0_1, missing_entities_list).
    If no reference_chunks are provided, evaluates self-contained entity richness on target_chunks.
    """
    target_counter = extract_named_and_technical_entities(target_chunks)
    target_lower_map = {k.lower(): k for k in target_counter.keys()}

    if not reference_chunks:
        if not target_chunks:
            return 0.0, []
        avg_clarity = sum(c.features.entity_clarity for c in target_chunks) / float(
            len(target_chunks)
        )
        richness = min(1.0, len(target_counter) / 8.0) if target_counter else 0.0
        return round(min(1.0, 0.60 * avg_clarity + 0.40 * richness), 4), []

    ref_counter = extract_named_and_technical_entities(reference_chunks)
    if not ref_counter:
        return 1.0 if target_counter else 0.5, []

    covered = 0
    missing_ranked: List[Tuple[int, str]] = []
    for ref_ent, freq in ref_counter.items():
        if ref_ent.lower() in target_lower_map:
            covered += 1
        else:
            missing_ranked.append((freq, ref_ent))

    missing_ranked.sort(key=lambda pair: (-pair[0], pair[1]))
    missing_entities = [ent for _, ent in missing_ranked[:max_missing]]
    ratio = covered / float(len(ref_counter))
    return round(min(1.0, max(0.0, ratio)), 4), missing_entities


def filter_gold_opportunities(gaps: Sequence[GapItem]) -> List[GapItem]:
    """Return all GapItem instances classified as Gold Opportunities."""
    return [g for g in gaps if g.is_gold_opportunity]
