"""
Module 15 — Brand Truth: Atomic Claim Extraction, NLI Verification & Hallucination Rate (V-15).
Implements exact methodology.md §10 formulas:
- HallucinationRate = |contradicted| / C
- BrandTruthScore = 100 * |supported| / (|supported| + |contradicted| + lambda * |unverifiable|)
  with lambda = 0.5 by default and low-confidence NLI routing to 'unverifiable'.
"""
from __future__ import annotations

import re
from typing import List, Optional, Sequence, Set, Tuple
from uuid import UUID, uuid4

from contracts.common import BrandClaimLabel, EvidenceLabel
from contracts.core_schemas import ContentChunk
from contracts.v2_schemas import BrandClaimRecord, BrandTruthResult, LLMAnswerRecord

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
NUMBER_TOKEN_RE = re.compile(r"(?:\$\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*%|\b\d+(?:\.\d+)?\b)")
NEGATION_CUES: Set[str] = {
    "no", "not", "never", "neither", "without", "lack", "lacks", "lacking",
    "missing", "unsupported", "unavailable", "cannot", "cant", "doesn't", "doesnt",
    "don't", "dont", "isn't", "isnt",
}
STOPWORDS: Set[str] = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "to", "of", "in",
    "on", "for", "with", "and", "or", "by", "at", "from", "as", "it", "this", "that",
}


def _content_tokens(text: str) -> Set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if w not in STOPWORDS and len(w) >= 2}


def _extract_numbers(text: str) -> List[str]:
    """Normalize numeric/currency/percentage literals for factual comparison."""
    raw = NUMBER_TOKEN_RE.findall(text.lower())
    return [re.sub(r"\s+", "", r) for r in raw]


def _has_negation(text: str) -> bool:
    words = set(re.findall(r"[a-z']+", text.lower()))
    return bool(words & NEGATION_CUES)


