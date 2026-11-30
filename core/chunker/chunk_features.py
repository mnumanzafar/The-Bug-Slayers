"""
28 Engineered Chunk & Retrieval Feature Extractor (project_scope_and_dataset.md §2.6, seo_layers_comparison.md).
Computes Features 1–20 during heading-aware chunking (SEO, AEO BLUF, AIO Entity Clarity, SXO Scannability)
and provides deterministic updaters for Features 21–28 (BM25, Dense, Hybrid RRF, Stochastic Rank, JEV).
"""
from __future__ import annotations

import re
from typing import List, Optional, Sequence, Set

import numpy as np

from contracts.core_schemas import ChunkFeatures28

INTERROGATIVE_PREFIXES = (
    "what ",
    "how ",
    "why ",
    "when ",
    "where ",
    "who ",
    "which ",
    "can ",
    "does ",
    "do ",
    "is ",
    "are ",
    "should ",
    "will ",
    "kia ",
    "kya ",
    "kaise ",
    "kyun ",
)

DEFINITIONAL_PATTERNS = re.compile(
    r"\b(?:is defined as|refers to|means|is a|are a|is the|consists of|represents|enables|measures|provides)\b",
    re.IGNORECASE,
)

AMBIGUOUS_PRONOUN_START = re.compile(
    r"^\s*(?:it|they|this|that|these|those|he|she)\b", re.IGNORECASE
)

STOPWORDS_EN: Set[str] = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "but",
    "if",
    "in",
    "on",
    "at",
    "to",
    "for",
    "of",
    "with",
    "by",
    "from",
    "as",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "it",
    "this",
    "that",
    "these",
    "those",
}


def split_words(text: str) -> List[str]:
    """Tokenize text into alphanumeric words (supporting English and Urdu scripts)."""
    return re.findall(r"[\w\u0600-\u06FF]+", text, flags=re.UNICODE)


def split_sentences(text: str) -> List[str]:
    """Split text into non-empty sentences."""
    if not text or not text.strip():
        return []
    parts = re.split(r"(?<=[.!?۔؟])\s+|\n+", text.strip())
    sentences = [p.strip() for p in parts if p.strip()]
    return sentences if sentences else [text.strip()]


def count_syllables_word(word: str) -> int:
    """Deterministic English syllable estimator for Flesch Reading Ease."""
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    if len(w) <= 3:
        return 1
    if w.endswith("e"):
        w = w[:-1]
    vowel_groups = re.findall(r"[aeiouy]+", w)
    return max(1, len(vowel_groups))


def compute_flesch_reading_ease(words: Sequence[str], sentence_count: int) -> float:
    """
    Compute Flesch Reading Ease score clamped to [0.0, 100.0]:
    206.835 - 1.015 * (total_words / total_sentences) - 84.6 * (total_syllables / total_words)
    """
    if not words:
        return 0.0
    n_words = len(words)
    n_sents = max(1, sentence_count)
    total_syllables = sum(count_syllables_word(w) for w in words)
    asl = n_words / float(n_sents)
    asw = total_syllables / float(n_words)
    raw = 206.835 - (1.015 * asl) - (84.6 * asw)
    return round(float(np.clip(raw, 0.0, 100.0)), 2)


def compute_keyword_density(words: Sequence[str], topic: str) -> float:
    """Compute fraction of chunk words that match meaningful topic keywords, clamped to [0, 1]."""
    if not words or not topic or not topic.strip():
        return 0.0
    topic_tokens = {
        t.lower()
        for t in split_words(topic)
        if len(t) > 2 and t.lower() not in STOPWORDS_EN
    }
    if not topic_tokens:
        topic_tokens = {t.lower() for t in split_words(topic) if t}
    if not topic_tokens:
        return 0.0
    matches = sum(1 for w in words if w.lower() in topic_tokens)
    return round(float(np.clip(matches / float(len(words)), 0.0, 1.0)), 4)


