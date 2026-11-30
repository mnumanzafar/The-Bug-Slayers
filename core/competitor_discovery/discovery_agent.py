"""
Module 11 (V-01, V-02, V-03): Competitor Discovery Agent.
Implements:
  - Target Profiler & Discovery Query Planner
  - Multi-Source Candidate Collector (Search API, LLM Mentions, CommonCrawl, Outbound Links, User-Supplied)
  - CompScore Evaluation & Ranking (`V-01`)
  - "Is This Really Your Competitor?" Confirmation Mode (`V-02`)
  - Promote-to-Reference Workflow (`V-03`)
"""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Literal, Optional, Sequence, Set, Tuple, Union
from uuid import UUID

from contracts.common import EvidenceLabel
from contracts.core_schemas import ContentChunk, PageData, SubQuestion
from contracts.v2_schemas import (
    CompetitorCandidate,
    CompetitorConfirmationRow,
    CompetitorDiscoveryResult,
)
from core.backlinks.cdx_analyzer import extract_domain
from core.chunker import HeadingAwareChunker
from core.competitor_discovery.classifier_and_scorer import (
    classify_candidate_domain,
    compute_comp_score,
    compute_entity_jaccard_overlap,
    compute_semantic_similarity_metrics,
    compute_sub_question_overlap,
    evaluate_competitor_confirmation,
)
from core.embedder.bge_embedder import BGEEmbedder
from core.retrieval.interfaces import EmbeddingModelProtocol

SourceLiteral = Literal[
    "search_api", "llm_api", "common_crawl", "outbound_links", "user_supplied"
]


