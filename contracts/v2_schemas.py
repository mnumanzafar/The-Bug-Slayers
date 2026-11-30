"""
Pydantic v2 contracts for v2 Intelligence Platform Extensions (Modules 11–24)
and Unified Visibility Score v2 (v2_modules_spec.md, methodology.md Part 2).
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from contracts.common import (
    AILikenessBand,
    BrandClaimLabel,
    CheckStatus,
    CompetitorClass,
    CompetitorConfirmation,
    ConformalInterval,
    EvidenceLabel,
    FunnelStage,
    QueryGenerationMode,
    QueryIntent,
    QueryPersona,
    RenderVerdict,
    RetrievalMethod,
    utc_now,
    validate_http_url,
)


# =============================================================================
# Module 11: Competitor Discovery Agent (Page 12)
# =============================================================================


class CompetitorCandidate(BaseModel):
    """Discovered or verified competitor domain/page (methodology.md §6)."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: UUID = Field(default_factory=uuid4)
    job_id: UUID
    domain: str
    url: str
    competitor_class: CompetitorClass
    comp_score: float = Field(..., ge=0.0, le=1.0)
    sem_sim_topk: float = Field(default=0.0, ge=0.0, le=1.0)
    centroid_cosine: float = Field(default=0.0, ge=0.0, le=1.0)
    serp_freq: float = Field(default=0.0, ge=0.0, le=1.0)
    ai_mention_freq: float = Field(default=0.0, ge=0.0, le=1.0)
    entity_overlap_jaccard: float = Field(default=0.0, ge=0.0, le=1.0)
    type_penalty: float = Field(default=0.0, ge=0.0, le=1.0)
    sub_question_overlap_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    surfaced_by_queries: List[str] = Field(default_factory=list)
    mentioned_in_ai_answers: List[str] = Field(default_factory=list)
    overlapping_sub_questions: List[str] = Field(default_factory=list)
    sources_used: List[Literal["search_api", "llm_api", "common_crawl", "outbound_links", "user_supplied"]] = Field(
        default_factory=list
    )
    promoted_to_reference: bool = False
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)

    @field_validator("url")
    @classmethod
    def check_url(cls, v: str) -> str:
        return validate_http_url(v)


class CompetitorConfirmationRow(BaseModel):
    """Confirmation verdict for a user-supplied competitor URL (Page 12)."""

    model_config = ConfigDict(extra="forbid")

    url: str
    domain: str
    comp_score: float = Field(..., ge=0.0, le=1.0)
    sub_question_overlap_ratio: float = Field(..., ge=0.0, le=1.0)
    verdict: CompetitorConfirmation
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