def compute_heading_relevance(
    heading_text: str, heading_path: str, chunk_words: Sequence[str], topic: str
) -> float:
    """
    Measure semantic/lexical alignment between the section heading (and breadcrumb path),
    the target topic, and the chunk body tokens in [0.0, 1.0].
    """
    combined_heading = f"{heading_text} {heading_path}".strip()
    heading_tokens = {
        t.lower()
        for t in split_words(combined_heading)
        if len(t) > 2 and t.lower() not in STOPWORDS_EN
    }
    if not heading_tokens:
        return 0.0

    body_tokens = {w.lower() for w in chunk_words if len(w) > 2 and w.lower() not in STOPWORDS_EN}
    topic_tokens = {
        t.lower() for t in split_words(topic) if len(t) > 2 and t.lower() not in STOPWORDS_EN
    }

    body_overlap = (
        len(heading_tokens & body_tokens) / float(len(heading_tokens)) if body_tokens else 0.0
    )
    if topic_tokens:
        topic_overlap = len(heading_tokens & topic_tokens) / float(len(topic_tokens))
        score = 0.60 * body_overlap + 0.40 * topic_overlap
    else:
        score = body_overlap

    return round(float(np.clip(score, 0.0, 1.0)), 4)


def detect_question_and_faq_pattern(heading_text: str, chunk_text: str) -> tuple[bool, bool]:
    """
    Return (has_question, has_faq_pattern).
    has_faq_pattern (Feature 16 — AEO) is True when a question heading or Q:/FAQ line
    is paired with a concise declarative answer sentence.
    """
    h_clean = (heading_text or "").strip().lower()
    t_clean = (chunk_text or "").strip()

    heading_is_question = "?" in h_clean or "؟" in h_clean or h_clean.startswith(INTERROGATIVE_PREFIXES)
    body_has_question = "?" in t_clean or "؟" in t_clean or any(
        ln.strip().lower().startswith(INTERROGATIVE_PREFIXES) for ln in t_clean.splitlines()
    )
    has_question = bool(heading_is_question or body_has_question)

    explicit_qa = bool(
        re.search(r"(?:^|\n)\s*(?:Q:|Question:|FAQ:)", t_clean, flags=re.IGNORECASE)
    )
    sentences = split_sentences(t_clean)
    has_declarative_answer = any(
        len(split_words(s)) >= 6 and not s.strip().endswith(("?", "؟")) for s in sentences
    )
    has_faq_pattern = bool((heading_is_question or explicit_qa) and has_declarative_answer)
    return has_question, has_faq_pattern


def compute_direct_answer_bluf_score(
    chunk_text: str, heading_text: str = "", topic: str = ""
) -> float:
    """
    Feature 17 (AEO): Direct Answer / BLUF (Bottom Line Up Front) score in [0.0, 1.0].
    Evaluates the first 50 words of the chunk for:
      1. Declarative definition/answer structure (0.35)
      2. Optimal opening sentence length (8–35 words) without filler (0.25)
      3. Presence of heading/topic key terms in the first 50 words (0.25)
      4. Concrete specificity (numbers, percentages, or named entities in opening) (0.15)
    """
    words = split_words(chunk_text)
    if not words:
        return 0.0

    first_50_words = words[:50]
    first_50_text = " ".join(first_50_words)
    sentences = split_sentences(chunk_text)
    first_sentence = sentences[0] if sentences else first_50_text
    first_sent_words = split_words(first_sentence)

    score = 0.0

    # 1. Definitional / direct-answer pattern in first 50 words
    if DEFINITIONAL_PATTERNS.search(first_50_text):
        score += 0.35
    elif not first_sentence.strip().endswith(("?", "؟")) and len(first_sent_words) >= 6:
        score += 0.20

    # 2. Optimal opening sentence length (8 to 35 words) & not starting with ambiguous pronoun
    if 8 <= len(first_sent_words) <= 35:
        score += 0.20
    elif 5 <= len(first_sent_words) <= 45:
        score += 0.10
    if not AMBIGUOUS_PRONOUN_START.search(first_sentence):
        score += 0.05

    # 3. Topic / heading term grounding in first 50 words
    anchor_terms = {
        t.lower()
        for t in split_words(f"{heading_text} {topic}")
        if len(t) > 2 and t.lower() not in STOPWORDS_EN
    }
    first_50_lower = {w.lower() for w in first_50_words}
    if anchor_terms:
        overlap = len(anchor_terms & first_50_lower) / float(len(anchor_terms))
        score += 0.25 * min(1.0, overlap * 1.5)
    else:
        score += 0.15

    # 4. Quantitative or capitalized entity specificity in opening
    has_numeric = bool(re.search(r"\b\d+(?:\.\d+)?%?\b", first_50_text))
    has_capitalized_entity = any(w[0].isupper() and len(w) > 2 for w in first_50_words[1:])
    if has_numeric or has_capitalized_entity:
        score += 0.15

    return round(float(np.clip(score, 0.0, 1.0)), 4)