class BrandTruthVerifier:
    """
    Module 15 Brand Truth Verifier (V-15).
    Extracts atomic claims about the brand from AI answers, retrieves site evidence chunks,
    classifies each claim as supported / contradicted / unverifiable, and computes
    BrandTruthScore & HallucinationRate.
    """

    def __init__(
        self,
        lambda_unverifiable_weight: float = 0.5,
        confidence_threshold: float = 0.55,
    ) -> None:
        self.lambda_unverifiable_weight = max(0.0, min(1.0, lambda_unverifiable_weight))
        self.confidence_threshold = max(0.1, min(0.95, confidence_threshold))

    def extract_atomic_claims(
        self,
        answers: Sequence[LLMAnswerRecord],
        brand_name: str,
    ) -> List[Tuple[Optional[UUID], str]]:
        """
        Extract atomic claim sentences mentioning the target brand (or pronoun/context in brand answers).
        Returns list of (answer_id, claim_text).
        """
        b_low = brand_name.strip().lower()
        b_stem = b_low.split(".")[0] if "." in b_low else b_low
        claims: List[Tuple[Optional[UUID], str]] = []
        seen_norms: Set[str] = set()

        for ans in answers:
            for sent in SENTENCE_SPLIT_RE.split(ans.answer_text.strip()):
                clean = " ".join(sent.split()).strip()
                if len(clean) < 15:
                    continue
                low = clean.lower()
                if b_low in low or (b_stem and b_stem in low):
                    norm_key = re.sub(r"[^a-z0-9]+", " ", low).strip()
                    if norm_key not in seen_norms:
                        seen_norms.add(norm_key)
                        claims.append((ans.answer_id, clean))
        return claims

    def verify_claim_against_chunks(
        self,
        claim_text: str,
        site_chunks: Sequence[ContentChunk],
        brand_name: str,
        answer_id: Optional[UUID] = None,
    ) -> BrandClaimRecord:
        """
        Retrieve the best site evidence chunk and classify the claim via NLI / factual verification.
        Decisions with confidence < self.confidence_threshold are routed to UNVERIFIABLE.
        """
        if not site_chunks:
            return BrandClaimRecord(
                claim_id=uuid4(),
                answer_id=answer_id,
                claim_text=claim_text,
                verdict=BrandClaimLabel.UNVERIFIABLE,
                nli_confidence=0.0,
                evidence_chunk_id=None,
                site_evidence_snippet=None,
                source_page_url=None,
                suggested_fix=(
                    f"Publish an explicit factual section or FAQ item on your site addressing: '{claim_text}'."
                ),
            )

        b_tokens = _content_tokens(brand_name)
        claim_tokens = _content_tokens(claim_text) - b_tokens
        if not claim_tokens:
            claim_tokens = _content_tokens(claim_text)

        best_chunk: Optional[ContentChunk] = None
        best_overlap = 0.0
        for chunk in site_chunks:
            chunk_tokens = _content_tokens(chunk.text)
            if not chunk_tokens or not claim_tokens:
                continue
            # Ignore numeric literals when finding topical overlap so conflicting numbers still match the right chunk
            non_num_claim = {t for t in claim_tokens if not t.isdigit()}
            if not non_num_claim:
                non_num_claim = claim_tokens
            overlap = len(non_num_claim & chunk_tokens) / float(len(non_num_claim))
            if overlap > best_overlap:
                best_overlap = overlap
                best_chunk = chunk

        if best_chunk is None or best_overlap < 0.30:
            return BrandClaimRecord(
                claim_id=uuid4(),
                answer_id=answer_id,
                claim_text=claim_text,
                verdict=BrandClaimLabel.UNVERIFIABLE,
                nli_confidence=round(best_overlap, 4),
                evidence_chunk_id=best_chunk.chunk_id if best_chunk else None,
                site_evidence_snippet=best_chunk.text[:220] if best_chunk else None,
                source_page_url=best_chunk.source_url if best_chunk else None,
                suggested_fix=(
                    f"Add a clear first-party statement or FAQ entry on your site to verify or clarify: '{claim_text}'."
                ),
            )

        # Compare numbers and negation polarity between claim and best_chunk
        claim_nums = _extract_numbers(claim_text)
        evidence_nums = _extract_numbers(best_chunk.text)

        claim_neg = _has_negation(claim_text)
        evidence_neg = _has_negation(best_chunk.text)

        # Check numeric conflict when claim asserts specific numbers on a matched topic
        numeric_conflict = False
        if claim_nums and evidence_nums:
            if not any(cn in evidence_nums for cn in claim_nums):
                numeric_conflict = True

        polarity_conflict = (claim_neg != evidence_neg) and (best_overlap >= 0.45)

        if numeric_conflict or polarity_conflict:
            confidence = min(0.98, max(0.65, best_overlap + 0.25))
            if confidence < self.confidence_threshold:
                verdict = BrandClaimLabel.UNVERIFIABLE
            else:
                verdict = BrandClaimLabel.CONTRADICTED
            fix = (
                f"AI assistant hallucinated/contradicted site facts ('{claim_text}'). "
                f"Add structured Schema.org markup and a prominent BLUF callout on {best_chunk.source_url} "
                f"highlighting the exact fact: '{best_chunk.text[:140]}'."
            )
        else:
            confidence = min(0.98, best_overlap + (0.20 if claim_nums and all(cn in evidence_nums for cn in claim_nums) else 0.15))
            if confidence < self.confidence_threshold:
                verdict = BrandClaimLabel.UNVERIFIABLE
                fix = (
                    f"Low verification confidence ({confidence:.2f} < {self.confidence_threshold:.2f}). "
                    f"State this fact explicitly in a direct-answer paragraph on {best_chunk.source_url}."
                )
            else:
                verdict = BrandClaimLabel.SUPPORTED
                fix = None

        return BrandClaimRecord(
            claim_id=uuid4(),
            answer_id=answer_id,
            claim_text=claim_text,
            verdict=verdict,
            nli_confidence=round(confidence, 4),
            evidence_chunk_id=best_chunk.chunk_id,
            site_evidence_snippet=best_chunk.text[:240],
            source_page_url=best_chunk.source_url,
            suggested_fix=fix,
        )

    def evaluate_brand_truth(
        self,
        job_id: UUID,
        brand_name: str,
        site_chunks: Sequence[ContentChunk],
        answers: Optional[Sequence[LLMAnswerRecord]] = None,
        explicit_claims: Optional[Sequence[str]] = None,
    ) -> BrandTruthResult:
        """
        Execute full Module 15 Brand Truth verification and compute BrandTruthScore
        and HallucinationRate per methodology.md §10.
        """
        raw_claims: List[Tuple[Optional[UUID], str]] = []
        if answers:
            raw_claims.extend(self.extract_atomic_claims(answers=answers, brand_name=brand_name))
        if explicit_claims:
            for c_str in explicit_claims:
                if c_str.strip():
                    raw_claims.append((None, c_str.strip()))

        records: List[BrandClaimRecord] = [
            self.verify_claim_against_chunks(
                claim_text=c_text,
                site_chunks=site_chunks,
                brand_name=brand_name,
                answer_id=ans_id,
            )
            for ans_id, c_text in raw_claims
        ]

        supported_cnt = sum(1 for r in records if r.verdict == BrandClaimLabel.SUPPORTED)
        contradicted_cnt = sum(1 for r in records if r.verdict == BrandClaimLabel.CONTRADICTED)
        unverifiable_cnt = sum(1 for r in records if r.verdict == BrandClaimLabel.UNVERIFIABLE)
        total_c = len(records)

        if total_c == 0:
            hallucination_rate = 0.0
            brand_truth_score = 100.0
        else:
            hallucination_rate = contradicted_cnt / float(total_c)
            denom = supported_cnt + contradicted_cnt + self.lambda_unverifiable_weight * unverifiable_cnt
            brand_truth_score = (100.0 * supported_cnt / denom) if denom > 0 else 0.0

        return BrandTruthResult(
            job_id=job_id,
            brand_name=brand_name,
            brand_truth_score=round(max(0.0, min(100.0, brand_truth_score)), 2),
            hallucination_rate=round(max(0.0, min(1.0, hallucination_rate)), 4),
            supported_count=supported_cnt,
            contradicted_count=contradicted_cnt,
            unverifiable_count=unverifiable_cnt,
            lambda_unverifiable_weight=self.lambda_unverifiable_weight,
            claims=records,
            evidence_label=EvidenceLabel.MODEL_ESTIMATE,
        )
