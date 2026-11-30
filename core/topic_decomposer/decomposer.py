"""
Module 3 (B-03): Topic Decomposer & Semantic Sub-Question Deduplicator.
Breaks a primary audit topic (plus target and competitor page context) into 10–25
specific, intent-tagged, importance-weighted SubQuestion contracts.
Supports:
  - LLM-driven decomposition via LLMProviderRegistry (with <untrusted_page_content> guards)
  - Deterministic 15-template + Heading/Noun-Phrase extraction fallback (English, Urdu, Roman Urdu)
  - Semantic cosine deduplication (threshold cos <= 0.88)
"""
from __future__ import annotations

import json
import re
from typing import List, Optional, Sequence, Tuple
from uuid import UUID, uuid4

import numpy as np

from contracts.common import QueryIntent
from contracts.core_schemas import PageData, SubQuestion
from core.chunker.chunk_features import STOPWORDS_EN, split_words
from core.embedder.bge_embedder import BGEEmbedder
from core.llm.provider_registry import LLMProviderRegistry
from core.retrieval.interfaces import EmbeddingModelProtocol

# 15 intent-calibrated syllabus templates (with importance weights)
EN_DECOMPOSITION_TEMPLATES: List[Tuple[str, QueryIntent, float]] = [
    ("What is {topic} and what core problem does it solve?", QueryIntent.INFORMATIONAL, 1.00),
    ("How does {topic} work step-by-step under the hood?", QueryIntent.INFORMATIONAL, 0.95),
    ("What are the primary architectural components of {topic}?", QueryIntent.INFORMATIONAL, 0.92),
    ("What are the measurable benefits and ROI of adopting {topic}?", QueryIntent.INFORMATIONAL, 0.88),
    ("How does {topic} compare to traditional alternatives and competitors?", QueryIntent.COMPARISON, 0.90),
    ("What are the main trade-offs, limitations, and risks of {topic}?", QueryIntent.COMPARISON, 0.85),
    ("How do you implement and configure {topic} in production?", QueryIntent.INFORMATIONAL, 0.90),
    ("What security guardrails and compliance controls are required for {topic}?", QueryIntent.INFORMATIONAL, 0.86),
    ("What pricing tiers, licensing models, or cost factors apply to {topic}?", QueryIntent.TRANSACTIONAL, 0.82),
    ("Which benchmarks and evaluation metrics measure {topic} accuracy and latency?", QueryIntent.COMPARISON, 0.84),
    ("What are the most common troubleshooting errors in {topic} and how are they fixed?", QueryIntent.INFORMATIONAL, 0.80),
    ("Where can developers find official documentation, API references, and SDKs for {topic}?", QueryIntent.NAVIGATIONAL, 0.75),
    ("What enterprise use cases and industry case studies prove {topic} effectiveness?", QueryIntent.INFORMATIONAL, 0.80),
    ("How do you migrate an existing legacy workflow to {topic} without downtime?", QueryIntent.TRANSACTIONAL, 0.78),
    ("What regional, local, or multilingual deployment options exist for {topic}?", QueryIntent.LOCAL, 0.72),
]

UR_DECOMPOSITION_TEMPLATES: List[Tuple[str, QueryIntent, float]] = [
    ("{topic} کیا ہے اور یہ کون سا بنیادی مسئلہ حل کرتا ہے؟", QueryIntent.INFORMATIONAL, 1.00),
    ("{topic} کس طرح مرحلہ وار کام کرتا ہے؟", QueryIntent.INFORMATIONAL, 0.95),
    ("{topic} کے بنیادی اجزاء اور تکنیکی ڈھانچہ کیا ہے؟", QueryIntent.INFORMATIONAL, 0.92),
    ("{topic} کے اہم فوائد اور کاروباری اثرات کیا ہیں؟", QueryIntent.INFORMATIONAL, 0.88),
    ("{topic} کا دوسرے متبادل سسٹمز سے موازنہ کیسے کیا جاتا ہے؟", QueryIntent.COMPARISON, 0.90),
    ("{topic} کی حدود، خطرات اور چیلنجز کیا ہیں؟", QueryIntent.COMPARISON, 0.85),
    ("{topic} کو پروڈکشن ماحول میں کیسے نافذ اور ترتیب دیا جائے؟", QueryIntent.INFORMATIONAL, 0.90),
    ("{topic} کے لیے کون سے حفاظتی اقدامات اور سیکیورٹی اصول ضروری ہیں؟", QueryIntent.INFORMATIONAL, 0.86),
    ("{topic} کی قیمت، لاگت اور لائسنسنگ کے اختیارات کیا ہیں؟", QueryIntent.TRANSACTIONAL, 0.82),
    ("{topic} کی کارکردگی اور رفتار کو ماپنے کے پیمانے کیا ہیں؟", QueryIntent.COMPARISON, 0.84),
    ("{topic} میں عام غلطیاں کون سی ہیں اور انہیں کیسے درست کیا جائے؟", QueryIntent.INFORMATIONAL, 0.80),
    ("{topic} کی سرکاری دستاویزات اور گائیڈز کہاں دستیاب ہیں؟", QueryIntent.NAVIGATIONAL, 0.75),
]


