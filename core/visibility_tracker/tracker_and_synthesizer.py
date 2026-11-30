"""
Module 14.2 & 14.3 — Multi-LLM Visibility Tracker & Mini-Answer Synthesizer (V-11 to V-14).
Implements:
- Observed Multi-LLM tracking (brand mentions, domain citations, rank of first mention, local sentiment)
- Share of Model (SoM), Citation Share (CS), Position-Weighted Visibility (PWV)
- 95% Wilson Score Confidence Intervals (methodology.md §9)
- Split-Half Reliability across prompt halves
- Citation Gap detection (competitor cited >= 50% of runs, target 0%)
- Mini-Answer Synthesizer ("mini-Perplexity") with numbered citations and M4 faithfulness post-check.
"""
from __future__ import annotations

import math
import random
import re
from typing import Dict, List, Literal, Optional, Sequence, Tuple
from urllib.parse import urlparse
from uuid import UUID, uuid4

from contracts.common import EvidenceLabel
from contracts.core_schemas import ContentChunk
from contracts.v2_schemas import (
    CitationGapRow,
    LLMAnswerRecord,
    MiniAnswerCitation,
    MiniAnswerResult,
    PromptItem,
    PromptSetSchema,
    VisibilityMetricSchema,
    VisibilityTrackerResult,
)
from core.rag_evidence.faithfulness_checker import FaithfulnessChecker

URL_EXTRACT_RE = re.compile(r"https?://[^\s\)\]\>\"']+", re.I)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

POSITIVE_LEXICON = {
    "best", "leading", "excellent", "reliable", "fast", "accurate", "recommended",
    "top", "strong", "trusted", "comprehensive", "robust", "superior", "innovative",
}
NEGATIVE_LEXICON = {
    "slow", "buggy", "expensive", "unreliable", "poor", "outdated", "limited",
    "broken", "weak", "lacks", "inferior", "complicated", "inaccurate",
}


def wilson_confidence_interval(
    successes: int,
    total: int,
    z: float = 1.959963984540054,
) -> Tuple[float, float]:
    """
    Compute the exact 95% Wilson score confidence interval for a binomial proportion
    (methodology.md §9).
    """
    if total <= 0:
        return 0.0, 0.0
    n = float(total)
    p = max(0.0, min(1.0, float(successes) / n))
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half_width = (z * math.sqrt((p * (1.0 - p) / n) + (z2 / (4.0 * n * n)))) / denom
    low = max(0.0, min(1.0, center - half_width))
    high = max(0.0, min(1.0, center + half_width))
    return round(low, 4), round(high, 4)


def classify_local_sentiment(text: str) -> Literal["positive", "neutral", "negative"]:
    """Local deterministic lexicon classifier for brand mention sentiment (methodology.md §9)."""
    words = re.findall(r"[a-z]+", text.lower())
    pos = sum(1 for w in words if w in POSITIVE_LEXICON)
    neg = sum(1 for w in words if w in NEGATIVE_LEXICON)
    if pos > neg:
        return "positive"
    if neg > pos:
        return "negative"
    return "neutral"


def _normalize_brand_domain(brand_or_domain: str) -> Tuple[str, str]:
    """Return (brand_token_lower, domain_lower) for matching mentions and citations."""
    clean = brand_or_domain.strip().lower()
    if "://" in clean:
        clean = urlparse(clean).netloc.lower()
    if clean.startswith("www."):
        clean = clean[4:]
    stem = clean.split(".")[0] if "." in clean else clean
    return stem, clean


def extract_mentions_and_citations(
    answer_text: str,
    tracked_brands: Sequence[str],
    explicit_cited_urls: Optional[Sequence[str]] = None,
) -> Tuple[List[str], List[str], Dict[str, int]]:
    """
    Extract cited URLs, mentioned brands (in order of first appearance), and 1-based rank of first mention.
    """
    found_urls = list(explicit_cited_urls or [])
    for m in URL_EXTRACT_RE.findall(answer_text):
        cleaned_u = m.rstrip(".,;:")
        if cleaned_u not in found_urls:
            found_urls.append(cleaned_u)

    low_text = answer_text.lower()
    mention_positions: List[Tuple[int, str]] = []
    for b in tracked_brands:
        stem, dom = _normalize_brand_domain(b)
        pos_candidates: List[int] = []
        if stem:
            idx = low_text.find(stem)
            if idx != -1:
                pos_candidates.append(idx)
        if dom and dom != stem:
            idx_d = low_text.find(dom)
            if idx_d != -1:
                pos_candidates.append(idx_d)
        # Also check if cited URL belongs to brand domain
        for u in found_urls:
            u_host = urlparse(u).netloc.lower()
            if u_host.startswith("www."):
                u_host = u_host[4:]
            if dom and (u_host == dom or u_host.endswith("." + dom)):
                pos_candidates.append(len(low_text) + 1)
        if pos_candidates:
            mention_positions.append((min(pos_candidates), b))

    mention_positions.sort(key=lambda item: item[0])
    mentioned_brands = [b for _, b in mention_positions]
    ranks = {b: idx + 1 for idx, (_, b) in enumerate(mention_positions)}
    return found_urls, mentioned_brands, ranks