class CompetitorDiscoveryResult(BaseModel):
    """Complete Module 11 output displayed on Page 12."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    mode: Literal["full", "limited"] = "limited"
    candidates: List[CompetitorCandidate] = Field(default_factory=list)
    user_confirmations: List[CompetitorConfirmationRow] = Field(default_factory=list)


# =============================================================================
# Module 12: Site Crawl & 20-Point Site Health Engine (Page 13)
# =============================================================================


class SitePageNode(BaseModel):
    """Node in the crawled SiteGraph (architecture.md §9.4)."""

    model_config = ConfigDict(extra="forbid")

    url: str
    status_code: int
    click_depth: int = Field(default=0, ge=0)
    in_links_count: int = Field(default=0, ge=0)
    out_links_count: int = Field(default=0, ge=0)
    canonical_url: Optional[str] = None
    title: str = ""
    meta_description: str = ""
    h1_count: int = Field(default=0, ge=0)
    is_orphan: bool = False
    is_soft_404: bool = False
    in_sitemap: bool = False
    is_noindex: bool = False


class SiteLinkEdge(BaseModel):
    """Directed link edge in the crawled SiteGraph."""

    model_config = ConfigDict(extra="forbid")

    source_url: str
    target_url: str
    anchor_text: str = ""
    rel: Optional[str] = None
    is_generic_anchor: bool = False
    target_status_code: Optional[int] = None


class SiteCheckResult(BaseModel):
    """Single check result from the 20-point site-level checklist (methodology.md §7)."""

    model_config = ConfigDict(extra="forbid")

    check_id: str
    group: Literal[
        "Indexability",
        "HTTPS",
        "Status & Redirects",
        "Canonicals & Duplicates",
        "Structure & Links",
        "Headings & Slugs",
        "Images",
        "Schema",
        "i18n",
    ]
    title: str
    status: CheckStatus
    status_score: float = Field(..., ge=0.0, le=1.0)
    severity_weight: float = Field(default=1.0, gt=0.0)
    affected_urls: List[str] = Field(default_factory=list)
    summary: str
    fix_text: str
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.RULE)


class RedirectChainItem(BaseModel):
    """Redirect chain or loop detected during site crawl."""

    model_config = ConfigDict(extra="forbid")

    initial_url: str
    hops: List[str] = Field(default_factory=list)
    status_codes: List[int] = Field(default_factory=list)
    final_url: str
    is_loop: bool = False
    uses_temporary_302: bool = False


class SiteGraphSchema(BaseModel):
    """Complete link graph and topology statistics for Page 13."""

    model_config = ConfigDict(extra="forbid")

    crawl_id: UUID = Field(default_factory=uuid4)
    pages: List[SitePageNode] = Field(default_factory=list)
    edges: List[SiteLinkEdge] = Field(default_factory=list)
    click_depth_histogram: Dict[int, int] = Field(default_factory=dict)
    orphan_urls: List[str] = Field(default_factory=list)
    redirect_chains: List[RedirectChainItem] = Field(default_factory=list)


class SiteHealthResult(BaseModel):
    """Complete Module 12 output displayed on Page 13."""

    model_config = ConfigDict(extra="forbid")

    crawl_id: UUID
    job_id: Optional[UUID] = None
    root_url: str
    site_health_score: float = Field(..., ge=0.0, le=100.0)
    pages_crawled: int = Field(..., ge=0, le=100)
    issues_count: int = Field(default=0, ge=0)
    orphans_count: int = Field(default=0, ge=0)
    avg_click_depth: float = Field(default=0.0, ge=0.0)
    checks: List[SiteCheckResult] = Field(default_factory=list)
    graph: SiteGraphSchema
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.RULE)


# =============================================================================
# Module 13: AI Crawler View — Raw vs Rendered HTML Parity (Page 13 Tab)
# =============================================================================


class RenderDiffBlock(BaseModel):
    """Diff segment between raw HTML and Playwright-rendered DOM."""

    model_config = ConfigDict(extra="forbid")

    element_type: Literal["heading", "paragraph", "table", "link", "schema", "meta"]
    text_snippet: str
    visibility: Literal["both", "rendered_only", "raw_only"]


class RenderParitySchema(BaseModel):
    """Module 13 output (methodology.md §8 multiset ContentParity)."""

    model_config = ConfigDict(extra="forbid")

    page_id: UUID
    url: str
    content_parity: float = Field(..., ge=0.0, le=1.0)
    link_parity: float = Field(..., ge=0.0, le=1.0)
    meta_parity: float = Field(..., ge=0.0, le=1.0)
    verdict: RenderVerdict
    raw_word_count: int = Field(default=0, ge=0)
    rendered_word_count: int = Field(default=0, ge=0)
    diff_blocks: List[RenderDiffBlock] = Field(default_factory=list)
    recommendation: str = ""
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.RULE)


# =============================================================================
# Module 14: AI Visibility Tracker & Mini-Answer Synthesizer (Page 14)
# =============================================================================


class PromptItem(BaseModel):
    """Single tagged prompt in a versioned PromptSet (M14.1)."""

    model_config = ConfigDict(extra="forbid")

    prompt_id: UUID = Field(default_factory=uuid4)
    text: str = Field(..., min_length=3)
    intent: QueryIntent
    persona: QueryPersona
    funnel_stage: FunnelStage
    cluster_id: str = "cluster_0"
    importance_score: float = Field(default=1.0, ge=0.0, le=1.0)
    language: Literal["en", "ur", "roman_ur"] = "en"


class PromptSetSchema(BaseModel):
    """Versioned prompt universe for a topic (50–200 prompts)."""

    model_config = ConfigDict(extra="forbid")

    prompt_set_id: UUID = Field(default_factory=uuid4)
    version: int = Field(default=1, ge=1)
    topic: str
    prompts: List[PromptItem] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class LLMAnswerRecord(BaseModel):
    """Single observed answer from an official LLM API run (M14.2)."""

    model_config = ConfigDict(extra="forbid")

    answer_id: UUID = Field(default_factory=uuid4)
    run_id: UUID
    prompt_id: UUID
    prompt_text: str
    provider: str
    model_name: str
    model_version: str
    run_idx: int = Field(..., ge=1)
    answer_text: str
    cited_urls: List[str] = Field(default_factory=list)
    mentioned_brands: List[str] = Field(default_factory=list)
    first_mention_rank: Optional[int] = Field(default=None, ge=1)
    sentiment: Literal["positive", "neutral", "negative"] = "neutral"
    observed_at: datetime = Field(default_factory=utc_now)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.OBSERVED)


class VisibilityMetricSchema(BaseModel):
    """Observed Share of Model (SoM), Citation Share (CS), PWV & Wilson CIs per brand (methodology.md §9)."""

    model_config = ConfigDict(extra="forbid")

    brand_or_domain: str
    is_target: bool = False
    share_of_model: float = Field(..., ge=0.0, le=1.0)
    som_wilson_ci_low: float = Field(..., ge=0.0, le=1.0)
    som_wilson_ci_high: float = Field(..., ge=0.0, le=1.0)
    citation_share: float = Field(default=0.0, ge=0.0, le=1.0)
    cs_wilson_ci_low: float = Field(default=0.0, ge=0.0, le=1.0)
    cs_wilson_ci_high: float = Field(default=0.0, ge=0.0, le=1.0)
    position_weighted_visibility: float = Field(default=0.0, ge=0.0, le=1.0)
    sentiment_counts: Dict[Literal["positive", "neutral", "negative"], int] = Field(
        default_factory=lambda: {"positive": 0, "neutral": 0, "negative": 0}
    )
    by_provider_som: Dict[str, float] = Field(default_factory=dict)
    n_answers: int = Field(..., ge=1)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.OBSERVED)


class CitationGapRow(BaseModel):
    """Prompt where >=1 competitor is cited in >=50% of runs and target in 0% (Page 14)."""

    model_config = ConfigDict(extra="forbid")

    prompt_id: UUID
    prompt_text: str
    competitors_cited: Dict[str, float] = Field(default_factory=dict)
    target_citation_rate: float = Field(default=0.0, ge=0.0, le=1.0)


class MiniAnswerCitation(BaseModel):
    """Numbered citation in a simulated Mini-Answer (M14.3)."""

    model_config = ConfigDict(extra="forbid")

    citation_index: int = Field(..., ge=1)
    chunk_id: UUID
    source_url: str
    snippet: str


class MiniAnswerResult(BaseModel):
    """Simulated 'mini-Perplexity' grounded answer (M14.3, always labelled Simulated)."""

    model_config = ConfigDict(extra="forbid")

    prompt_text: str
    synthesized_answer: str
    citations: List[MiniAnswerCitation] = Field(default_factory=list)
    target_cited: bool = False
    faithfulness_verified: bool = True
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


class VisibilityTrackerResult(BaseModel):
    """Complete Module 14 output displayed on Page 14."""

    model_config = ConfigDict(extra="forbid")

    run_id: UUID = Field(default_factory=uuid4)
    job_id: UUID
    prompt_set_version: int = 1
    prompts_count: int = Field(default=0, ge=0)
    providers_used: List[str] = Field(default_factory=list)
    repeats_per_prompt: int = Field(default=3, ge=1)
    total_answers: int = Field(default=0, ge=0)
    split_half_reliability: Optional[float] = Field(default=None, ge=-1.0, le=1.0)
    brand_metrics: List[VisibilityMetricSchema] = Field(default_factory=list)
    citation_gaps: List[CitationGapRow] = Field(default_factory=list)
    mini_answers: List[MiniAnswerResult] = Field(default_factory=list)
    observed_at: datetime = Field(default_factory=utc_now)


# =============================================================================
# Module 15: Brand Truth — Hallucination & Fact Consistency (Page 15)
# =============================================================================


class BrandClaimRecord(BaseModel):
    """Atomic claim extracted from AI answers and verified against site evidence."""

    model_config = ConfigDict(extra="forbid")

    claim_id: UUID = Field(default_factory=uuid4)
    answer_id: Optional[UUID] = None
    claim_text: str
    verdict: BrandClaimLabel
    nli_confidence: float = Field(..., ge=0.0, le=1.0)
    evidence_chunk_id: Optional[UUID] = None
    site_evidence_snippet: Optional[str] = None
    source_page_url: Optional[str] = None
    suggested_fix: Optional[str] = None


class BrandTruthResult(BaseModel):
    """Complete Module 15 output displayed on Page 15 (methodology.md §10)."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    brand_name: str
    brand_truth_score: float = Field(..., ge=0.0, le=100.0)
    hallucination_rate: float = Field(..., ge=0.0, le=1.0)
    supported_count: int = Field(..., ge=0)
    contradicted_count: int = Field(..., ge=0)
    unverifiable_count: int = Field(..., ge=0)
    lambda_unverifiable_weight: float = Field(default=0.5, ge=0.0, le=1.0)
    claims: List[BrandClaimRecord] = Field(default_factory=list)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.MODEL_ESTIMATE)