def classify_question_intent(question_text: str) -> QueryIntent:
    """
    Deterministic lexical/pattern classifier mapping a sub-question into QueryIntent
    (INFORMATIONAL, COMPARISON, TRANSACTIONAL, NAVIGATIONAL, LOCAL).
    """
    q = (question_text or "").strip().lower()
    if any(
        kw in q
        for kw in (
            " vs ",
            "versus",
            "compare",
            "comparison",
            "alternative",
            "difference between",
            "trade-off",
            "benchmark",
            "موازنہ",
            "متبادل",
        )
    ):
        return QueryIntent.COMPARISON
    if any(
        kw in q
        for kw in (
            "price",
            "pricing",
            "cost",
            "buy",
            "purchase",
            "subscribe",
            "license",
            "licensing",
            "plan",
            "migrate",
            "قیمت",
            "لاگت",
        )
    ):
        return QueryIntent.TRANSACTIONAL
    if any(
        kw in q
        for kw in (
            "official documentation",
            "login",
            "portal",
            "github",
            "sdk download",
            "where can developers find",
            "دستاویزات",
        )
    ):
        return QueryIntent.NAVIGATIONAL
    if any(
        kw in q
        for kw in (
            "near me",
            "local",
            "regional",
            "city",
            "country",
            "multilingual",
            "پاکستان",
            "لاہور",
            "کراچی",
        )
    ):
        return QueryIntent.LOCAL
    return QueryIntent.INFORMATIONAL


def extract_salient_noun_phrases(
    pages: Sequence[PageData],
    topic: str = "",
    max_phrases: int = 12,
) -> List[str]:
    """
    Extract domain-specific subtopics and noun phrases from target and competitor H2/H3 headings
    and clean text so the Topic Decomposer asks concrete questions about competitor-covered concepts.
    """
    topic_lower = (topic or "").strip().lower()
    candidates: List[str] = []
    seen_norm: set[str] = set()

    GENERIC_HEADINGS = {
        "introduction",
        "overview",
        "conclusion",
        "summary",
        "faq",
        "frequently asked questions",
        "table of contents",
        "references",
        "related articles",
        "about us",
        "contact us",
        "comments",
    }

    for page in pages:
        for h_text in list(page.h2_tags) + list(page.h3_tags) + list(page.h1_tags):
            cleaned = re.sub(r"^\s*\d+(?:\.\d+)*[\.\)\s-]+", "", (h_text or "").strip())
            cleaned = cleaned.strip("?:.!—- ")
            words = split_words(cleaned)
            if not (2 <= len(words) <= 9):
                continue
            norm = " ".join(w.lower() for w in words)
            if norm in GENERIC_HEADINGS or norm == topic_lower or norm in seen_norm:
                continue
            seen_norm.add(norm)
            candidates.append(cleaned)
            if len(candidates) >= max_phrases:
                return candidates

    # Fallback: extract capitalized multi-word technical phrases from clean_text
    for page in pages:
        matches = re.findall(
            r"\b([A-Z][a-zA-Z0-9_-]+(?:\s+[A-Z][a-zA-Z0-9_-]+){1,3})\b",
            page.clean_text or "",
        )
        for m in matches:
            words = split_words(m)
            if any(w.lower() in STOPWORDS_EN for w in words):
                continue
            norm = " ".join(w.lower() for w in words)
            if norm in GENERIC_HEADINGS or norm == topic_lower or norm in seen_norm:
                continue
            seen_norm.add(norm)
            candidates.append(m.strip())
            if len(candidates) >= max_phrases:
                return candidates

    return candidates[:max_phrases]


