"""
Module 14.1 — Prompt Universe Builder (V-10).
Generates 50–200 realistic, intent/persona/funnel-tagged prompts in English, Urdu,
and Roman Urdu from the topic, entities, M3 sub-questions, and M11 discovery queries.
Semantically deduplicates, clusters, ranks by importance, and versions PromptSetSchema.
"""
from __future__ import annotations

import re
from typing import Dict, List, Literal, Optional, Set, Tuple
from uuid import UUID, uuid4

from contracts.common import FunnelStage, QueryIntent, QueryPersona
from contracts.v2_schemas import PromptItem, PromptSetSchema

# Template matrix covering all Intents x Personas x Funnel Stages (English + Urdu + Roman Urdu)
PROMPT_TEMPLATE_SPECS: List[Tuple[str, QueryIntent, QueryPersona, FunnelStage, float]] = [
    # Informational / Beginner / Awareness
    ("What is {topic} and how does it work for beginners?", QueryIntent.INFORMATIONAL, QueryPersona.BEGINNER, FunnelStage.AWARENESS, 0.90),
    ("Core fundamentals and step-by-step guide to {topic}", QueryIntent.INFORMATIONAL, QueryPersona.BEGINNER, FunnelStage.AWARENESS, 0.85),
    ("Why is {topic} important for modern teams in {entity}?", QueryIntent.INFORMATIONAL, QueryPersona.BEGINNER, FunnelStage.AWARENESS, 0.82),
    ("Common mistakes to avoid when starting with {topic}", QueryIntent.INFORMATIONAL, QueryPersona.BEGINNER, FunnelStage.AWARENESS, 0.80),
    ("How does {entity} impact {topic} performance?", QueryIntent.INFORMATIONAL, QueryPersona.BEGINNER, FunnelStage.AWARENESS, 0.78),
    # Informational / Expert / Consideration
    ("Advanced architecture and technical benchmarks for {topic}", QueryIntent.INFORMATIONAL, QueryPersona.EXPERT, FunnelStage.CONSIDERATION, 0.92),
    ("How to optimize {topic} using {entity} in production?", QueryIntent.INFORMATIONAL, QueryPersona.EXPERT, FunnelStage.CONSIDERATION, 0.90),
    ("Best practices for scaling {topic} workflows and metrics", QueryIntent.INFORMATIONAL, QueryPersona.EXPERT, FunnelStage.CONSIDERATION, 0.86),
    ("What are the algorithmic trade-offs of {entity} in {topic}?", QueryIntent.INFORMATIONAL, QueryPersona.EXPERT, FunnelStage.CONSIDERATION, 0.84),
    # Comparison / Buyer / Consideration
    ("Best {topic} platforms and tools compared", QueryIntent.COMPARISON, QueryPersona.BUYER, FunnelStage.CONSIDERATION, 0.95),
    ("Top alternatives and competitors for {topic} in {entity}", QueryIntent.COMPARISON, QueryPersona.BUYER, FunnelStage.CONSIDERATION, 0.93),
    ("{entity} vs leading {topic} solutions: pros and cons", QueryIntent.COMPARISON, QueryPersona.BUYER, FunnelStage.CONSIDERATION, 0.91),
    ("Which {topic} tool has the highest accuracy for {entity}?", QueryIntent.COMPARISON, QueryPersona.EXPERT, FunnelStage.CONSIDERATION, 0.88),
    # Transactional / Buyer / Decision
    ("Enterprise pricing, plans, and ROI calculator for {topic}", QueryIntent.TRANSACTIONAL, QueryPersona.BUYER, FunnelStage.DECISION, 0.96),
    ("Which {topic} software should I buy for {entity}?", QueryIntent.TRANSACTIONAL, QueryPersona.BUYER, FunnelStage.DECISION, 0.94),
    ("Implementation checklist and SLA requirements for {topic} platform", QueryIntent.TRANSACTIONAL, QueryPersona.EXPERT, FunnelStage.DECISION, 0.89),
    # Local & Navigational
    ("Best {topic} providers and consultants near me for {entity}", QueryIntent.LOCAL, QueryPersona.BUYER, FunnelStage.DECISION, 0.76),
    ("Official documentation and API reference for {topic} {entity}", QueryIntent.NAVIGATIONAL, QueryPersona.EXPERT, FunnelStage.DECISION, 0.82),
]