def compute_entity_clarity_score(chunk_text: str) -> float:
    """
    Feature 18 (AIO — seo_layers_comparison.md):
    Measures Entity Clarity within a 2-sentence sliding window in [0.0, 1.0]:
      - Presence of explicit named entities / capitalized terms / acronyms
      - Contextual definition or apposition within the same or adjacent sentence (2-sentence window)
      - Low ambiguous pronoun-start ratio (sentences not starting with ungrounded 'It', 'They', 'This')
    """
    sentences = split_sentences(chunk_text)
    if not sentences:
        return 0.0

    entity_pattern = re.compile(r"\b[A-Z][a-zA-Z0-9_-]{2,}\b")
    defined_windows = 0
    entity_windows = 0

    for i in range(len(sentences)):
        window_text = " ".join(sentences[i : min(len(sentences), i + 2)])
        entities = entity_pattern.findall(window_text)
        if entities:
            entity_windows += 1
            if (
                DEFINITIONAL_PATTERNS.search(window_text)
                or "(" in window_text
                or ":" in window_text
                or "—" in window_text
                or "," in window_text
            ):
                defined_windows += 1

    window_clarity = (defined_windows / float(entity_windows)) if entity_windows > 0 else 0.35

    ambiguous_starts = sum(1 for s in sentences if AMBIGUOUS_PRONOUN_START.search(s))
    pronoun_clarity = 1.0 - (ambiguous_starts / float(len(sentences)))

    composite = 0.60 * window_clarity + 0.40 * pronoun_clarity
    return round(float(np.clip(composite, 0.0, 1.0)), 4)


def compute_scannability_score(
    chunk_text: str,
    word_count: int,
    sentence_count: int,
    heading_depth: int,
    has_list: bool,
    has_table: bool,
) -> float:
    """
    Feature 19 (SXO — seo_layers_comparison.md):
    Composite of ParagraphBrevity + BulletRatio + SubheadingDensity in [0.0, 1.0].
    """
    if word_count <= 0:
        return 0.0

    # 1. Paragraph & sentence brevity (avoid > 150-word unbroken walls of text)
    paragraphs = [p.strip() for p in chunk_text.split("\n") if p.strip()]
    avg_para_words = word_count / float(max(1, len(paragraphs)))
    avg_sent_words = word_count / float(max(1, sentence_count))

    if avg_para_words <= 65 and avg_sent_words <= 22:
        paragraph_brevity = 1.0
    elif avg_para_words <= 110 and avg_sent_words <= 28:
        paragraph_brevity = 0.75
    elif avg_para_words <= 160:
        paragraph_brevity = 0.45
    else:
        paragraph_brevity = 0.20

    # 2. Bullet / Table structured layout bonus
    if has_list and has_table:
        bullet_ratio = 1.0
    elif has_list or has_table:
        bullet_ratio = 0.85
    else:
        bullet_ratio = 0.30

    # 3. Subheading anchor presence
    subheading_density = 1.0 if heading_depth >= 1 else 0.35

    score = 0.45 * paragraph_brevity + 0.35 * bullet_ratio + 0.20 * subheading_density
    return round(float(np.clip(score, 0.0, 1.0)), 4)


def compute_structured_answer_density(
    chunk_text: str,
    has_list: bool,
    has_table: bool,
    has_code: bool,
    has_faq_pattern: bool,
) -> float:
    """
    Feature 20 (AEO): Density of extractable structured elements (lists, tables, code,
    FAQ patterns, quantitative facts/metrics, and key-value definitions) in [0.0, 1.0].
    """
    score = 0.0
    if has_list:
        score += 0.25
    if has_table:
        score += 0.25
    if has_code:
        score += 0.15
    if has_faq_pattern:
        score += 0.20

    numeric_facts = re.findall(r"\b\d+(?:\.\d+)?(?:\s*%|\s*ms|\s*s|\s*x|\b)", chunk_text)
    if len(numeric_facts) >= 2:
        score += 0.15
    elif len(numeric_facts) == 1:
        score += 0.08

    if DEFINITIONAL_PATTERNS.search(chunk_text):
        score += 0.15

    return round(float(np.clip(score, 0.0, 1.0)), 4)