def deduplicate_sub_questions(
    questions: Sequence[SubQuestion],
    embedder: Optional[EmbeddingModelProtocol] = None,
    similarity_threshold: float = 0.88,
) -> List[SubQuestion]:
    """
    Remove exact and near-duplicate SubQuestion items using cosine similarity over embeddings.
    Preserves order (higher-priority questions first).
    """
    if not questions:
        return []

    enc = embedder or BGEEmbedder()
    unique_list: List[SubQuestion] = []
    seen_texts: set[str] = set()
    kept_vectors: List[np.ndarray] = []

    texts = [q.text.strip() for q in questions]
    mat = np.asarray(enc.encode(texts), dtype=np.float32)
    if mat.ndim == 1:
        mat = mat.reshape(1, -1)

    for q_obj, vec in zip(questions, mat):
        norm_str = re.sub(r"\W+", " ", q_obj.text.lower()).strip()
        if not norm_str or norm_str in seen_texts:
            continue

        v_norm = float(np.linalg.norm(vec))
        unit_vec = (vec / v_norm) if v_norm > 1e-12 else vec

        is_dup = False
        for prev_vec in kept_vectors:
            sim = float(np.dot(unit_vec, prev_vec))
            if sim > similarity_threshold:
                is_dup = True
                break
        if not is_dup:
            seen_texts.add(norm_str)
            kept_vectors.append(unit_vec)
            unique_list.append(q_obj)

    return unique_list