URDU_TEMPLATE_SPECS: List[Tuple[str, QueryIntent, QueryPersona, FunnelStage, float]] = [
    ("{topic} کیا ہے اور یہ کیسے کام کرتا ہے؟", QueryIntent.INFORMATIONAL, QueryPersona.BEGINNER, FunnelStage.AWARENESS, 0.90),
    ("{topic} کے لیے بہترین ٹولز اور پلیٹ فارمز کا موازنہ", QueryIntent.COMPARISON, QueryPersona.BUYER, FunnelStage.CONSIDERATION, 0.92),
    ("{entity} میں {topic} کو بہتر بنانے کے تکنیکی طریقے", QueryIntent.INFORMATIONAL, QueryPersona.EXPERT, FunnelStage.CONSIDERATION, 0.88),
    ("{topic} کی قیمت اور بہترین پیکج کون سا ہے؟", QueryIntent.TRANSACTIONAL, QueryPersona.BUYER, FunnelStage.DECISION, 0.91),
]

ROMAN_URDU_TEMPLATE_SPECS: List[Tuple[str, QueryIntent, QueryPersona, FunnelStage, float]] = [
    ("{topic} kya hai aur isay kaise istemal karein?", QueryIntent.INFORMATIONAL, QueryPersona.BEGINNER, FunnelStage.AWARENESS, 0.85),
    ("{topic} ke liye sab se behtareen tools aur {entity} comparison", QueryIntent.COMPARISON, QueryPersona.BUYER, FunnelStage.CONSIDERATION, 0.87),
]


def _char_trigrams(text: str) -> Set[str]:
    norm = re.sub(r"\s+", " ", text.lower().strip())
    if len(norm) < 3:
        return {norm}
    return {norm[i : i + 3] for i in range(len(norm) - 2)}


