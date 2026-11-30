"""
Module 16 — Content Authenticity v2: Signals S1–S7, Logistic + Isotonic Calibrated
AI-Likeness Band, Information Gain (IG), Generic Content Score & Site-Level Distribution
(V-04, V-05, V-06, V-55).
Implements exact methodology.md §11 equations.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Callable, List, Optional, Sequence, Set, Tuple

import numpy as np

from contracts.common import AILikenessBand
from contracts.core_schemas import ContentChunk
from contracts.v2_schemas import AILikenessSignals, SectionInformationGain
from core.embedder.bge_embedder import BGEEmbedder
from core.retrieval.interfaces import EmbeddingModelProtocol

LEXICON_VERSION = "1.0.0"

# Versioned English & Urdu stock-phrase / "AI-slop" lexicons (S4)
STOCK_PHRASES_EN_V1: List[str] = [
    "delve into",
    "in today's fast-paced digital landscape",
    "in today's digital age",
    "testament to",
    "tapestry of",
    "beacon of",
    "unlock the full potential",
    "game-changer",
    "paradigm shift",
    "seamlessly integrate",
    "it is important to note that",
    "in conclusion, by leveraging",
    "revolutionize the way",
    "embark on a journey",
    "navigating the complexities of",
    "furthermore, it is crucial",
    "moreover, in the realm of",
    "cutting-edge solution",
]

STOCK_PHRASES_UR_V1: List[str] = [
    "آج کے جدید دور میں",
    "مزید برآں یہ بات قابل ذکر ہے",
    "انقلابی تبدیلی",
    "بے مثال کامیابی",
    "مختصر یہ کہ اس جدید دور میں",
    "ہمہ گیر ترقی",
]

FIRST_HAND_MARKERS_RE = re.compile(
    r"\b(?:we\s+(?:tested|measured|benchmarked|crawled|analyzed|built|observed)|"
    r"in\s+our\s+(?:benchmark|experiment|dataset|study|production|audit)|"
    r"our\s+(?:team|engineers|researchers|data\s+shows)|"
    r"case\s+study|ہم\s+نے\s+تجربہ\s+کیا|ہماری\s+تحقیق)\b",
    re.I,
)

FACT_UNIT_DATE_RE = re.compile(
    r"(?:\$\s*\d+(?:\.\d+)?|\b\d+(?:\.\d+)?\s*(?:%|ms|s|kb|mb|gb|tb|x|fps|hz|days|hours|months|years|users|pages)\b|\b20[12]\d\b)",
    re.I,
)

CAPITALIZED_ENTITY_RE = re.compile(r"\b[A-Z][a-zA-Z0-9_\-]{2,}(?:\s+[A-Z][a-zA-Z0-9_\-]{2,})*\b")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?۔])\s+")
WORD_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)


def _split_sentences(text: str) -> List[str]:
    return [s.strip() for s in SENTENCE_SPLIT_RE.split(text.strip()) if len(s.strip()) >= 8]


def _tokenize_words(text: str) -> List[str]:
    return [w.lower() for w in WORD_RE.findall(text) if w.strip()]


def compute_s1_predictability(text: str) -> Tuple[float, List[str]]:
    """
    S1: Predictability proxy, normalized to [0, 1] where higher = more predictable.
    No local language model is installed, so perplexity is approximated by word-bigram
    conditional entropy and character-trigram entropy. Also returns up to 2 highly
    predictable sentences.
    """
    words = _tokenize_words(text)
    if len(words) < 10:
        return 0.5, []

    # Compute word-bigram transition entropy and repetition regularity
    bigrams = [(words[i], words[i + 1]) for i in range(len(words) - 1)]
    unigram_counts = Counter(words)
    bigram_counts = Counter(bigrams)

    cond_entropies: List[float] = []
    for (w1, w2), b_cnt in bigram_counts.items():
        p_w2_given_w1 = b_cnt / float(max(1, unigram_counts[w1]))
        cond_entropies.append(-p_w2_given_w1 * math.log2(max(1e-9, p_w2_given_w1)))

    mean_cond_H = sum(cond_entropies) / max(1, len(cond_entropies))
    # Character trigram entropy
    clean_chars = re.sub(r"\s+", " ", text.lower().strip())
    if len(clean_chars) >= 12:
        trigrams = [clean_chars[i : i + 3] for i in range(len(clean_chars) - 2)]
        tri_counts = Counter(trigrams)
        total_tri = float(len(trigrams))
        char_H = -sum((c / total_tri) * math.log2(c / total_tri) for c in tri_counts.values())
        # Typical rich human English char trigram H is ~7.5-9.5; repetitive/predictable is lower
        char_pred = max(0.0, min(1.0, (8.8 - char_H) / 4.0))
    else:
        char_pred = 0.5

    # Combine conditional entropy and char predictability
    s1 = max(0.0, min(1.0, 0.55 * (1.0 - min(1.0, mean_cond_H * 2.2)) + 0.45 * char_pred))

    sents = _split_sentences(text)
    scored_sents: List[Tuple[float, str]] = []
    for s in sents:
        sw = _tokenize_words(s)
        if len(sw) >= 6:
            unique_ratio = len(set(sw)) / float(len(sw))
            scored_sents.append((1.0 - unique_ratio, s))
    scored_sents.sort(key=lambda item: item[0], reverse=True)
    top_sents = [s for _, s in scored_sents[:2]]
    return round(s1, 4), top_sents


def compute_s2_burstiness_low_variance(text: str) -> Tuple[float, List[str]]:
    """
    S2: Burstiness (variance of sentence length and per-sentence lexical entropy).
    Normalized to [0, 1] where higher = LOW variance (uniform, robotic sentence rhythm).
    """
    sents = _split_sentences(text)
    if len(sents) < 3:
        return 0.5, []

    lengths = [float(len(_tokenize_words(s))) for s in sents if _tokenize_words(s)]
    if len(lengths) < 3:
        return 0.5, []

    mean_len = sum(lengths) / len(lengths)
    if mean_len <= 1e-6:
        return 0.5, []
    std_len = math.sqrt(sum((x - mean_len) ** 2 for x in lengths) / len(lengths))
    cv = std_len / mean_len  # Coefficient of variation: humans typically >= 0.45, uniform AI ~ 0.10-0.25

    # Map CV to [0, 1] low-variance signal: CV=0.0 -> 1.0, CV>=0.60 -> 0.05
    s2 = max(0.0, min(1.0, 1.0 - (cv / 0.60)))

    # Evidence sentence: sentence closest to the uniform mean length
    closest = sorted(sents, key=lambda s: abs(len(_tokenize_words(s)) - mean_len))
    return round(s2, 4), closest[:1]


def compute_s3_low_lexical_diversity(text: str) -> float:
    """
    S3: Low lexical diversity & n-gram repetition in [0, 1].
    """
    words = _tokenize_words(text)
    if len(words) < 15:
        return 0.5

    # Moving-average Type-Token Ratio (window = 40 words)
    win = min(40, len(words))
    ttrs: List[float] = []
    for i in range(0, len(words) - win + 1, max(1, win // 2)):
        segment = words[i : i + win]
        ttrs.append(len(set(segment)) / float(len(segment)))
    mattr = sum(ttrs) / max(1, len(ttrs))

    # 3-gram repetition rate
    if len(words) >= 6:
        trigrams = [tuple(words[i : i + 3]) for i in range(len(words) - 2)]
        rep_ratio = 1.0 - (len(set(trigrams)) / float(len(trigrams)))
    else:
        rep_ratio = 0.0

    low_div = 0.65 * (1.0 - mattr) + 0.35 * min(1.0, rep_ratio * 3.0)
    return round(max(0.0, min(1.0, low_div)), 4)


def compute_s4_stock_phrase_density(
    text: str,
    custom_lexicon: Optional[Sequence[str]] = None,
) -> Tuple[float, List[str]]:
    """
    S4: Stock-phrase / 'AI-slop' lexicon density in [0, 1] across English & Urdu lexicons.
    Returns (s4_score, matching_evidence_sentences).
    """
    words = _tokenize_words(text)
    if not words:
        return 0.0, []

    lexicon = list(STOCK_PHRASES_EN_V1) + list(STOCK_PHRASES_UR_V1)
    if custom_lexicon:
        lexicon.extend(custom_lexicon)

    low_text = text.lower()
    total_hits = 0
    for phrase in lexicon:
        p_low = phrase.lower().strip()
        if p_low and p_low in low_text:
            total_hits += low_text.count(p_low)

    # Hits per 100 words; >= 3 stock phrases per 100 words saturates S4 -> 1.0
    hits_per_100 = (total_hits * 100.0) / max(1.0, float(len(words)))
    s4 = max(0.0, min(1.0, hits_per_100 / 3.0))

    matching_sents: List[str] = []
    for s in _split_sentences(text):
        s_low = s.lower()
        if any(p.lower() in s_low for p in lexicon):
            matching_sents.append(s)

    return round(s4, 4), matching_sents[:3]


def compute_s5_template_skeleton_similarity(
    target_headings_or_tags: Sequence[str],
    other_site_skeletons: Optional[Sequence[Sequence[str]]] = None,
) -> float:
    """
    S5: Template skeleton similarity across pages of the same site (V-06).
    Detects mass-produced programmatic pages with near-identical heading/DOM skeletons.
    """
    if not target_headings_or_tags or not other_site_skeletons:
        return 0.0

    t_norm = [h.strip().lower() for h in target_headings_or_tags if h.strip()]
    if not t_norm:
        return 0.0
    t_set = set(t_norm)

    sims: List[float] = []
    for other in other_site_skeletons:
        o_norm = [h.strip().lower() for h in other if h.strip()]
        if not o_norm:
            continue
        o_set = set(o_norm)
        jaccard = len(t_set & o_set) / float(max(1, len(t_set | o_set)))
        # Order-aware prefix match ratio
        min_len = min(len(t_norm), len(o_norm))
        max_len = max(len(t_norm), len(o_norm))
        pos_matches = sum(1 for i in range(min_len) if t_norm[i] == o_norm[i])
        order_sim = pos_matches / float(max(1, max_len))
        sims.append(0.5 * jaccard + 0.5 * order_sim)

    if not sims:
        return 0.0
    return round(max(0.0, min(1.0, sum(sims) / len(sims))), 4)


def compute_s6_first_hand_evidence_absence(
    text: str,
    has_named_author: bool = False,
    has_original_media: bool = False,
    has_expert_quotes: bool = False,
) -> float:
    """
    S6: First-hand evidence absence in [0, 1].
    Penalizes lack of empirical first-person markers, sourced stats/units, quotes,
    named author, and original media.
    """
    has_first_hand_text = bool(FIRST_HAND_MARKERS_RE.search(text))
    fact_matches = FACT_UNIT_DATE_RE.findall(text)
    has_dense_facts = len(fact_matches) >= 2
    has_quotes = has_expert_quotes or ('"' in text and len(re.findall(r'"[^"]{15,}"', text)) >= 1)

    present_score = 0.0
    if has_first_hand_text:
        present_score += 0.35
    if has_dense_facts:
        present_score += 0.25
    if has_quotes:
        present_score += 0.15
    if has_named_author:
        present_score += 0.15
    if has_original_media:
        present_score += 0.10

    absence = 1.0 - min(1.0, present_score)
    return round(max(0.0, min(1.0, absence)), 4)


def _extract_unique_facts(text: str) -> Set[str]:
    """Extract normalized numeric-unit/date facts and capitalized multi-word entities."""
    facts: Set[str] = set()
    for m in FACT_UNIT_DATE_RE.findall(text):
        facts.add(re.sub(r"\s+", "", m.lower()))
    for ent in CAPITALIZED_ENTITY_RE.findall(text):
        if len(ent) >= 4 and ent.lower() not in {"this", "that", "what", "when", "where", "which"}:
            facts.add(ent.lower())
    return facts


def compute_section_information_gains(
    target_chunks: Sequence[ContentChunk],
    competitor_chunks: Sequence[ContentChunk],
    embedder: Optional[EmbeddingModelProtocol] = None,
) -> Tuple[List[SectionInformationGain], float, int]:
    """
    Compute exact Information Gain per chunk vs reference corpus R (methodology.md §11):
      IG(c) = 1 - max_{r in R} cos(E_c, E_r)
    and count unique facts (numbers with units/dates & entities absent from R).
    Returns (section_gains, mean_ig, total_unique_facts).
    """
    if not target_chunks:
        return [], 0.5, 0

    emb = embedder or BGEEmbedder()
    t_texts = [c.text for c in target_chunks]
    t_vecs = np.asarray(emb.encode(t_texts), dtype=np.float32)
    if t_vecs.ndim == 1:
        t_vecs = t_vecs.reshape(1, -1)
    # Unit-normalize
    t_norms = np.linalg.norm(t_vecs, axis=1, keepdims=True)
    t_norms = np.where(t_norms < 1e-12, 1.0, t_norms)
    t_units = t_vecs / t_norms

    comp_facts: Set[str] = set()
    for cc in competitor_chunks:
        comp_facts.update(_extract_unique_facts(cc.text))

    if competitor_chunks:
        c_texts = [c.text for c in competitor_chunks]
        c_vecs = np.asarray(emb.encode(c_texts), dtype=np.float32)
        if c_vecs.ndim == 1:
            c_vecs = c_vecs.reshape(1, -1)
        c_norms = np.linalg.norm(c_vecs, axis=1, keepdims=True)
        c_norms = np.where(c_norms < 1e-12, 1.0, c_norms)
        c_units = c_vecs / c_norms
        sim_matrix = np.matmul(t_units, c_units.T)
    else:
        sim_matrix = None

    section_items: List[SectionInformationGain] = []
    ig_values: List[float] = []
    total_unique = 0

    for idx, chunk in enumerate(target_chunks):
        chunk_facts = _extract_unique_facts(chunk.text)
        unique_facts = chunk_facts - comp_facts if competitor_chunks else chunk_facts
        u_cnt = len(unique_facts)
        total_unique += u_cnt

        if sim_matrix is not None and sim_matrix.shape[1] > 0:
            max_cos = float(np.clip(np.max(sim_matrix[idx]), 0.0, 1.0))
            raw_ig = 1.0 - max_cos
            # Blend with share of unique facts when chunk contains factual claims (methodology.md §11)
            fact_share = (u_cnt / float(len(chunk_facts))) if chunk_facts else raw_ig
            ig = max(0.0, min(1.0, 0.75 * raw_ig + 0.25 * fact_share))
        else:
            ig = min(1.0, 0.55 + 0.05 * u_cnt)

        ig_values.append(ig)
        section_items.append(
            SectionInformationGain(
                chunk_id=chunk.chunk_id,
                heading=chunk.heading_text or chunk.heading_path or f"Section {idx + 1}",
                information_gain=round(ig, 4),
                unique_facts_count=u_cnt,
            )
        )

    mean_ig = sum(ig_values) / float(len(ig_values))
    return section_items, round(mean_ig, 4), total_unique


MIN_WORDS_FOR_BAND = 60

# Heuristic starting priors for the logistic combiner (methodology.md Part 2 honesty rule:
# weights are starting heuristics, re-fitted on the labelled corpus by AILikenessCalibrator).
HEURISTIC_PRIOR_INTERCEPT = -2.15
HEURISTIC_PRIOR_WEIGHTS: Tuple[float, ...] = (0.75, 0.70, 0.55, 1.35, 0.45, 0.65, 0.60)


def signals_to_vector(signals: AILikenessSignals) -> List[float]:
    """Return S1–S7 as an ordered feature vector."""
    return [
        signals.s1_predictability_perplexity,
        signals.s2_burstiness_low_variance,
        signals.s3_low_lexical_diversity,
        signals.s4_stock_phrase_density,
        signals.s5_template_skeleton_similarity,
        signals.s6_first_hand_evidence_absence,
        signals.s7_low_information_gain,
    ]


def band_from_probability(prob: float) -> AILikenessBand:
    """Map P(AI-like) to band: Low (< 0.30), Medium (0.30–0.60), High (> 0.60)."""
    if prob < 0.30:
        return AILikenessBand.LOW
    if prob <= 0.60:
        return AILikenessBand.MEDIUM
    return AILikenessBand.HIGH


def classify_ai_likeness_band(
    signals: AILikenessSignals,
    word_count: int,
    language_supported: bool = True,
    probability_fn: Optional[Callable[[AILikenessSignals], float]] = None,
) -> Tuple[AILikenessBand, float]:
    """
    Combine normalized signals S1–S7 via a logistic model (methodology.md §11):
      P(AI-like | x) = sigma(beta_0 + sum_k beta_k * S_k(x))
    `probability_fn` is a fitted logistic + isotonic calibrator; without it the heuristic
    priors are used. Returns INCONCLUSIVE if word_count < 60 or language is unsupported.
    """
    if not language_supported or word_count < MIN_WORDS_FOR_BAND:
        return AILikenessBand.INCONCLUSIVE, 0.50

    if probability_fn is not None:
        prob = float(probability_fn(signals))
    else:
        linear = HEURISTIC_PRIOR_INTERCEPT + sum(
            w * s for w, s in zip(HEURISTIC_PRIOR_WEIGHTS, signals_to_vector(signals))
        )
        prob = 1.0 / (1.0 + math.exp(-linear))
    prob = max(0.01, min(0.99, prob))
    return band_from_probability(prob), round(prob, 4)


def compute_generic_content_score(
    mean_information_gain: float,
    stock_phrase_density: float,
    no_first_hand_evidence: float,
) -> float:
    """
    Exact Generic Content Score formula (methodology.md §11):
      Generic = 100 * [ 0.5 * (1 - mean_IG) + 0.3 * StockPhraseDensity + 0.2 * NoFirstHandEvidence ]
    Lower is better.
    """
    ig_clamped = max(0.0, min(1.0, mean_information_gain))
    s4_clamped = max(0.0, min(1.0, stock_phrase_density))
    s6_clamped = max(0.0, min(1.0, no_first_hand_evidence))
    score = 100.0 * (0.50 * (1.0 - ig_clamped) + 0.30 * s4_clamped + 0.20 * s6_clamped)
    return round(max(0.0, min(100.0, score)), 2)