class TopicDecomposer:
    """
    Decomposes an audit topic into 10–25 structured SubQuestion contracts.
    """

    def __init__(
        self,
        llm_registry: Optional[LLMProviderRegistry] = None,
        embedder: Optional[EmbeddingModelProtocol] = None,
    ) -> None:
        self.llm_registry = llm_registry or LLMProviderRegistry()
        self.embedder = embedder or BGEEmbedder()

    def _parse_llm_questions(
        self,
        raw_text: str,
        job_id: Optional[UUID],
    ) -> List[SubQuestion]:
        if not raw_text or not raw_text.strip():
            return []

        parsed_items: List[SubQuestion] = []
        # Try JSON array parsing first
        json_match = re.search(r"\[.*\]", raw_text, flags=re.DOTALL)
        if json_match:
            try:
                arr = json.loads(json_match.group(0))
                if isinstance(arr, list):
                    for item in arr:
                        if isinstance(item, str) and len(item.strip()) >= 5:
                            q_txt = item.strip()
                            parsed_items.append(
                                SubQuestion(
                                    sub_question_id=uuid4(),
                                    job_id=job_id,
                                    text=q_txt,
                                    intent=classify_question_intent(q_txt),
                                    source="llm",
                                    importance_weight=0.90,
                                )
                            )
                        elif isinstance(item, dict) and item.get("question"):
                            q_txt = str(item["question"]).strip()
                            if len(q_txt) >= 5:
                                weight = float(item.get("importance_weight", 0.90))
                                parsed_items.append(
                                    SubQuestion(
                                        sub_question_id=uuid4(),
                                        job_id=job_id,
                                        text=q_txt,
                                        intent=classify_question_intent(q_txt),
                                        source="llm",
                                        importance_weight=round(
                                            min(1.0, max(0.1, weight)), 2
                                        ),
                                    )
                                )
            except Exception:
                pass

        if parsed_items:
            return parsed_items

        # Fallback: parse numbered or bulleted lines
        for raw_line in raw_text.splitlines():
            line = re.sub(r"^\s*(?:[-*•]|\d+[\.\)])\s*", "", raw_line).strip()
            if len(line) >= 8 and ("?" in line or "؟" in line or len(line.split()) >= 4):
                parsed_items.append(
                    SubQuestion(
                        sub_question_id=uuid4(),
                        job_id=job_id,
                        text=line,
                        intent=classify_question_intent(line),
                        source="llm",
                        importance_weight=0.85,
                    )
                )
        return parsed_items

    def _build_template_and_heading_questions(
        self,
        topic: str,
        job_id: Optional[UUID],
        pages: Sequence[PageData],
        language: str = "en",
    ) -> List[SubQuestion]:
        clean_topic = topic.strip() or "Enterprise AI System"
        lang = (language or "en").strip().lower()
        templates = (
            UR_DECOMPOSITION_TEMPLATES if lang == "ur" else EN_DECOMPOSITION_TEMPLATES
        )

        questions: List[SubQuestion] = []
        # 1. Extract concrete competitor/target heading questions first (high specificity)
        phrases = extract_salient_noun_phrases(pages, topic=clean_topic, max_phrases=10)
        for idx, phrase in enumerate(phrases):
            if lang == "ur":
                q_text = f"{clean_topic} میں {phrase} کا کردار اور طریقہ کار کیا ہے؟"
            else:
                q_text = f"How does {clean_topic} address {phrase} in practice?"
            weight = round(max(0.65, 0.94 - idx * 0.02), 2)
            questions.append(
                SubQuestion(
                    sub_question_id=uuid4(),
                    job_id=job_id,
                    text=q_text,
                    intent=classify_question_intent(q_text),
                    source="template",
                    importance_weight=weight,
                )
            )

        # 2. Add canonical syllabus templates
        for tmpl_str, intent, weight in templates:
            q_text = tmpl_str.format(topic=clean_topic)
            questions.append(
                SubQuestion(
                    sub_question_id=uuid4(),
                    job_id=job_id,
                    text=q_text,
                    intent=intent,
                    source="template",
                    importance_weight=weight,
                )
            )

        return questions

    def decompose(
        self,
        topic: str,
        job_id: Optional[UUID] = None,
        target_page: Optional[PageData] = None,
        reference_pages: Optional[Sequence[PageData]] = None,
        min_questions: int = 10,
        max_questions: int = 25,
        provider_name: Optional[str] = None,
        language: str = "en",
        similarity_threshold: float = 0.88,
    ) -> List[SubQuestion]:
        """
        Decompose `topic` into [min_questions, max_questions] deduplicated SubQuestion items.
        """
        min_q = max(1, min(int(min_questions), 25))
        max_q = max(min_q, min(int(max_questions), 25))

        pages: List[PageData] = []
        if target_page is not None:
            pages.append(target_page)
        if reference_pages:
            pages.extend(reference_pages)

        context_headings: List[str] = []
        for p in pages[:5]:
            context_headings.extend(p.h2_tags[:6])
        untrusted_context = "\n".join(context_headings[:20]) if context_headings else None

        candidates: List[SubQuestion] = []
        active_provider = (provider_name or "none").strip().lower()
        if active_provider not in {"none", "disabled", "fallback", "template"}:
            user_prompt = (
                f"Decompose the topic '{topic}' into {max_q} specific, non-overlapping sub-questions "
                f"that an authoritative page must answer. Return a JSON list of strings."
            )
            system_prompt = (
                "You are a senior search & answer-engine syllabus architect. "
                "Generate concrete, verifiable sub-questions covering definitions, architecture, "
                "comparisons, benchmarks, implementation, and security."
            )
            llm_resp = self.llm_registry.generate(
                user_prompt=user_prompt,
                system_prompt=system_prompt,
                provider_name=active_provider,
                temperature=0.0,
                untrusted_page_text=untrusted_context,
            )
            if llm_resp.text and not llm_resp.used_fallback:
                candidates.extend(self._parse_llm_questions(llm_resp.text, job_id=job_id))

        # Always merge with deterministic heading + syllabus template questions so we guarantee >= min_q
        template_candidates = self._build_template_and_heading_questions(
            topic=topic,
            job_id=job_id,
            pages=pages,
            language=language,
        )
        candidates.extend(template_candidates)

        deduped = deduplicate_sub_questions(
            candidates,
            embedder=self.embedder,
            similarity_threshold=similarity_threshold,
        )

        # If high cosine threshold pruned below min_q, top up from remaining template_candidates with exact-string check
        if len(deduped) < min_q:
            existing_texts = {q.text.lower().strip() for q in deduped}
            for extra in template_candidates:
                if extra.text.lower().strip() not in existing_texts:
                    deduped.append(extra)
                    existing_texts.add(extra.text.lower().strip())
                if len(deduped) >= min_q:
                    break

        return deduped[:max_q]