# =============================================================================
# Module 16: Content Authenticity v2 — AI-Likeness, Info Gain & Entity Graph (Page 16)
# =============================================================================


class AILikenessSignals(BaseModel):
    """Normalized [0, 1] local signals S1–S7 (v2_modules_spec.md §M16)."""

    model_config = ConfigDict(extra="forbid")

    s1_predictability_perplexity: float = Field(..., ge=0.0, le=1.0)
    s2_burstiness_low_variance: float = Field(..., ge=0.0, le=1.0)
    s3_low_lexical_diversity: float = Field(..., ge=0.0, le=1.0)
    s4_stock_phrase_density: float = Field(..., ge=0.0, le=1.0)
    s5_template_skeleton_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    s6_first_hand_evidence_absence: float = Field(..., ge=0.0, le=1.0)
    s7_low_information_gain: float = Field(..., ge=0.0, le=1.0)


class SectionInformationGain(BaseModel):
    """Information Gain per section/chunk vs reference corpus (methodology.md §11)."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    heading: str
    information_gain: float = Field(..., ge=0.0, le=1.0)
    unique_facts_count: int = Field(default=0, ge=0)


class EntityGraphNode(BaseModel):
    """Node in the spaCy + Schema.org @id Entity Graph (Page 16)."""

    model_config = ConfigDict(extra="forbid")

    entity_id: str
    label: str
    entity_type: str
    defined_on_target: bool = False
    defined_by_competitors: bool = False
    schema_id_linked: bool = False


class EntityGraphEdge(BaseModel):
    """Relation edge in the Entity Graph."""

    model_config = ConfigDict(extra="forbid")

    source_entity_id: str
    target_entity_id: str
    relation: str


class AuthenticityV2Result(BaseModel):
    """Complete Module 16 output displayed on Page 16."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    page_id: UUID
    ai_likeness_band: AILikenessBand
    calibrated_confidence: float = Field(..., ge=0.0, le=1.0)
    published_human_fpr_overall: float = Field(default=0.08, ge=0.0, le=1.0)
    published_human_fpr_subgroups: Dict[str, float] = Field(
        default_factory=lambda: {"native_en": 0.06, "non_native_en": 0.12, "urdu": 0.10}
    )
    signals: AILikenessSignals
    evidence_sentences: List[str] = Field(default_factory=list)
    generic_content_score: float = Field(..., ge=0.0, le=100.0)
    information_gain_mean: float = Field(..., ge=0.0, le=1.0)
    unique_facts_total: int = Field(default=0, ge=0)
    section_information_gains: List[SectionInformationGain] = Field(default_factory=list)
    entity_nodes: List[EntityGraphNode] = Field(default_factory=list)
    entity_edges: List[EntityGraphEdge] = Field(default_factory=list)
    competitor_entity_gaps: List[str] = Field(default_factory=list)
    expert_interview_questions: List[str] = Field(default_factory=list)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.MODEL_ESTIMATE)