def extract_chunk_features_1_to_20(
    chunk_text: str,
    heading_text: str = "",
    heading_depth: int = 0,
    heading_path: str = "",
    position_ratio: float = 0.0,
    has_list: bool = False,
    has_table: bool = False,
    has_code: bool = False,
    link_count: int = 0,
    topic: str = "",
) -> ChunkFeatures28:
    """
    Compute all 20 static chunk features (Features 1–20) and initialize Features 21–28
    to their schema defaults for later population by Module 2 Retrieval & JEV Engine.
    """
    words = split_words(chunk_text)
    sentences = split_sentences(chunk_text)

    word_count = len(words)
    sentence_count = max(1, len(sentences)) if word_count > 0 else 0
    char_count = len(chunk_text)
    clamped_depth = int(np.clip(heading_depth, 0, 6))
    clamped_pos = round(float(np.clip(position_ratio, 0.0, 1.0)), 4)

    has_question, has_faq_pattern = detect_question_and_faq_pattern(heading_text, chunk_text)
    kw_density = compute_keyword_density(words, topic)
    avg_sent_len = round(word_count / float(max(1, sentence_count)), 2) if word_count > 0 else 0.0
    readability = compute_flesch_reading_ease(words, sentence_count)

    lower_words = [w.lower() for w in words]
    unique_ratio = (
        round(len(set(lower_words)) / float(len(lower_words)), 4) if lower_words else 0.0
    )

    inline_links = len(re.findall(r"https?://\S+", chunk_text)) + max(0, int(link_count))
    link_density = (
        round(float(np.clip((inline_links * 2.0) / float(max(1, word_count)), 0.0, 1.0)), 4)
        if word_count > 0
        else 0.0
    )

    h_relevance = compute_heading_relevance(heading_text, heading_path, words, topic)
    direct_answer = compute_direct_answer_bluf_score(chunk_text, heading_text, topic)
    entity_clarity = compute_entity_clarity_score(chunk_text)
    scannability = compute_scannability_score(
        chunk_text=chunk_text,
        word_count=word_count,
        sentence_count=sentence_count,
        heading_depth=clamped_depth,
        has_list=has_list,
        has_table=has_table,
    )
    structured_density = compute_structured_answer_density(
        chunk_text=chunk_text,
        has_list=has_list,
        has_table=has_table,
        has_code=has_code,
        has_faq_pattern=has_faq_pattern,
    )

    return ChunkFeatures28(
        word_count=word_count,
        sentence_count=sentence_count,
        char_count=char_count,
        heading_depth=clamped_depth,
        position_ratio=clamped_pos,
        has_list=has_list,
        has_table=has_table,
        has_code=has_code,
        has_question=has_question,
        keyword_density=kw_density,
        avg_sentence_length=avg_sent_len,
        readability_score=readability,
        unique_word_ratio=unique_ratio,
        link_density=link_density,
        heading_relevance=h_relevance,
        has_faq_pattern=has_faq_pattern,
        direct_answer_score=direct_answer,
        entity_clarity=entity_clarity,
        scannability_score=scannability,
        structured_answer_density=structured_density,
    )


def populate_retrieval_and_jev_features(
    features: ChunkFeatures28,
    bm25_score: float = 0.0,
    dense_similarity: float = 0.0,
    hybrid_rrf_score: float = 0.0,
    retrieval_frequency: float = 0.0,
    avg_rank: float = 6.0,
    rank_consistency: float = 0.0,
    jev_colbert_maxsim: Optional[float] = None,
    jev_context_drift: Optional[float] = None,
) -> ChunkFeatures28:
    """
    Populate Features 21–28 on an existing ChunkFeatures28 instance after retrieval simulation and JEV scoring.
    """
    features.bm25_score = round(max(0.0, float(bm25_score)), 4)
    features.dense_similarity = round(float(np.clip(dense_similarity, 0.0, 1.0)), 4)
    features.hybrid_rrf_score = round(float(np.clip(hybrid_rrf_score, 0.0, 1.0)), 4)
    features.retrieval_frequency = round(float(np.clip(retrieval_frequency, 0.0, 1.0)), 4)
    features.avg_rank = round(max(1.0, float(avg_rank)), 4)
    features.rank_consistency = round(max(0.0, float(rank_consistency)), 4)
    if jev_colbert_maxsim is not None:
        features.jev_colbert_maxsim = round(float(np.clip(jev_colbert_maxsim, 0.0, 1.0)), 4)
    if jev_context_drift is not None:
        features.jev_context_drift = round(float(np.clip(jev_context_drift, 0.0, 1.0)), 4)
    return features

