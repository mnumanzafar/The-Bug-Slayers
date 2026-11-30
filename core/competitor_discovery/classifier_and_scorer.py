"""
Module 11 (V-01, V-02, V-03): Competitor Domain Classifier, CompScore Calculator
with Weight Renormalization, and Confirmation Evaluator (methodology.md §6).
"""
from __future__ import annotations

import re
from typing import List, Optional, Sequence, Tuple

import numpy as np

from contracts.common import CompetitorClass, CompetitorConfirmation
from contracts.core_schemas import ContentChunk, SubQuestion
from core.backlinks.cdx_analyzer import extract_domain
from core.coverage.opportunity_finder import extract_named_and_technical_entities
from core.embedder.bge_embedder import BGEEmbedder
from core.retrieval.interfaces import EmbeddingModelProtocol

SERP_AGGREGATOR_DOMAINS = (
    "reddit.com",
    "quora.com",
    "medium.com",
    "stackoverflow.com",
    "stackexchange.com",
    "github.com",
    "linkedin.com",
    "youtube.com",
    "pinterest.com",
    "g2.com",
    "capterra.com",
    "trustpilot.com",
    "yelp.com",
)

AUTHORITY_REFERENCE_DOMAINS = (
    "wikipedia.org",
    "wikimedia.org",
    "wikidata.org",
    "w3.org",
    "ietf.org",
    "iso.org",
    "schema.org",
    "arxiv.org",
    "doi.org",
    "ncbi.nlm.nih.gov",
    "pubmed.ncbi.nlm.nih.gov",
    "nist.gov",
    "who.int",
)

COMMERCIAL_SIGNAL_REGEX = re.compile(
    r"\b(?:pricing|free\s+trial|book\s+a\s+demo|request\s+demo|enterprise\s+plan|"
    r"get\s+started|buy\s+now|start\s+for\s+free|platform|product\s+tour|customers|saas)\b",
    re.IGNORECASE,
)