# =============================================================================
# Module 17: Optimization Lab — Playground, Tactic Lab, Fix Pack, Diff (Page 17)
# =============================================================================


class PlaygroundScoreResponse(BaseModel):
    """Live re-scoring response for Content Playground (M17.1, target <= 1.5s warm)."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    heading: str
    before_retrieval_freq: float = Field(..., ge=0.0, le=1.0)
    after_retrieval_freq: float = Field(..., ge=0.0, le=1.0)
    before_rank: float = Field(..., ge=1.0)
    after_rank: float = Field(..., ge=1.0)
    answer_first_passed: bool
    quality_score_before: float = Field(..., ge=0.0, le=1.0)
    quality_score_after: float = Field(..., ge=0.0, le=1.0)
    shap_deltas: Dict[str, float] = Field(default_factory=dict)
    counterfactual_hints: List[str] = Field(default_factory=list)
    latency_ms: int = Field(default=0, ge=0)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


class TacticLiftResult(BaseModel):
    """Single tactic experiment result in GEO Tactic Lab (M17.2, methodology.md §12)."""

    model_config = ConfigDict(extra="forbid")

    tactic_name: Literal[
        "cite_credible_sources",
        "add_statistics",
        "add_expert_quotations",
        "simplify_language",
        "improve_fluency",
        "add_definitions",
        "restructure_list_table_faq",
        "answer_first_rewrite",
        "keyword_stuffing_negative_control",
    ]
    is_negative_control: bool = False
    rewritten_text: str
    placeholders_inserted: List[str] = Field(default_factory=list)
    anti_fabrication_passed: bool = True
    before_freq: float = Field(..., ge=0.0, le=1.0)
    after_freq: float = Field(..., ge=0.0, le=1.0)
    lift_delta: float = Field(..., ge=-1.0, le=1.0)
    ci_95_low: float = Field(..., ge=-1.0, le=1.0)
    ci_95_high: float = Field(..., ge=-1.0, le=1.0)
    significant_positive_lift: bool = False
    accepted: bool = True


class TacticLabResult(BaseModel):
    """Complete GEO Tactic Lab experiment output for a weak chunk."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    original_text: str
    tactics: List[TacticLiftResult] = Field(default_factory=list)
    negative_control_reliable: bool = True
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


