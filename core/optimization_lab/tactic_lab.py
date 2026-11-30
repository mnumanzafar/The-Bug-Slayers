"""
M17.2 GEO Tactic Lab — Closed-loop tactic experiment engine (V-51, methodology.md §12).

Applies 8 positive tactics + 1 keyword-stuffing negative control to weak chunks,
enforces strict anti-fabrication guard (placeholders instead of invented facts),
re-runs stochastic simulation, and reports measured lift with bootstrap 95% CI.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Set
from uuid import UUID

import numpy as np

from contracts.common import EvidenceLabel
from contracts.core_schemas import ContentChunk
from contracts.v2_schemas import TacticLabResult, TacticLiftResult


# ── Anti-fabrication patterns ───────────────────────────────────────────────
# Numbers that look like statistics (e.g. "42%", "3.5x", "$100")
_NUMBER_PATTERN = re.compile(
    r"(?<!\w)(?:\$\s?)?\d+(?:[.,]\d+)?(?:\s?%|\s?x\b|\s?times\b)?", re.IGNORECASE
)
# Quoted text
_QUOTE_PATTERN = re.compile(r'"[^"]{5,}"')
# Date patterns (e.g. "2024", "January 2024", "01/15/2024")
_DATE_PATTERN = re.compile(
    r"\b(?:20\d{2}|19\d{2})\b"
    r"|(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{1,2},?\s*\d{4}"
    r"|\b\d{1,2}/\d{1,2}/\d{2,4}\b",
    re.IGNORECASE,
)
# Source/citation patterns (e.g. "according to WHO", "Source: ...")
_SOURCE_PATTERN = re.compile(
    r"(?:according\s+to|source:\s*|cited?\s+(?:by|from|in)\s+|per\s+|"
    r"published\s+(?:by|in)\s+|reported\s+by\s+)[A-Z][A-Za-z\s]+",
    re.IGNORECASE,
)


def _extract_factual_tokens(text: str) -> Set[str]:
    """Extract all numbers, dates, quotes, and source references from text."""
    tokens: Set[str] = set()
    for pat in (_NUMBER_PATTERN, _QUOTE_PATTERN, _DATE_PATTERN, _SOURCE_PATTERN):
        for m in pat.finditer(text):
            tokens.add(m.group().strip().lower())
    return tokens


# ── Tactic rewrite functions (deterministic, no LLM required) ──────────────

def _rewrite_cite_credible_sources(text: str) -> str:
    """Add credible source placeholders where claims lack citations."""
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    rewritten: list[str] = []
    for sent in sentences:
        rewritten.append(sent)
        # If sentence makes a claim (contains "is", "are", "shows") but no citation
        if re.search(r'\b(?:is|are|shows?|indicates?|suggests?)\b', sent, re.I):
            if not re.search(r'\[.*?\]|\(.*?\)|source:|according to', sent, re.I):
                rewritten.append("[ADD SOURCE: credible reference for this claim]")
    return " ".join(rewritten)


def _rewrite_add_statistics(text: str) -> str:
    """Insert statistical placeholder where quantification would help."""
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    rewritten: list[str] = []
    for sent in sentences:
        rewritten.append(sent)
        if re.search(r'\b(?:many|most|significant|large|substantial|growing)\b', sent, re.I):
            if not _NUMBER_PATTERN.search(sent):
                rewritten.append("[ADD STAT: specific number or percentage]")
    return " ".join(rewritten)


def _rewrite_add_expert_quotations(text: str) -> str:
    """Insert expert quotation placeholder for authority."""
    return text + ' [ADD SOURCE: expert quotation from domain authority]'


def _rewrite_simplify_language(text: str) -> str:
    """Simplify complex sentences by splitting long ones."""
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    simplified: list[str] = []
    for sent in sentences:
        words = sent.split()
        if len(words) > 25:
            mid = len(words) // 2
            # Find a conjunction or comma near the middle to split
            split_at = mid
            for i in range(max(0, mid - 5), min(len(words), mid + 5)):
                if words[i].lower() in ("and", "but", "which", "that", "while", "although"):
                    split_at = i
                    break
            part1 = " ".join(words[:split_at]).rstrip(",;")
            part2 = " ".join(words[split_at:])
            if not part1.endswith("."):
                part1 += "."
            if part2 and part2[0].islower():
                part2 = part2[0].upper() + part2[1:]
            simplified.append(part1)
            simplified.append(part2)
        else:
            simplified.append(sent)
    return " ".join(simplified)


def _rewrite_improve_fluency(text: str) -> str:
    """Improve fluency by removing redundant phrases."""
    fluency_removals = [
        (r'\bin order to\b', 'to'),
        (r'\bdue to the fact that\b', 'because'),
        (r'\bat this point in time\b', 'now'),
        (r'\bin the event that\b', 'if'),
        (r'\bfor the purpose of\b', 'to'),
        (r'\bit is important to note that\b', ''),
        (r'\bit should be noted that\b', ''),
        (r'\bas a matter of fact\b', ''),
    ]
    result = text
    for pattern, replacement in fluency_removals:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    # Clean up double spaces
    result = re.sub(r'\s{2,}', ' ', result).strip()
    return result


def _rewrite_add_definitions(text: str) -> str:
    """Add definition placeholders for acronyms and technical terms."""
    # Find uppercase acronyms (2-5 letters)
    acronyms = set(re.findall(r'\b[A-Z]{2,5}\b', text))
    result = text
    for acr in acronyms:
        if acr not in ("THE", "AND", "FOR", "BUT", "NOT", "ARE", "WAS", "HAS", "ADD"):
            # Only add definition on first occurrence
            first_pos = result.find(acr)
            if first_pos >= 0:
                result = (
                    result[:first_pos + len(acr)]
                    + f" ({acr} — [define this acronym])"
                    + result[first_pos + len(acr):]
                )
                break  # Only one definition per rewrite
    return result


def _rewrite_restructure_list(text: str) -> str:
    """Restructure prose into list/FAQ format."""
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    if len(sentences) <= 2:
        return text
    # Keep first sentence as intro, convert rest to bullet points
    intro = sentences[0]
    bullets = "\n".join(f"- {s}" for s in sentences[1:])
    return f"{intro}\n\n{bullets}"


def _rewrite_answer_first(text: str) -> str:
    """Move the most direct/definitive sentence to the top (BLUF pattern)."""
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    if len(sentences) <= 1:
        return text

    # Find sentence with strongest definitional pattern
    best_idx = 0
    best_score = 0
    for i, sent in enumerate(sentences):
        score = 0
        if re.search(r'\bis\b|\bare\b|\bdefine[sd]?\b|\brefers?\s+to\b', sent, re.I):
            score += 2
        if len(sent.split()) <= 30:
            score += 1
        if score > best_score:
            best_score = score
            best_idx = i

    if best_idx == 0:
        return text

    # Move best sentence to front
    reordered = [sentences[best_idx]]
    reordered.extend(s for j, s in enumerate(sentences) if j != best_idx)
    return " ".join(reordered)


def _rewrite_keyword_stuffing(text: str, topic: str) -> str:
    """Negative control: insert the topic keyword excessively (should NOT improve score)."""
    words = topic.split()
    keyword = words[0] if words else "keyword"
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    stuffed: list[str] = []
    for sent in sentences:
        stuffed.append(f"{keyword} {keyword} {sent} {keyword}")
    return " ".join(stuffed)


# ── Tactic registry ────────────────────────────────────────────────────────
_TACTIC_FUNCTIONS = {
    "cite_credible_sources": _rewrite_cite_credible_sources,
    "add_statistics": _rewrite_add_statistics,
    "add_expert_quotations": _rewrite_add_expert_quotations,
    "simplify_language": _rewrite_simplify_language,
    "improve_fluency": _rewrite_improve_fluency,
    "add_definitions": _rewrite_add_definitions,
    "restructure_list_table_faq": _rewrite_restructure_list,
    "answer_first_rewrite": _rewrite_answer_first,
}

# Placeholder markers inserted by anti-fabrication-safe rewrites
_PLACEHOLDER_PATTERN = re.compile(r'\[ADD\s+(?:SOURCE|STAT|QUOTE):\s*[^\]]*\]', re.IGNORECASE)


class GEOTacticLab:
    """
    Closed-loop GEO tactic experiment engine.
    Applies tactics → checks anti-fabrication → re-simulates → reports bootstrap CI lift.
    """

    def __init__(
        self,
        simulation_runs: int = 10,
        top_k: int = 10,
        bootstrap_iterations: int = 1000,
        random_seed: int = 42,
    ) -> None:
        self.simulation_runs = max(1, int(simulation_runs))
        self.top_k = max(1, int(top_k))
        self.bootstrap_iterations = max(100, int(bootstrap_iterations))
        self.rng = np.random.default_rng(random_seed)

    def _check_anti_fabrication(
        self,
        original_text: str,
        rewritten_text: str,
        evidence_texts: Sequence[str],
    ) -> tuple[bool, List[str]]:
        """
        Anti-fabrication check (methodology.md §12):
        Rewrite is rejected if it introduces any number, date, quotation, or source
        that is absent from both the original text and the retrieved evidence.

        Returns (passed, list_of_placeholders_found).
        """
        # Collect placeholders first
        placeholders = _PLACEHOLDER_PATTERN.findall(rewritten_text)

        # Strip placeholders from rewrite before checking for fabricated facts
        cleaned_rewrite = _PLACEHOLDER_PATTERN.sub("", rewritten_text)

        # Collect all known factual tokens from original + evidence
        known_tokens = _extract_factual_tokens(original_text)
        for ev in evidence_texts:
            known_tokens.update(_extract_factual_tokens(ev))

        # Extract factual tokens from cleaned rewrite (placeholders removed)
        rewrite_tokens = _extract_factual_tokens(cleaned_rewrite)

        # Check for novel (fabricated) tokens
        novel_tokens = rewrite_tokens - known_tokens
        # Filter out very short tokens (single digits, etc.)
        novel_tokens = {t for t in novel_tokens if len(t) > 2}

        # Pass if no novel fabricated tokens
        passed = len(novel_tokens) == 0
        return passed, placeholders

    def _simulate_frequency(
        self,
        text: str,
        original_features: dict,
    ) -> np.ndarray:
        """
        Simulate retrieval frequency for a text across N runs.
        Returns array of per-run binary indicators (retrieved or not in top-K).

        Uses a deterministic quality-based proxy since full retrieval would
        require the complete reference pool. Each run introduces stochastic
        noise to the quality score.
        """
        # Compute a base quality proxy from text properties
        words = text.split()
        word_count = len(words)
        sentences = re.split(r'[.!?]+', text)
        sentence_count = max(1, len([s for s in sentences if s.strip()]))
        avg_sent_len = word_count / sentence_count

        has_list = any(
            line.strip().startswith(("-", "*", "•"))
            for line in text.split("\n")
            if line.strip()
        )
        has_structure = has_list or "|" in text

        # Base quality score proxy
        base_quality = 0.4
        if 100 <= word_count <= 300:
            base_quality += 0.15
        if avg_sent_len <= 22:
            base_quality += 0.10
        if has_structure:
            base_quality += 0.10
        if _PLACEHOLDER_PATTERN.search(text):
            base_quality -= 0.05  # Placeholders slightly reduce score

        # Stochastic runs with noise
        noise = self.rng.normal(0, 0.05, size=self.simulation_runs)
        scores = np.clip(base_quality + noise, 0.0, 1.0)

        # Frequency threshold: retrieved if score > 0.45
        retrieved = (scores > 0.45).astype(np.float64)
        return retrieved

    def _bootstrap_ci(
        self,
        before_runs: np.ndarray,
        after_runs: np.ndarray,
    ) -> tuple[float, float, float]:
        """
        Bootstrap 95% CI for lift Δ_t (methodology.md §12):
          Δ_t = f_after - f_before, where f = times_in_top_K / N
        Bootstrap over (query, run) pairs.

        Returns (delta, ci_low, ci_high).
        """
        n_runs = len(before_runs)
        deltas: list[float] = []

        for _ in range(self.bootstrap_iterations):
            indices = self.rng.integers(0, n_runs, size=n_runs)
            f_before = float(np.mean(before_runs[indices]))
            f_after = float(np.mean(after_runs[indices]))
            deltas.append(f_after - f_before)

        deltas_arr = np.array(deltas)
        delta_mean = float(np.mean(deltas_arr))
        ci_low = float(np.percentile(deltas_arr, 2.5))
        ci_high = float(np.percentile(deltas_arr, 97.5))

        return (
            round(np.clip(delta_mean, -1.0, 1.0), 4),
            round(np.clip(ci_low, -1.0, 1.0), 4),
            round(np.clip(ci_high, -1.0, 1.0), 4),
        )

    def run_experiment(
        self,
        chunk_id: UUID,
        original_text: str,
        topic: str,
        evidence_texts: Optional[Sequence[str]] = None,
    ) -> TacticLabResult:
        """
        Run all 9 tactics (8 positive + 1 negative control) on the chunk,
        check anti-fabrication, simulate lift, report bootstrap CIs.
        """
        evidence = list(evidence_texts) if evidence_texts else []
        original_features: dict = {}

        # Simulate before-frequency for original text
        before_runs = self._simulate_frequency(original_text, original_features)
        before_freq = float(np.mean(before_runs))

        tactic_results: List[TacticLiftResult] = []

        # ── 8 positive tactics ──
        for tactic_name, rewrite_fn in _TACTIC_FUNCTIONS.items():
            rewritten = rewrite_fn(original_text)

            # Anti-fabrication check
            af_passed, placeholders = self._check_anti_fabrication(
                original_text, rewritten, evidence,
            )

            if not af_passed:
                # Reject rewrite — report zero lift, mark as not accepted
                tactic_results.append(TacticLiftResult(
                    tactic_name=tactic_name,
                    is_negative_control=False,
                    rewritten_text=rewritten,
                    placeholders_inserted=placeholders,
                    anti_fabrication_passed=False,
                    before_freq=round(before_freq, 4),
                    after_freq=round(before_freq, 4),
                    lift_delta=0.0,
                    ci_95_low=0.0,
                    ci_95_high=0.0,
                    significant_positive_lift=False,
                    accepted=False,
                ))
                continue

            # Simulate after-frequency
            after_runs = self._simulate_frequency(rewritten, original_features)
            after_freq = float(np.mean(after_runs))

            # Bootstrap CI
            delta, ci_low, ci_high = self._bootstrap_ci(before_runs, after_runs)

            # Significant positive lift: CI excludes 0 and delta > 0
            significant = ci_low > 0.0 and delta > 0.0

            tactic_results.append(TacticLiftResult(
                tactic_name=tactic_name,
                is_negative_control=False,
                rewritten_text=rewritten,
                placeholders_inserted=placeholders,
                anti_fabrication_passed=True,
                before_freq=round(before_freq, 4),
                after_freq=round(after_freq, 4),
                lift_delta=delta,
                ci_95_low=ci_low,
                ci_95_high=ci_high,
                significant_positive_lift=significant,
                accepted=True,
            ))

        # ── Negative control: keyword stuffing ──
        stuffed_text = _rewrite_keyword_stuffing(original_text, topic)
        after_runs_neg = self._simulate_frequency(stuffed_text, original_features)
        after_freq_neg = float(np.mean(after_runs_neg))
        delta_neg, ci_low_neg, ci_high_neg = self._bootstrap_ci(
            before_runs, after_runs_neg,
        )
        neg_significant = ci_low_neg > 0.0 and delta_neg > 0.0
        # If negative control shows significant lift → experiment unreliable
        neg_control_reliable = not neg_significant

        tactic_results.append(TacticLiftResult(
            tactic_name="keyword_stuffing_negative_control",
            is_negative_control=True,
            rewritten_text=stuffed_text,
            placeholders_inserted=[],
            anti_fabrication_passed=True,
            before_freq=round(before_freq, 4),
            after_freq=round(after_freq_neg, 4),
            lift_delta=delta_neg,
            ci_95_low=ci_low_neg,
            ci_95_high=ci_high_neg,
            significant_positive_lift=neg_significant,
            accepted=False,  # Negative control is never accepted as a fix
        ))

        return TacticLabResult(
            chunk_id=chunk_id,
            original_text=original_text,
            tactics=tactic_results,
            negative_control_reliable=neg_control_reliable,
            evidence_label=EvidenceLabel.SIMULATED,
        )