def _unit_rows(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.where(norms < 1e-12, 1.0, norms)
    return (mat / norms).astype(np.float32)


def classify_candidate_domain(
    url: str,
    candidate_text: str = "",
    sem_sim_topk: float = 0.50,
) -> Tuple[CompetitorClass, float]:
    """
    Classify a candidate URL/page into one of the 5 `CompetitorClass` categories
    and return `(competitor_class, type_penalty)` (methodology.md §6):
      - `authority_reference`: Wikipedia, .gov, .edu, standards bodies (penalty = 0.18)
      - `serp_aggregator`: Reddit, Quora, Medium, StackOverflow, G2 (penalty = 0.15)
      - `unrelated`: semantic similarity < 0.22 (penalty = 0.25)
      - `direct_competitor`: commercial product/service signals (penalty = 0.0)
      - `content_competitor`: informational guide/article on same topic (penalty = 0.0)
    """
    host = extract_domain(url)
    if any(host.endswith(suf) for suf in (".gov", ".gov.uk", ".edu", ".ac.uk")) or any(
        host == dom or host.endswith("." + dom) for dom in AUTHORITY_REFERENCE_DOMAINS
    ):
        return CompetitorClass.AUTHORITY_REFERENCE, 0.18

    if any(host == dom or host.endswith("." + dom) for dom in SERP_AGGREGATOR_DOMAINS):
        return CompetitorClass.SERP_AGGREGATOR, 0.15

    if sem_sim_topk < 0.22:
        return CompetitorClass.UNRELATED, 0.25

    url_lower = url.lower()
    if COMMERCIAL_SIGNAL_REGEX.search(candidate_text or "") or any(
        tok in url_lower for tok in ("/pricing", "/product", "/solutions", "/platform", "/features")
    ):
        return CompetitorClass.DIRECT_COMPETITOR, 0.0

    return CompetitorClass.CONTENT_COMPETITOR, 0.0


def compute_semantic_similarity_metrics(
    target_chunks: Sequence[ContentChunk],
    candidate_chunks: Sequence[ContentChunk],
    embedder: Optional[EmbeddingModelProtocol] = None,
    top_k: int = 5,
) -> Tuple[float, float]:
    """
    Compute `(sem_sim_topk, centroid_cosine)` between target page chunks T and candidate chunks d
    (methodology.md §6):
      - `sem_sim_topk`: average of top-k (k=5) best chunk-to-chunk cosine similarities
      - `centroid_cosine`: cosine similarity between mean chunk embeddings
    """
    if not target_chunks or not candidate_chunks:
        return 0.0, 0.0

    emb_model = embedder or BGEEmbedder()
    t_texts = [f"{c.heading_text}: {c.text}" for c in target_chunks]
    d_texts = [f"{c.heading_text}: {c.text}" for c in candidate_chunks]

    t_mat = _unit_rows(np.asarray(emb_model.encode(t_texts), dtype=np.float32))
    d_mat = _unit_rows(np.asarray(emb_model.encode(d_texts), dtype=np.float32))

    sim_matrix = np.clip(t_mat @ d_mat.T, 0.0, 1.0)
    # For each target chunk, best match in candidate page
    best_per_target = np.max(sim_matrix, axis=1)
    sorted_best = np.sort(best_per_target)[::-1]
    k_val = max(1, min(int(top_k), len(sorted_best)))
    sem_sim_topk = round(float(np.clip(np.mean(sorted_best[:k_val]), 0.0, 1.0)), 4)

    t_centroid = _unit_rows(np.mean(t_mat, axis=0, keepdims=True))[0]
    d_centroid = _unit_rows(np.mean(d_mat, axis=0, keepdims=True))[0]
    centroid_cos = round(float(np.clip(np.dot(t_centroid, d_centroid), 0.0, 1.0)), 4)

    return sem_sim_topk, centroid_cos


def compute_entity_jaccard_overlap(
    target_chunks: Sequence[ContentChunk],
    candidate_chunks: Sequence[ContentChunk],
) -> float:
    """
    Compute Jaccard overlap of named & technical entity sets between target T and candidate d.
    """
    t_entities = {k.lower() for k in extract_named_and_technical_entities(target_chunks).keys()}
    d_entities = {k.lower() for k in extract_named_and_technical_entities(candidate_chunks).keys()}
    if not t_entities and not d_entities:
        return 0.0
    union = t_entities | d_entities
    if not union:
        return 0.0
    return round(float(len(t_entities & d_entities) / float(len(union))), 4)


def compute_sub_question_overlap(
    sub_questions: Sequence[SubQuestion],
    candidate_chunks: Sequence[ContentChunk],
    embedder: Optional[EmbeddingModelProtocol] = None,
    coverage_threshold: float = 0.65,
) -> Tuple[float, List[str]]:
    """
    Compute the share of target sub-questions (M3) for which the candidate page scores
    >= `coverage_threshold` (default 0.65, methodology.md §6).
    Returns `(overlap_ratio, overlapping_sub_question_texts)`.
    """
    if not sub_questions or not candidate_chunks:
        return 0.0, []

    emb_model = embedder or BGEEmbedder()
    q_texts = [sq.text for sq in sub_questions]
    d_texts = [f"{c.heading_text}: {c.text}" for c in candidate_chunks]

    q_mat = _unit_rows(np.asarray(emb_model.encode(q_texts), dtype=np.float32))
    d_mat = _unit_rows(np.asarray(emb_model.encode(d_texts), dtype=np.float32))

    sim_mat = np.clip(q_mat @ d_mat.T, 0.0, 1.0)
    max_per_q = np.max(sim_mat, axis=1)

    covered_qs: List[str] = []
    for idx, sq in enumerate(sub_questions):
        # Also award lexical keyword coverage bonus so exact term matches in headings/body register
        q_words = {w.lower() for w in re.findall(r"\w+", sq.text) if len(w) > 3}
        best_lex = 0.0
        if q_words:
            for dt in d_texts:
                dt_lower = dt.lower()
                hits = sum(1 for w in q_words if w in dt_lower)
                best_lex = max(best_lex, hits / float(len(q_words)))
        effective_cov = max(float(max_per_q[idx]), 0.55 * float(max_per_q[idx]) + 0.45 * best_lex)
        if effective_cov >= coverage_threshold:
            covered_qs.append(sq.text)

    ratio = round(float(len(covered_qs) / float(len(sub_questions))), 4)
    return ratio, covered_qs


def compute_comp_score(
    sem_sim_topk: float,
    serp_freq: float,
    ai_mention_freq: float,
    entity_overlap_jaccard: float,
    type_penalty: float = 0.0,
    has_search_api: bool = False,
    has_llm_api: bool = False,
    weights: Tuple[float, float, float, float] = (0.40, 0.25, 0.20, 0.15),
) -> float:
    """
    Canonical `CompScore(d)` calculator with weight renormalization (methodology.md §6):
      CompScore(d) = w_1 * SemSim(T, d) + w_2 * SERPFreq(d) + w_3 * AIMention(d) + w_4 * EntityOverlap(T, d) - TypePenalty(d)
    Default weights: w_1 = 0.40, w_2 = 0.25, w_3 = 0.20, w_4 = 0.15.
    When `has_search_api=False`, w_2 is excluded and remaining weights are renormalized.
    When `has_llm_api=False`, w_3 is excluded and remaining weights are renormalized.
    """
    w1, w2, w3, w4 = weights
    active_terms: List[Tuple[float, float]] = [
        (w1, float(np.clip(sem_sim_topk, 0.0, 1.0))),
        (w4, float(np.clip(entity_overlap_jaccard, 0.0, 1.0))),
    ]
    if has_search_api:
        active_terms.append((w2, float(np.clip(serp_freq, 0.0, 1.0))))
    if has_llm_api:
        active_terms.append((w3, float(np.clip(ai_mention_freq, 0.0, 1.0))))

    w_sum = sum(w for w, _ in active_terms)
    if w_sum <= 1e-9:
        return 0.0

    weighted_positive = sum(w * val for w, val in active_terms) / float(w_sum)
    final_score = weighted_positive - float(np.clip(type_penalty, 0.0, 1.0))
    return round(float(np.clip(final_score, 0.0, 1.0)), 4)


def evaluate_competitor_confirmation(
    comp_score: float,
    sub_question_overlap_ratio: float,
) -> CompetitorConfirmation:
    """
    "Is this really your competitor?" confirmation threshold (methodology.md §6, V-02):
      - `confirmed` if CompScore >= 0.55 AND sub-question overlap >= 0.30
      - `weak` if CompScore >= 0.40
      - `not a content competitor` otherwise
    """
    if comp_score >= 0.55 and sub_question_overlap_ratio >= 0.30:
        return CompetitorConfirmation.CONFIRMED
    if comp_score >= 0.40:
        return CompetitorConfirmation.WEAK
    return CompetitorConfirmation.NOT_COMPETITOR