class FixPackArtifact(BaseModel):
    """Single validated artifact inside a downloadable Fix Pack (M17.3)."""

    model_config = ConfigDict(extra="forbid")

    artifact_type: Literal[
        "meta_tags",
        "json_ld",
        "faq_block",
        "llms_txt",
        "robots_txt",
        "sitemap_xml",
        "redirect_map",
        "image_alt_suggestions",
        "expert_interview_questions",
        "content_brief",
    ]
    filename: str
    content: str
    validator_passed: bool = True
    validation_notes: List[str] = Field(default_factory=list)


class FixPackSchema(BaseModel):
    """Complete Fix Pack bundle (Page 17)."""

    model_config = ConfigDict(extra="forbid")

    fixpack_id: UUID = Field(default_factory=uuid4)
    job_id: UUID
    created_at: datetime = Field(default_factory=utc_now)
    artifacts: List[FixPackArtifact] = Field(default_factory=list)
    all_validated: bool = True
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.RULE)


class ChunkDiffItem(BaseModel):
    """Aligned chunk delta between two page snapshots (M17.4)."""

    model_config = ConfigDict(extra="forbid")

    edit_type: Literal["modified", "added", "removed", "unchanged"]
    heading: str
    old_chunk_id: Optional[UUID] = None
    new_chunk_id: Optional[UUID] = None
    alignment_similarity: float = Field(default=1.0, ge=0.0, le=1.0)
    delta_retrieval_score: float = Field(default=0.0, ge=-100.0, le=100.0)
    attribution_summary: str


class SnapshotDiffResult(BaseModel):
    """Semantic diff and impact attribution across snapshots (Page 17)."""

    model_config = ConfigDict(extra="forbid")

    page_id: UUID
    old_snapshot_date: datetime
    new_snapshot_date: datetime
    overall_score_delta: float
    chunk_diffs: List[ChunkDiffItem] = Field(default_factory=list)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.SIMULATED)


# =============================================================================
# Module 18: Experience & Visual Audit — Mobile, CWV, Image Intelligence (Page 18)
# =============================================================================


class MobileCheckResult(BaseModel):
    """Playwright 390x844 mobile emulation check output (M18.1)."""

    model_config = ConfigDict(extra="forbid")

    viewport_meta_present: bool = True
    has_horizontal_overflow: bool = False
    min_body_font_size_px: float = Field(default=16.0, gt=0.0)
    small_tap_targets_count: int = Field(default=0, ge=0)
    has_fullscreen_interstitial: bool = False
    desktop_mobile_parity: bool = True
    mobile_screenshot_path: Optional[str] = None
    desktop_screenshot_path: Optional[str] = None
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.RULE)