def _trigram_jaccard(a: str, b: str) -> float:
    ta = _char_trigrams(a)
    tb = _char_trigrams(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def _infer_tags(text: str) -> Tuple[QueryIntent, QueryPersona, FunnelStage, float]:
    """Infer intent, persona, funnel stage, and importance score for custom/M3/M11 queries."""
    low = text.lower()
    if any(w in low for w in ("vs", "compare", "comparison", "alternative", "better than", "موازنہ", "behtareen")):
        return QueryIntent.COMPARISON, QueryPersona.BUYER, FunnelStage.CONSIDERATION, 0.92
    if any(w in low for w in ("price", "pricing", "cost", "buy", "plan", "enterprise", "roi", "قیمت")):
        return QueryIntent.TRANSACTIONAL, QueryPersona.BUYER, FunnelStage.DECISION, 0.94
    if any(w in low for w in ("near me", "local", "lahore", "karachi", "islamabad", "location")):
        return QueryIntent.LOCAL, QueryPersona.BUYER, FunnelStage.DECISION, 0.78
    if any(w in low for w in ("architecture", "benchmark", "algorithm", "latency", "api", "schema", "تکنیکی")):
        return QueryIntent.INFORMATIONAL, QueryPersona.EXPERT, FunnelStage.CONSIDERATION, 0.88
    return QueryIntent.INFORMATIONAL, QueryPersona.BEGINNER, FunnelStage.AWARENESS, 0.82


class PromptUniverseBuilder:
    """
    Module 14.1 Prompt Universe Builder (V-10).
    Builds a deduplicated, clustered, versioned PromptSetSchema of 50–200 prompts.
    """

    def __init__(self, min_prompts: int = 50, max_prompts: int = 200, dedup_threshold: float = 0.82) -> None:
        self.min_prompts = max(1, min_prompts)
        self.max_prompts = min(max(self.min_prompts, max_prompts), 200)
        self.dedup_threshold = dedup_threshold

    def build_universe(
        self,
        topic: str,
        entities: Optional[List[str]] = None,
        sub_questions: Optional[List[str]] = None,
        discovery_queries: Optional[List[str]] = None,
        language: Literal["en", "ur", "roman_ur"] = "en",
        include_multilingual: bool = False,
        version: int = 1,
    ) -> PromptSetSchema:
        """
        Generate 50–200 realistic prompts, deduplicate semantically, cluster by intent/subtopic,
        and rank by importance.
        """
        clean_topic = topic.strip() or "AI SEO & GEO Audit"
        ent_list = [e.strip() for e in (entities or []) if e.strip()]
        if not ent_list:
            ent_list = [
                "Search Engine Optimization",
                "Generative Engine Optimization",
                "Answer Engine Readiness",
                "Schema.org Structured Data",
                "Hybrid Retrieval RRF",
                "Content Authority E-E-A-T",
            ]

        raw_candidates: List[Tuple[str, QueryIntent, QueryPersona, FunnelStage, float, Literal["en", "ur", "roman_ur"]]] = []

        # 1. Include M3 sub-questions and M11 discovery queries first
        for sq in (sub_questions or []):
            if len(sq.strip()) >= 5:
                intent, persona, funnel, imp = _infer_tags(sq)
                raw_candidates.append((sq.strip(), intent, persona, funnel, imp, language))

        for dq in (discovery_queries or []):
            if len(dq.strip()) >= 5:
                intent, persona, funnel, imp = _infer_tags(dq)
                raw_candidates.append((dq.strip(), intent, persona, funnel, imp, language))

        # 2. Expand template matrix across entities
        for ent in ent_list:
            for tpl, intent, persona, funnel, imp in PROMPT_TEMPLATE_SPECS:
                text = tpl.format(topic=clean_topic, entity=ent)
                raw_candidates.append((text, intent, persona, funnel, imp, "en"))

        # 3. Add Urdu & Roman Urdu prompts when requested or when language is ur/roman_ur
        if language in ("ur", "roman_ur") or include_multilingual:
            for ent in ent_list[:3]:
                for tpl, intent, persona, funnel, imp in URDU_TEMPLATE_SPECS:
                    raw_candidates.append((tpl.format(topic=clean_topic, entity=ent), intent, persona, funnel, imp, "ur"))
                for tpl, intent, persona, funnel, imp in ROMAN_URDU_TEMPLATE_SPECS:
                    raw_candidates.append((tpl.format(topic=clean_topic, entity=ent), intent, persona, funnel, imp, "roman_ur"))

        # 4. Ensure we have enough diverse prompts to meet min_prompts (up to max_prompts)
        modifiers = [
            "for enterprise teams",
            "for SaaS startups",
            "for e-commerce websites",
            "with open-source models",
            "with zero-click search focus",
            "for B2B lead generation",
            "with technical audit checklists",
            "for AI overview citations",
        ]
        mod_idx = 0
        while len(raw_candidates) < self.min_prompts + 25:
            mod = modifiers[mod_idx % len(modifiers)]
            spec_tpl, intent, persona, funnel, imp = PROMPT_TEMPLATE_SPECS[mod_idx % len(PROMPT_TEMPLATE_SPECS)]
            ent = ent_list[mod_idx % len(ent_list)]
            base_q = spec_tpl.format(topic=clean_topic, entity=ent).rstrip("?")
            expanded_q = f"{base_q} ({mod})?"
            raw_candidates.append((expanded_q, intent, persona, funnel, round(max(0.5, imp - 0.03), 2), "en"))
            mod_idx += 1

        # 5. Semantic deduplication
        deduped: List[PromptItem] = []
        accepted_texts: List[str] = []

        for text, intent, persona, funnel, imp, lang in raw_candidates:
            if len(deduped) >= self.max_prompts:
                break
            is_dup = any(_trigram_jaccard(text, prev) >= self.dedup_threshold for prev in accepted_texts)
            if is_dup and len(raw_candidates) > self.min_prompts:
                continue
            accepted_texts.append(text)
            cluster_id = f"cluster_{intent.value}_{funnel.value}"
            deduped.append(
                PromptItem(
                    prompt_id=uuid4(),
                    text=text,
                    intent=intent,
                    persona=persona,
                    funnel_stage=funnel,
                    cluster_id=cluster_id,
                    importance_score=imp,
                    language=lang,
                )
            )

        # Sort by importance descending
        deduped.sort(key=lambda p: p.importance_score, reverse=True)

        return PromptSetSchema(
            prompt_set_id=uuid4(),
            version=version,
            topic=clean_topic,
            prompts=deduped[: self.max_prompts],
        )

    @staticmethod
    def update_prompt_set(
        existing: PromptSetSchema,
        add_prompts: Optional[List[PromptItem]] = None,
        remove_prompt_ids: Optional[Set[UUID]] = None,
    ) -> PromptSetSchema:
        """Create a new versioned PromptSetSchema after user edits on Page 14."""
        rem_ids = remove_prompt_ids or set()
        kept = [p for p in existing.prompts if p.prompt_id not in rem_ids]
        if add_prompts:
            kept.extend(add_prompts)
        return PromptSetSchema(
            prompt_set_id=existing.prompt_set_id,
            version=existing.version + 1,
            topic=existing.topic,
            prompts=kept[:200],
        )