class CompetitorDiscoveryAgent:
    """
    End-to-end Module 11 Competitor Discovery & Confirmation Agent (`V-01`, `V-02`, `V-03`).
    """

    def __init__(
        self,
        embedder: Optional[EmbeddingModelProtocol] = None,
        chunker: Optional[HeadingAwareChunker] = None,
    ) -> None:
        self.embedder: EmbeddingModelProtocol = embedder or BGEEmbedder()
        self.chunker = chunker or HeadingAwareChunker()

    @staticmethod
    def plan_discovery_queries(
        topic: str,
        target_page: PageData,
        sub_questions: Optional[Sequence[SubQuestion]] = None,
        max_queries: int = 8,
    ) -> List[str]:
        """
        Generate diverse discovery search/LLM prompts from the target page profile and sub-questions.
        """
        base = (topic or target_page.title or "topic").strip()
        queries: List[str] = [
            f"{base} complete guide",
            f"best {base} tools and platforms",
            f"{base} architecture benchmark comparison",
        ]
        for h1 in target_page.h1_tags[:2]:
            if h1.strip() and h1.strip() not in queries:
                queries.append(h1.strip())
        for sq in (sub_questions or [])[:4]:
            if sq.text.strip() and sq.text.strip() not in queries:
                queries.append(sq.text.strip())
        return queries[: max(1, int(max_queries))]

    def discover_and_confirm(
        self,
        job_id: UUID,
        topic: str,
        target_page: PageData,
        target_chunks: Sequence[ContentChunk],
        sub_questions: Sequence[SubQuestion],
        candidate_pages: Sequence[PageData],
        candidate_chunks_by_url: Optional[Dict[str, Sequence[ContentChunk]]] = None,
        user_supplied_urls: Optional[Sequence[str]] = None,
        search_api_results_by_query: Optional[Dict[str, Sequence[str]]] = None,
        llm_mentions_by_prompt: Optional[Dict[str, Sequence[str]]] = None,
        common_crawl_urls: Optional[Sequence[str]] = None,
    ) -> CompetitorDiscoveryResult:
        """
        Discover, classify, and score candidate competitor pages (`V-01`), and verify
        user-supplied competitor URLs (`V-02`).
        """
        target_domain = extract_domain(target_page.url)
        t_chunks = (
            list(target_chunks)
            if target_chunks
            else self.chunker.chunk_page(target_page, topic=topic)
        )

        has_search_api = bool(search_api_results_by_query)
        has_llm_api = bool(llm_mentions_by_prompt)
        mode: Literal["full", "limited"] = (
            "full" if (has_search_api or has_llm_api) else "limited"
        )

        # Track provenance per candidate domain/URL
        surfaced_queries_by_dom: Dict[str, List[str]] = defaultdict(list)
        llm_prompts_by_dom: Dict[str, List[str]] = defaultdict(list)
        sources_by_dom: Dict[str, Set[SourceLiteral]] = defaultdict(set)

        total_search_queries = max(1, len(search_api_results_by_query or {}))
        for q_text, urls in (search_api_results_by_query or {}).items():
            seen_in_q: Set[str] = set()
            for u in urls:
                dom = extract_domain(u)
                if dom and dom != target_domain and dom not in seen_in_q:
                    seen_in_q.add(dom)
                    surfaced_queries_by_dom[dom].append(q_text)
                    sources_by_dom[dom].add("search_api")

        total_llm_prompts = max(1, len(llm_mentions_by_prompt or {}))
        for p_text, urls_or_doms in (llm_mentions_by_prompt or {}).items():
            seen_in_p: Set[str] = set()
            for item in urls_or_doms:
                dom = extract_domain(item)
                if dom and dom != target_domain and dom not in seen_in_p:
                    seen_in_p.add(dom)
                    llm_prompts_by_dom[dom].append(p_text)
                    sources_by_dom[dom].add("llm_api")

        for u in common_crawl_urls or []:
            dom = extract_domain(u)
            if dom and dom != target_domain:
                sources_by_dom[dom].add("common_crawl")

        for u in target_page.external_links or []:
            dom = extract_domain(u)
            if dom and dom != target_domain:
                sources_by_dom[dom].add("outbound_links")

        user_url_set = set(user_supplied_urls or [])
        user_dom_to_url: Dict[str, str] = {}
        for u in user_supplied_urls or []:
            dom = extract_domain(u)
            if dom:
                user_dom_to_url[dom] = u
                sources_by_dom[dom].add("user_supplied")

        chunk_map = dict(candidate_chunks_by_url or {})
        candidates: List[CompetitorCandidate] = []
        confirmations: List[CompetitorConfirmationRow] = []

        for c_page in candidate_pages:
            c_dom = extract_domain(c_page.url)
            if not c_dom or c_dom == target_domain:
                continue

            c_chunks = (
                list(chunk_map[c_page.url])
                if c_page.url in chunk_map
                else self.chunker.chunk_page(c_page, topic=topic)
            )

            sem_sim_topk, centroid_cos = compute_semantic_similarity_metrics(
                target_chunks=t_chunks,
                candidate_chunks=c_chunks,
                embedder=self.embedder,
            )
            entity_jacc = compute_entity_jaccard_overlap(t_chunks, c_chunks)
            sq_ratio, sq_list = compute_sub_question_overlap(
                sub_questions=sub_questions,
                candidate_chunks=c_chunks,
                embedder=self.embedder,
            )

            serp_f = (
                round(len(surfaced_queries_by_dom[c_dom]) / float(total_search_queries), 4)
                if has_search_api
                else 0.0
            )
            ai_f = (
                round(len(llm_prompts_by_dom[c_dom]) / float(total_llm_prompts), 4)
                if has_llm_api
                else 0.0
            )

            comp_class, penalty = classify_candidate_domain(
                url=c_page.url,
                candidate_text=f"{c_page.title} {c_page.clean_text}",
                sem_sim_topk=sem_sim_topk,
            )
            comp_score = compute_comp_score(
                sem_sim_topk=sem_sim_topk,
                serp_freq=serp_f,
                ai_mention_freq=ai_f,
                entity_overlap_jaccard=entity_jacc,
                type_penalty=penalty,
                has_search_api=has_search_api,
                has_llm_api=has_llm_api,
            )

            dom_sources = sorted(sources_by_dom.get(c_dom) or {"outbound_links"})
            ev_label = (
                EvidenceLabel.OBSERVED
                if (has_search_api or has_llm_api)
                else EvidenceLabel.SIMULATED
            )

            cand = CompetitorCandidate(
                job_id=job_id,
                domain=c_dom,
                url=c_page.url,
                competitor_class=comp_class,
                comp_score=comp_score,
                sem_sim_topk=sem_sim_topk,
                centroid_cosine=centroid_cos,
                serp_freq=min(1.0, serp_f),
                ai_mention_freq=min(1.0, ai_f),
                entity_overlap_jaccard=entity_jacc,
                type_penalty=penalty,
                sub_question_overlap_ratio=sq_ratio,
                surfaced_by_queries=surfaced_queries_by_dom[c_dom],
                mentioned_in_ai_answers=llm_prompts_by_dom[c_dom],
                overlapping_sub_questions=sq_list,
                sources_used=dom_sources,  # type: ignore[arg-type]
                promoted_to_reference=c_page.url in user_url_set,
                evidence_label=ev_label,
            )
            candidates.append(cand)

            if c_page.url in user_url_set or c_dom in user_dom_to_url:
                verdict = evaluate_competitor_confirmation(
                    comp_score=comp_score,
                    sub_question_overlap_ratio=sq_ratio,
                )
                confirmations.append(
                    CompetitorConfirmationRow(
                        url=c_page.url,
                        domain=c_dom,
                        comp_score=comp_score,
                        sub_question_overlap_ratio=sq_ratio,
                        verdict=verdict,
                        evidence_label=ev_label,
                    )
                )

        candidates.sort(key=lambda c: (-c.comp_score, -c.sub_question_overlap_ratio, c.domain))
        return CompetitorDiscoveryResult(
            job_id=job_id,
            mode=mode,
            candidates=candidates,
            user_confirmations=confirmations,
        )

    @staticmethod
    def promote_candidate_to_reference(
        discovery_result: CompetitorDiscoveryResult,
        candidate_id_or_url: Union[UUID, str],
        existing_reference_urls: Optional[Sequence[str]] = None,
    ) -> Tuple[CompetitorDiscoveryResult, List[str]]:
        """
        Promote a discovered `CompetitorCandidate` to the active reference page pool (`V-03`)
        so it feeds into Module 3 Coverage, Module 4 RAG Evidence, and Module 5 Recommendations.
        """
        ref_urls: List[str] = list(existing_reference_urls or [])
        target_str = str(candidate_id_or_url).strip()

        for cand in discovery_result.candidates:
            if str(cand.candidate_id) == target_str or cand.url == target_str or cand.domain == target_str:
                cand.promoted_to_reference = True
                if cand.url not in ref_urls:
                    ref_urls.append(cand.url)

        return discovery_result, ref_urls