def compute_split_half_reliability(
    answers: Sequence[LLMAnswerRecord],
    tracked_brands: Sequence[str],
    seed: int = 42,
) -> Optional[float]:
    """
    Compute split-half reliability (Pearson correlation of brand SoM between two random halves
    of the prompts, methodology.md §9).
    """
    prompt_ids = sorted({a.prompt_id for a in answers}, key=lambda u: str(u))
    if len(prompt_ids) < 2 or len(tracked_brands) < 2:
        return None
    rng = random.Random(seed)
    shuffled = list(prompt_ids)
    rng.shuffle(shuffled)
    mid = len(shuffled) // 2
    half_a_ids = set(shuffled[:mid])
    half_b_ids = set(shuffled[mid:])

    ans_a = [a for a in answers if a.prompt_id in half_a_ids]
    ans_b = [a for a in answers if a.prompt_id in half_b_ids]
    if not ans_a or not ans_b:
        return None

    som_a: List[float] = []
    som_b: List[float] = []
    for brand in tracked_brands:
        stem, dom = _normalize_brand_domain(brand)
        cnt_a = sum(
            1 for a in ans_a
            if any(_normalize_brand_domain(m)[0] == stem or _normalize_brand_domain(m)[1] == dom for m in a.mentioned_brands)
        )
        cnt_b = sum(
            1 for a in ans_b
            if any(_normalize_brand_domain(m)[0] == stem or _normalize_brand_domain(m)[1] == dom for m in a.mentioned_brands)
        )
        som_a.append(cnt_a / len(ans_a))
        som_b.append(cnt_b / len(ans_b))

    mean_a = sum(som_a) / len(som_a)
    mean_b = sum(som_b) / len(som_b)
    num = sum((x - mean_a) * (y - mean_b) for x, y in zip(som_a, som_b))
    den_a = math.sqrt(sum((x - mean_a) ** 2 for x in som_a))
    den_b = math.sqrt(sum((y - mean_b) ** 2 for y in som_b))
    if den_a < 1e-9 or den_b < 1e-9:
        return 1.0 if abs(mean_a - mean_b) < 1e-6 else 0.0
    r = max(-1.0, min(1.0, num / (den_a * den_b)))
    return round(r, 4)


class MiniAnswerSynthesizer:
    """
    Module 14.3 — Simulated 'mini-Perplexity' Answer Synthesizer (V-14).
    Generates answers constrained strictly to retrieved chunks with numbered citations [1], [2],
    and applies M4 FaithfulnessChecker post-verification.
    """

    def __init__(self, faithfulness_checker: Optional[FaithfulnessChecker] = None) -> None:
        self.faithfulness_checker = faithfulness_checker or FaithfulnessChecker(min_faithful_threshold=0.35)

    def synthesize(
        self,
        prompt_text: str,
        retrieved_chunks: Sequence[ContentChunk],
        target_domain: str,
        top_k: int = 4,
    ) -> MiniAnswerResult:
        """
        Synthesize a grounded answer from top-k chunks with numbered citations [1], [2],
        verify each sentence with M4 faithfulness check, and report whether target won a citation.
        """
        selected = list(retrieved_chunks[: max(1, top_k)])
        if not selected:
            return MiniAnswerResult(
                prompt_text=prompt_text,
                synthesized_answer="Insufficient retrieved evidence to synthesize a grounded answer.",
                citations=[],
                target_cited=False,
                faithfulness_verified=True,
                evidence_label=EvidenceLabel.SIMULATED,
            )

        citations: List[MiniAnswerCitation] = []
        synthesized_sentences: List[str] = []
        _, target_dom_norm = _normalize_brand_domain(target_domain)
        target_cited = False

        for idx, chunk in enumerate(selected, start=1):
            raw_sents = [s.strip() for s in SENTENCE_SPLIT_RE.split(chunk.text.strip()) if len(s.strip()) >= 15]
            best_sent = raw_sents[0] if raw_sents else chunk.text.strip()[:200]
            if not best_sent.endswith((".", "!", "?")):
                best_sent += "."

            # Post-check faithfulness against the source chunk (methodology.md §9)
            f_res = self.faithfulness_checker.verify_synthesized_answer_against_passages(
                answer_text=best_sent,
                source_passages=[chunk.text],
            )
            if not f_res.is_faithful:
                continue

            synthesized_sentences.append(f"{best_sent} [{idx}]")
            citations.append(
                MiniAnswerCitation(
                    citation_index=idx,
                    chunk_id=chunk.chunk_id,
                    source_url=chunk.source_url,
                    snippet=best_sent[:220],
                )
            )
            chunk_host = urlparse(chunk.source_url).netloc.lower()
            if chunk_host.startswith("www."):
                chunk_host = chunk_host[4:]
            if target_dom_norm and (chunk_host == target_dom_norm or chunk_host.endswith("." + target_dom_norm)):
                target_cited = True

        full_answer = " ".join(synthesized_sentences) if synthesized_sentences else "No faithful sentences verified."
        return MiniAnswerResult(
            prompt_text=prompt_text,
            synthesized_answer=full_answer,
            citations=citations,
            target_cited=target_cited,
            faithfulness_verified=True,
            evidence_label=EvidenceLabel.SIMULATED,
        )