class CoreWebVitalsResult(BaseModel):
    """PageSpeed Insights field/lab data or local timing fallback probe (M18.2)."""

    model_config = ConfigDict(extra="forbid")

    mode: Literal["psi_api", "local_fallback_limited"] = "local_fallback_limited"
    lcp_seconds: Optional[float] = Field(default=None, ge=0.0)
    inp_ms: Optional[float] = Field(default=None, ge=0.0)
    cls_score: Optional[float] = Field(default=None, ge=0.0)
    ttfb_seconds: float = Field(..., ge=0.0)
    lab_performance_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    transfer_size_kb: Optional[float] = Field(default=None, ge=0.0)
    request_count: Optional[int] = Field(default=None, ge=0)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.OBSERVED)


class ImageIntelligenceItem(BaseModel):
    """OCR text-only-in-image, CLIP alt consistency & format check per image (M18.3)."""

    model_config = ConfigDict(extra="forbid")

    image_src: str
    format_ext: str = ""
    estimated_weight_kb: float = Field(default=0.0, ge=0.0)
    current_alt: str = ""
    ocr_extracted_text: str = ""
    has_text_only_in_image: bool = False
    alt_image_clip_similarity: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    possible_alt_mismatch: bool = False
    suggested_alt: str = ""
    issues: List[str] = Field(default_factory=list)


class ExperienceAuditResult(BaseModel):
    """Complete Module 18 output displayed on Page 18."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    page_id: UUID
    mobile: MobileCheckResult
    cwv: CoreWebVitalsResult
    images: List[ImageIntelligenceItem] = Field(default_factory=list)
    vision_review_notes: Optional[str] = None
    vision_evidence_label: EvidenceLabel = Field(default=EvidenceLabel.MODEL_OPINION)


# =============================================================================
# Module 19: Local SEO & NAP Consistency (Page 13 / Page 18 Panel)
# =============================================================================


class NAPRecordSchema(BaseModel):
    """Extracted & E.164-normalized Name, Address, Phone record (M19)."""

    model_config = ConfigDict(extra="forbid")

    source_label: str
    raw_name: str = ""
    raw_address: str = ""
    raw_phone: str = ""
    normalized_phone_e164: Optional[str] = None
    normalized_address: str = ""


class NAPMismatchRow(BaseModel):
    """Field mismatch between canonical NAP and a page/directory source."""

    model_config = ConfigDict(extra="forbid")

    field_name: Literal["name", "address", "phone"]
    source_label: str
    expected_canonical: str
    found_value: str
    fuzzy_similarity: float = Field(..., ge=0.0, le=100.0)


class LocalSEOResult(BaseModel):
    """Complete Module 19 output."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    nap_consistency_score: float = Field(..., ge=0.0, le=100.0)
    canonical_nap: Optional[NAPRecordSchema] = None
    records: List[NAPRecordSchema] = Field(default_factory=list)
    mismatches: List[NAPMismatchRow] = Field(default_factory=list)
    local_business_schema_valid: bool = False
    local_schema_missing_fields: List[str] = Field(default_factory=list)
    city_keywords_in_title_h1: bool = False
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.RULE)


# =============================================================================
# Module 20: Multilingual Support (Urdu, Roman Urdu, English)
# =============================================================================


class MultilingualConfig(BaseModel):
    """Language detection and model selection metadata (M20)."""

    model_config = ConfigDict(extra="forbid")

    detected_language: Literal["en", "ur", "roman_ur"] = "en"
    is_experimental_roman_urdu: bool = False
    is_rtl: bool = False
    embedding_model_used: str = "BAAI/bge-small-en-v1.5"
    unicode_normalized: bool = False


class UrduEvalResult(BaseModel):
    """Urdu retrieval benchmark evaluation row (Page 21)."""

    model_config = ConfigDict(extra="forbid")

    model_name: str
    language_subset: Literal["urdu_arabic_script", "roman_urdu_experimental", "english"]
    recall_at_5: float = Field(..., ge=0.0, le=1.0)
    n_pairs: int = Field(..., ge=1)


# =============================================================================
# Module 21, 22, 24: Monitoring, Integrations, Copilot & Search Console (Pages 19, 20)
# =============================================================================


class MetricPointSchema(BaseModel):
    """Single time-series observation for scheduled monitoring (M21.1)."""

    model_config = ConfigDict(extra="forbid")

    timestamp: datetime = Field(default_factory=utc_now)
    metric_name: str
    value: float


