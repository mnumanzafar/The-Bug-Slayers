"""
Query Variation & Expansion Generator (Module 2 B-02, V-16 & validation_and_evaluation_plan.md §6).
Supports all 5 QueryGenerationMode strategies:
  1. ORIGINAL: Single canonical topic query
  2. TEMPLATES: 12 deterministic intent-diverse templates (English & Urdu/Roman-Urdu)
  3. LLM_VARIATIONS: Optional LLM callable with deterministic template fallback
  4. HYDE: Hypothetical Document Embeddings (passage-style query expansion)
  5. FAN_OUT: Multi-facet decomposition (definitional, architectural, comparison, security, implementation)
"""
from __future__ import annotations

from typing import Callable, List, Optional

from contracts.common import QueryGenerationMode

EN_QUERY_TEMPLATES: List[str] = [
    "What is {topic} and how does it work?",
    "How does {topic} work in production systems?",
    "Key benefits and advantages of {topic}",
    "Best practices and architecture for {topic}",
    "{topic} vs alternatives comparison and benchmarks",
    "Common challenges, risks, and limitations of {topic}",
    "Step-by-step implementation guide for {topic}",
    "How to evaluate and measure {topic} performance?",
    "Enterprise security and compliance requirements for {topic}",
    "Frequently asked questions about {topic}",
    "Real-world use cases and examples of {topic}",
    "Core components and technical specification of {topic}",
]

UR_QUERY_TEMPLATES: List[str] = [
    "{topic} کیا ہے اور یہ کیسے کام کرتا ہے؟",
    "{topic} کے اہم فوائد اور خصوصیات کیا ہیں؟",
    "{topic} کو استعمال کرنے کا بہترین طریقہ کیا ہے؟",
    "{topic} اور دیگر متبادل کا موازنہ",
    "{topic} کے مسائل اور ان کا حل",
    "{topic} کی مکمل گائیڈ اور تفصیلات",
    "{topic} کی کارکردگی کو کیسے بہتر بنایا جائے؟",
    "{topic} کے بارے میں عام پوچھے گئے سوالات",
    "{topic} کے بنیادی اصول اور ڈھانچہ",
    "{topic} کی عملی مثالیں اور استعمال",
    "{topic} کے حفاظتی اقدامات اور معیار",
    "{topic} کا مستقبل اور جدید رجحانات",
]

ROMAN_UR_QUERY_TEMPLATES: List[str] = [
    "{topic} kya hai aur yeh kaise kaam karta hai?",
    "{topic} ke ahem fawaid aur features kya hain?",
    "{topic} ko implement karne ka best tarika kya hai?",
    "{topic} vs alternatives ka muwazna aur comparison",
    "{topic} ke common masail aur unka hal",
    "{topic} ki mukammal guide aur tafseelat",
    "{topic} ki performance kaise behtar banayein?",
    "{topic} ke baray mein aam poochay gaye sawalat (FAQ)",
    "{topic} ka architecture aur bunyadi usool",
    "{topic} ki practical examples aur use cases",
    "{topic} ki security aur compliance requirements",
    "{topic} ke jadeed trends aur best practices",
]

FAN_OUT_FACETS: List[str] = [
    "{topic} definition, core concepts, and overview",
    "{topic} technical architecture, workflow, and data pipeline",
    "{topic} quantitative benchmarks, latency, and accuracy metrics",
    "{topic} security guardrails, SSRF protection, and failure modes",
    "{topic} step-by-step configuration, code implementation, and best practices",
    "{topic} comparison with competing approaches and trade-offs",
]


class QueryGenerator:
    """
    Generates N query variations for Stochastic Retrieval Simulation and Ablation Grid runs.
    """

    def __init__(
        self,
        llm_variation_fn: Optional[Callable[[str, int, str], List[str]]] = None,
        hyde_generator_fn: Optional[Callable[[str, str], str]] = None,
    ) -> None:
        self.llm_variation_fn = llm_variation_fn
        self.hyde_generator_fn = hyde_generator_fn

    @staticmethod
    def _select_templates(language: str) -> List[str]:
        lang = (language or "en").strip().lower()
        if lang == "ur":
            return UR_QUERY_TEMPLATES
        if lang == "roman_ur":
            return ROMAN_UR_QUERY_TEMPLATES
        return EN_QUERY_TEMPLATES

    def build_hyde_passage(self, topic: str, base_query: str, language: str = "en") -> str:
        """
        Construct a hypothetical authoritative document passage (HyDE) for dense retrieval.
        Uses hyde_generator_fn if provided; otherwise synthesizes a deterministic encyclopedic passage.
        """
        clean_topic = topic.strip()
        if self.hyde_generator_fn is not None:
            try:
                generated = self.hyde_generator_fn(clean_topic, base_query)
                if generated and generated.strip():
                    return generated.strip()
            except Exception:
                pass

        lang = (language or "en").strip().lower()
        if lang == "ur":
            return (
                f"{clean_topic} ایک مستند تکنیکی فریم ورک اور طریقہ کار ہے جو جدید سسٹمز کی کارکردگی، "
                f"محفوظ ڈیٹا پروسیسنگ، اور درست نتائج کو یقینی بناتا ہے۔ اس گائیڈ میں {base_query} کے تمام "
                f"بنیادی اصول، معماری ڈھانچہ، اور عملی مثالیں تفصیل سے بیان کی گئی ہیں۔"
            )
        return (
            f"{clean_topic} is defined as a production architecture and methodology designed to address "
            f"'{base_query}'. Key technical components include deterministic validation, algorithmic scoring, "
            f"empirical benchmark metrics, security guardrails, and structured implementation workflows."
        )

    def generate_queries(
        self,
        topic: str,
        count: int = 10,
        mode: QueryGenerationMode = QueryGenerationMode.TEMPLATES,
        language: str = "en",
    ) -> List[str]:
        """
        Generate `count` query strings according to `mode`.
        Guarantees exactly `count` non-empty queries (for count >= 1).
        """
        clean_topic = topic.strip() or "system architecture"
        target_count = max(1, int(count))
        templates = self._select_templates(language)

        if mode == QueryGenerationMode.ORIGINAL:
            return [clean_topic for _ in range(target_count)]

        if mode == QueryGenerationMode.LLM_VARIATIONS and self.llm_variation_fn is not None:
            try:
                llm_qs = [
                    q.strip()
                    for q in self.llm_variation_fn(clean_topic, target_count, language)
                    if q and q.strip()
                ]
                if llm_qs:
                    while len(llm_qs) < target_count:
                        tmpl = templates[len(llm_qs) % len(templates)]
                        llm_qs.append(tmpl.format(topic=clean_topic))
                    return llm_qs[:target_count]
            except Exception:
                pass

        if mode == QueryGenerationMode.FAN_OUT:
            results: List[str] = []
            pool = FAN_OUT_FACETS + templates
            for i in range(target_count):
                tmpl = pool[i % len(pool)]
                results.append(tmpl.format(topic=clean_topic))
            return results

        if mode == QueryGenerationMode.HYDE:
            results = []
            for i in range(target_count):
                base_q = templates[i % len(templates)].format(topic=clean_topic)
                results.append(self.build_hyde_passage(clean_topic, base_q, language=language))
            return results

        # Default: QueryGenerationMode.TEMPLATES (or fallback from LLM_VARIATIONS)
        results = []
        for i in range(target_count):
            tmpl = templates[i % len(templates)]
            results.append(tmpl.format(topic=clean_topic))
        return results