class MultiLLMVisibilityTracker:
    """
    Module 14.2 — Observed Multi-LLM Visibility Tracker (V-11, V-12, V-13).
    """

    def __init__(self, synthesizer: Optional[MiniAnswerSynthesizer] = None) -> None:
        self.synthesizer = synthesizer or MiniAnswerSynthesizer()

    def build_answer_record(
        self,
        run_id: UUID,
        prompt: PromptItem,
        provider: str,
        model_name: str,
        model_version: str,
        run_idx: int,
        answer_text: str,
        tracked_brands: Sequence[str],
        target_brand: str,
        explicit_cited_urls: Optional[Sequence[str]] = None,
    ) -> LLMAnswerRecord:
        """Create a structured LLMAnswerRecord with extracted citations, brand mentions, rank, and sentiment."""
        cited_urls, mentioned_brands, ranks = extract_mentions_and_citations(
            answer_text=answer_text,
            tracked_brands=tracked_brands,
            explicit_cited_urls=explicit_cited_urls,
        )
        target_stem, target_dom = _normalize_brand_domain(target_brand)
        target_rank: Optional[int] = None
        for b, r in ranks.items():
            b_stem, b_dom = _normalize_brand_domain(b)
            if b_stem == target_stem or b_dom == target_dom:
                target_rank = r
                break

        sentiment = classify_local_sentiment(answer_text)
        return LLMAnswerRecord(
            run_id=run_id,
            prompt_id=prompt.prompt_id,
            prompt_text=prompt.text,
            provider=provider,
            model_name=model_name,
            model_version=model_version,
            run_idx=run_idx,
            answer_text=answer_text,
            cited_urls=cited_urls,
            mentioned_brands=mentioned_brands,
            first_mention_rank=target_rank,
            sentiment=sentiment,
            evidence_label=EvidenceLabel.OBSERVED,
        )

    def evaluate_run(
        self,
        job_id: UUID,
        prompt_set: PromptSetSchema,
        answers: Sequence[LLMAnswerRecord],
        target_brand: str,
        competitor_brands: Sequence[str],
        repeats_per_prompt: int = 3,
        chunk_pool: Optional[Sequence[ContentChunk]] = None,
        run_id: Optional[UUID] = None,
    ) -> VisibilityTrackerResult:
        """
        Compute Share of Model (SoM), Citation Share (CS), Position-Weighted Visibility (PWV),
        95% Wilson CIs, Split-Half Reliability, Citation Gaps, and Simulated Mini-Answers.
        """
        rid = run_id or uuid4()
        all_brands = [target_brand] + [c for c in competitor_brands if c != target_brand]
        total_n = max(1, len(answers))
        providers_used = sorted({a.provider for a in answers})

        brand_metrics: List[VisibilityMetricSchema] = []

        for idx, brand in enumerate(all_brands):
            b_stem, b_dom = _normalize_brand_domain(brand)
            mention_count = 0
            citation_count = 0
            pwv_sum = 0.0
            sent_counts: Dict[Literal["positive", "neutral", "negative"], int] = {
                "positive": 0,
                "neutral": 0,
                "negative": 0,
            }
            prov_mentions: Dict[str, int] = {p: 0 for p in providers_used}
            prov_totals: Dict[str, int] = {p: 0 for p in providers_used}

            for ans in answers:
                prov_totals[ans.provider] = prov_totals.get(ans.provider, 0) + 1
                # Determine rank of this brand in ans.mentioned_brands
                brand_rank: Optional[int] = None
                for m_idx, m_brand in enumerate(ans.mentioned_brands, start=1):
                    m_stem, m_dom = _normalize_brand_domain(m_brand)
                    if m_stem == b_stem or m_dom == b_dom:
                        brand_rank = m_idx
                        break

                if brand_rank is not None:
                    mention_count += 1
                    pwv_sum += 1.0 / float(brand_rank)
                    sent_counts[ans.sentiment] = sent_counts.get(ans.sentiment, 0) + 1
                    prov_mentions[ans.provider] = prov_mentions.get(ans.provider, 0) + 1

                # Check if any cited URL belongs to this brand's domain
                is_cited = False
                for u in ans.cited_urls:
                    u_host = urlparse(u).netloc.lower()
                    if u_host.startswith("www."):
                        u_host = u_host[4:]
                    if b_dom and (u_host == b_dom or u_host.endswith("." + b_dom)):
                        is_cited = True
                        break
                if is_cited:
                    citation_count += 1

            som = mention_count / float(total_n)
            som_low, som_high = wilson_confidence_interval(mention_count, total_n)

            cs = citation_count / float(total_n)
            cs_low, cs_high = wilson_confidence_interval(citation_count, total_n)

            pwv = pwv_sum / float(total_n)
            by_prov_som = {
                p: round(prov_mentions[p] / float(prov_totals[p]), 4)
                for p in providers_used
                if prov_totals.get(p, 0) > 0
            }

            brand_metrics.append(
                VisibilityMetricSchema(
                    brand_or_domain=brand,
                    is_target=(idx == 0),
                    share_of_model=round(som, 4),
                    som_wilson_ci_low=som_low,
                    som_wilson_ci_high=som_high,
                    citation_share=round(cs, 4),
                    cs_wilson_ci_low=cs_low,
                    cs_wilson_ci_high=cs_high,
                    position_weighted_visibility=round(pwv, 4),
                    sentiment_counts=sent_counts,
                    by_provider_som=by_prov_som,
                    n_answers=total_n,
                    evidence_label=EvidenceLabel.OBSERVED,
                )
            )

        # Citation Gap Table (V-13): prompts where >=1 competitor is cited in >=50% of runs and target in 0%
        citation_gaps: List[CitationGapRow] = []
        ans_by_prompt: Dict[UUID, List[LLMAnswerRecord]] = {}
        for ans in answers:
            ans_by_prompt.setdefault(ans.prompt_id, []).append(ans)

        _, target_dom = _normalize_brand_domain(target_brand)
        for prompt in prompt_set.prompts:
            p_answers = ans_by_prompt.get(prompt.prompt_id, [])
            if not p_answers:
                continue
            p_n = float(len(p_answers))
            target_cites = 0
            for a in p_answers:
                if any(
                    urlparse(u).netloc.lower().lstrip("www.") == target_dom
                    or urlparse(u).netloc.lower().endswith("." + target_dom)
                    for u in a.cited_urls
                ):
                    target_cites += 1
            target_rate = target_cites / p_n
            if target_rate > 0.0:
                continue

            comp_rates: Dict[str, float] = {}
            for comp in competitor_brands:
                _, c_dom = _normalize_brand_domain(comp)
                c_cites = 0
                for a in p_answers:
                    if any(
                        urlparse(u).netloc.lower().lstrip("www.") == c_dom
                        or urlparse(u).netloc.lower().endswith("." + c_dom)
                        for u in a.cited_urls
                    ):
                        c_cites += 1
                rate = round(c_cites / p_n, 4)
                if rate >= 0.50:
                    comp_rates[comp] = rate

            if comp_rates:
                citation_gaps.append(
                    CitationGapRow(
                        prompt_id=prompt.prompt_id,
                        prompt_text=prompt.text,
                        competitors_cited=comp_rates,
                        target_citation_rate=0.0,
                    )
                )

        # Split-half reliability
        split_half = compute_split_half_reliability(answers=answers, tracked_brands=all_brands)

        # Mini-Answers (M14.3)
        mini_answers: List[MiniAnswerResult] = []
        if chunk_pool:
            for prompt in prompt_set.prompts[:5]:
                mini_answers.append(
                    self.synthesizer.synthesize(
                        prompt_text=prompt.text,
                        retrieved_chunks=chunk_pool,
                        target_domain=target_brand,
                    )
                )

        return VisibilityTrackerResult(
            run_id=rid,
            job_id=job_id,
            prompt_set_version=prompt_set.version,
            prompts_count=len(prompt_set.prompts),
            providers_used=providers_used,
            repeats_per_prompt=repeats_per_prompt,
            total_answers=len(answers),
            split_half_reliability=split_half,
            brand_metrics=brand_metrics,
            citation_gaps=citation_gaps,
            mini_answers=mini_answers,
        )