class AlertEventSchema(BaseModel):
    """Drift/change-point alert requiring rule + EWMA/PELT agreement (methodology.md §13)."""

    model_config = ConfigDict(extra="forbid")

    alert_id: UUID = Field(default_factory=uuid4)
    monitor_id: UUID
    triggered_at: datetime = Field(default_factory=utc_now)
    metric_name: str
    delta_points: float
    detector_agreed: Literal["ewma", "pelt", "both"]
    likely_cause_summary: str
    snapshot_diff_page_id: Optional[UUID] = None


class MonitorConfigSchema(BaseModel):
    """Scheduled audit monitor configuration and time-series (Page 19)."""

    model_config = ConfigDict(extra="forbid")

    monitor_id: UUID = Field(default_factory=uuid4)
    target_url: str
    topic: str
    cron_schedule: str = "0 9 * * 1"  # Weekly Monday 09:00
    series: List[MetricPointSchema] = Field(default_factory=list)
    alerts: List[AlertEventSchema] = Field(default_factory=list)


class TicketExportItem(BaseModel):
    """Deduplicated GitHub Issue or Jira ticket payload (M21.3)."""

    model_config = ConfigDict(extra="forbid")

    ticket_key: str
    title: str
    problem_statement: str
    evidence_summary: str
    fix_snippet: str
    acceptance_test: str
    priority: str


class CopilotCitation(BaseModel):
    """Clickable citation returned by SEO Copilot (Page 20)."""

    model_config = ConfigDict(extra="forbid")

    source_type: Literal["audit_item", "official_docs"]
    label: str  # e.g. "[Audit ▸ Retrieval #12]" or "[Docs ▸ Structured data intro]"
    reference_id: str
    snippet: str


class CopilotChatRequest(BaseModel):
    """Input message to POST /api/copilot/chat (M22)."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    question: str = Field(..., min_length=2, max_length=1000)


class CopilotChatResponse(BaseModel):
    """Grounded response from SEO Copilot (refuses when unsupported)."""

    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    question: str
    answer: str
    citations: List[CopilotCitation] = Field(default_factory=list)
    refused_for_lack_of_evidence: bool = False
    faithfulness_score: float = Field(default=1.0, ge=0.0, le=1.0)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.MODEL_ESTIMATE)


class GSCRowSchema(BaseModel):
    """Google Search Console query/page performance row (M24)."""

    model_config = ConfigDict(extra="forbid")

    property_url: str
    date_range: str
    query: str
    page_url: str
    clicks: int = Field(..., ge=0)
    impressions: int = Field(..., ge=0)
    ctr: float = Field(..., ge=0.0, le=1.0)
    position: float = Field(..., ge=1.0)


class GSCQuickWinItem(BaseModel):
    """GSC Quick Win candidate: position 4–20, high impressions, low CTR (methodology.md §13)."""

    model_config = ConfigDict(extra="forbid")

    query: str
    page_url: str
    position: float = Field(..., ge=1.0)
    impressions: int = Field(..., ge=0)
    current_ctr: float = Field(..., ge=0.0, le=1.0)
    expected_bucket_ctr: float = Field(..., ge=0.0, le=1.0)
    priority_score: float = Field(..., ge=0.0)
    recommended_action: str
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.OBSERVED)


class GSCConnectorResult(BaseModel):
    """Complete Module 24 Search Console output (Page 19 Tab)."""

    model_config = ConfigDict(extra="forbid")

    property_url: str
    baseline_saved_at: datetime = Field(default_factory=utc_now)
    quick_wins: List[GSCQuickWinItem] = Field(default_factory=list)
    cannibalized_queries: Dict[str, List[str]] = Field(default_factory=dict)
    evidence_label: EvidenceLabel = Field(default=EvidenceLabel.OBSERVED)


# =============================================================================
# Module 23: Validation, Calibration & Benchmarking (Page 21)
# =============================================================================


class GroundTruthPairSchema(BaseModel):
    """Real AI citation observation pair (validation_and_evaluation_plan.md §2)."""

    model_config = ConfigDict(extra="forbid")

    pair_id: UUID = Field(default_factory=uuid4)
    site_domain: str
    page_url: str
    prompt_id: UUID
    prompt_text: str
    provider: str
    simulated_frequency: float = Field(..., ge=0.0, le=1.0)
    observed_citation_rate: float = Field(..., ge=0.0, le=1.0)
    label_type: Literal["cited", "mentioned_only", "absent"]


class DefectCaseSchema(BaseModel):
    """Single synthetic page fixture with injected ground-truth defects (§5)."""

    model_config = ConfigDict(extra="forbid")

    fixture_id: str
    defect_family: Literal[
        "indexability",
        "canonical_dup",
        "redirects",
        "status",
        "structure",
        "headings",
        "schema",
        "images",
        "rendering",
        "aeo",
    ]
    injected_check_ids: List[str] = Field(default_factory=list)
    detected_check_ids: List[str] = Field(default_factory=list)


class DefectCheckMetric(BaseModel):
    """Per-check precision, recall, and F1 on the Defect-Injection Benchmark."""

    model_config = ConfigDict(extra="forbid")

    check_id: str
    precision: float = Field(..., ge=0.0, le=1.0)
    recall: float = Field(..., ge=0.0, le=1.0)
    f1_score: float = Field(..., ge=0.0, le=1.0)
    true_positives: int = Field(default=0, ge=0)
    false_positives: int = Field(default=0, ge=0)
    false_negatives: int = Field(default=0, ge=0)


class AblationGridRow(BaseModel):
    """Retrieval ablation grid result row (validation_and_evaluation_plan.md §6)."""

    model_config = ConfigDict(extra="forbid")

    retriever: RetrievalMethod
    reranker_enabled: bool
    query_mode: QueryGenerationMode
    chunking_mode: Literal["heading_aware", "fixed_size"] = "heading_aware"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    ndcg_at_10_mean: float = Field(..., ge=0.0, le=1.0)
    ndcg_at_10_sd: float = Field(default=0.0, ge=0.0)
    recall_at_5_mean: float = Field(..., ge=0.0, le=1.0)
    mrr_mean: float = Field(..., ge=0.0, le=1.0)
    n_seeds: int = Field(default=3, ge=1)


class BenchmarkPercentileRow(BaseModel):
    """Industry benchmark percentile distribution row (§8)."""

    model_config = ConfigDict(extra="forbid")

    industry: str
    metric_name: str
    p25: float
    p50: float
    p75: float
    p90: float
    n_sites: int = Field(..., ge=1)


class ValidationReportSchema(BaseModel):
    """Complete Module 23 output displayed on Page 21."""

    model_config = ConfigDict(extra="forbid")

    ground_truth_pairs_count: int = Field(default=0, ge=0)
    spearman_rho: float = Field(default=0.0, ge=-1.0, le=1.0)
    spearman_ci_low: float = Field(default=0.0, ge=-1.0, le=1.0)
    spearman_ci_high: float = Field(default=0.0, ge=-1.0, le=1.0)
    ml_auroc_held_out_sites: float = Field(default=0.0, ge=0.0, le=1.0)
    baseline_auroc_held_out_sites: float = Field(default=0.0, ge=0.0, le=1.0)
    ml_beats_baseline: bool = False
    calibration_ece: float = Field(default=0.0, ge=0.0, le=1.0)
    conformal_empirical_coverage_90: float = Field(default=0.90, ge=0.0, le=1.0)
    defect_fixtures_count: int = Field(default=0, ge=0)
    defect_metrics: List[DefectCheckMetric] = Field(default_factory=list)
    ablation_grid: List[AblationGridRow] = Field(default_factory=list)
    urdu_eval: List[UrduEvalResult] = Field(default_factory=list)
    industry_percentiles: List[BenchmarkPercentileRow] = Field(default_factory=list)
    known_limitations: List[str] = Field(
        default_factory=lambda: [
            "Observed AI numbers are dated snapshots; providers update models and retrieval silently.",
            "Small sample sizes produce wider confidence intervals.",
            "Roman Urdu retrieval is experimental due to non-standardized spelling.",
        ]
    )


class UnifiedScoreV2Breakdown(BaseModel):
    """
    Methodology §14 Unified Visibility Score v2 with graceful degradation weight renormalization.
    """

    model_config = ConfigDict(extra="forbid")

    site_health_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    geo_retrieval_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    content_coverage_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    ai_visibility_som_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    content_authenticity_quality_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    brand_truth_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    renormalized_weights: Dict[str, float] = Field(default_factory=dict)
    unified_score_v2: float = Field(..., ge=0.0, le=100.0)
    conformal_interval: Optional[ConformalInterval] = None

